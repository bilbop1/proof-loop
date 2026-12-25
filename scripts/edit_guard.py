#!/usr/bin/env python3
"""Offline preflight for local paths and common destructive commands.

Never runs the supplied command. This pattern check cannot model a full shell,
aliases or filesystem changes between checking a path and opening it.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shlex


def local_path(value: str) -> Path:
    if not value.strip() or not value.isprintable():
        raise ValueError
    win = PureWindowsPath(value)
    if win.drive.startswith("\\") or (win.drive and not win.is_absolute()):
        raise ValueError  # No network, device or drive-relative paths.
    if os.name == "nt":
        if re.search(r'[<>:"|?*]', value[len(win.drive):]) or any(
            part != ".." and part.endswith((" ", ".")) for part in win.parts
        ):
            raise ValueError
    elif win.drive or "\\" in value:
        raise ValueError
    return Path(value)


def directory(value: str) -> Path:
    root = local_path(value).resolve(strict=True)
    if not root.is_dir():
        raise ValueError
    return root


def resolve_target(value: str) -> Path:
    # Resolve each existing component before accepting a new file or directory.
    # A dangling link must never look like an ordinary missing file.
    path = local_path(value)
    here = Path(path.anchor) if path.anchor else Path.cwd()
    parts = path.parts[1:] if path.anchor else path.parts
    missing = False
    for part in parts:
        if part == ".." and missing:
            raise ValueError
        here /= part
        if not missing:
            try:
                here.lstat()
            except FileNotFoundError:
                missing = True
            else:
                here = here.resolve(strict=True)
    return here


def check_edit(roots: list[str], target: str) -> str | None:
    allowed = [directory(root) for root in roots]
    path = resolve_target(target)
    if not any(path.is_relative_to(root) for root in allowed):
        return "outside_allowed_roots"
    return None


DELETE = re.compile(r"^(?:rm|remove-item|ri|del|erase|rd|rmdir)(?:\.exe)?$", re.I)
# In cmd, switches may touch the command and each other: `rmdir/s/q data`.
GLUED_DELETE = re.compile(r"(del|erase|rd|rmdir)((?:/\w(?::\w+)?)+)", re.I)
RECURSIVE = re.compile(r"-[dfirv]*r[dfirv]*|--recursive|-rec\w*(?::.*)?|(?:/\w(?::\w+)?)*/s(?:/\w(?::\w+)?)*", re.I)
DISK = re.compile(
    r"(?:^|[\s/\\])(?:format(?:\.com|\.exe|-volume)|diskpart(?:\.exe)?|"
    r"(?:clear|initialize)-disk|remove-partition|mkfs(?:\.\w+)?|mkswap|"
    r"wipefs|fdisk|parted|diskutil\s+(?:erase\w*|partition\w*))(?=\s|$)", re.I
)
# Plain `format` is also a code formatter's subcommand (`ruff format .`). It is the disk
# tool when it is the command itself, or when a bare drive such as `D:` follows it.
FORMAT = re.compile(
    r"^(?:(?:sudo|doas|start|call|env|nohup|time|exec|command)(?:\s+[-/]\S+)*\s+|\w+=\S*\s+)*(?:\S*[/\\])?format(?=\s|$)|"
    r"(?:^|[\s/\\])format\s(?:.*\s)?[a-z]:[/\\]?(?=\s|$)", re.I
)
# A nested shell can reinterpret quoted text and separators. Options may come before the
# one that carries the command: `bash -l -c`, `bash -euo pipefail -c`, `cmd /d /c`.
NESTED_SHELL = re.compile(
    r"(?:^|[\s/\\])(?:ba|z|k|da|a|fi|c|tc)?sh(?:\.exe)?"
    r"(?:\s+(?:[-+]\w*o\s+\w+|--(?:rcfile|init-file)\s+[^\s-]\S*|-[\w-]+(?:=\S*)?|\+\w+))*?"
    r"\s+(?:-\w*c\w*|--command)(?=[\s=]|$)|"
    r"\bcmd(?:\.exe)?\s+(?:/\w(?::\w+)?\s*)*?/[ck]\b|"
    r"\b(?:powershell|pwsh)(?:\.exe)?(?:\s+-(?!(?:c|co|com\w*|e|ec|en\w*|f|fi\w*)\b)\w+(?:\s+[^\s-]\S*)?)*"
    r"\s+-(?:c|co|com\w*|e|ec|en\w*)\b", re.I
)
SQL = re.compile(r"\b(?:drop\s+(?:table|database)|truncate\s+table)\b", re.I)


def scratch_only(args: list[str], scratch: Path | None, chained: bool) -> bool:
    if scratch is None or scratch == scratch.parent:
        return False
    flags = {"-recurse", "-force", "-literalpath", "-path", "--recursive", "--force"}
    targets = []
    for arg in args:
        if arg.lower() in flags or re.fullmatch(r"-[rRf]+", arg):
            continue
        if arg.startswith(("-", "~")) or re.search(r"[*?\[\]{}$%!,;&|<>@()]", arg):
            return False
        path = local_path(arg)
        if ".." in path.parts or (chained and not path.is_absolute()) or path.is_symlink():
            return False
        targets.append(resolve_target(arg))
    return bool(targets) and all(scratch in target.parents for target in targets)


def check_segment(words: list[str], scratch: Path | None, chained: bool) -> str | None:
    text = " ".join(words)
    if SQL.search(text):
        return "destructive_sql"
    if DISK.search(text) or FORMAT.search(text) or re.search(r"\bdd\s+.*\bof=/dev/", text):
        return "disk_operation"
    if re.search(r"\bgit(?:\.exe)?\s", text, re.I):
        force = re.search(r"\s(?:--force\b|-[a-zA-Z]*f[a-zA-Z]*\b)", text)
        if (re.search(r"\breset\s+.*--hard\b", text)
                or (re.search(r"\b(?:clean|push)\s", text) and force)
                or re.search(r"\bpush\b.*\s\+\S", text)
                or re.search(r"\bbranch\s+.*-D\b", text)
                or (re.search(r"\bbranch\s+.*(?:-d\b|--delete\b)", text) and force)):
            return "destructive_git"
    if NESTED_SHELL.search(text):
        return "nested_shell"
    for i, word in enumerate(words):
        args = words[i + 1:]
        glued = GLUED_DELETE.fullmatch(word)
        if glued:
            word, args = glued[1], [glued[2], *args]
        if DELETE.fullmatch(re.split(r"[/\\]", word)[-1]):
            if any(RECURSIVE.fullmatch(a) for a in args):
                if i or not scratch_only(args, scratch, chained):
                    return "recursive_delete"
    return None


def check_cmd(cmd: str, allow_scratch: str | None = None) -> str | None:
    scratch = directory(allow_scratch) if allow_scratch is not None else None
    if SQL.search(re.sub(r"/\*.*?\*/", " ", cmd, flags=re.S)):
        return "destructive_sql"
    if not cmd.strip() or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]|\x60|\$\(", cmd):
        return "invalid_command"
    lexer = shlex.shlex(cmd.strip().replace("\r\n", "\n").replace("\n", ";"),
                        posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    lexer.escape = lexer.commenters = ""  # Preserve native path separators.
    segments = [[]]
    for word in lexer:
        if re.fullmatch(r"[;&|]+", word):
            if word not in {";", "&&", "||", "|", "&"} or not segments[-1]:
                return "invalid_chain"
            segments.append([])
        else:
            segments[-1].append(word)
    for words in segments:
        if not words or not words[0].strip() or words[0].startswith(("(", "{")):
            return "invalid_command"
        reason = check_segment(words, scratch, len(segments) > 1)
        if reason:
            return reason
    return None


def report(reason: str | None) -> int:
    print(json.dumps({"ok": reason is None, "reason": reason or "allowed"}))
    return 2 if reason else 0


class SingleValue(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error("duplicate argument")
        setattr(namespace, self.dest, values)


class GuardParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(report("invalid_arguments"))


def add_commands(sub):
    edit = sub.add_parser("check-edit", allow_abbrev=False, help="Check a local edit path")
    edit.add_argument("--allow-root", action="append", required=True)
    edit.add_argument("--target", action=SingleValue, required=True)
    cmd = sub.add_parser("check-cmd", allow_abbrev=False, help="Screen a command without running it")
    cmd.add_argument("--cmd", action=SingleValue, required=True)
    cmd.add_argument("--allow-scratch", action=SingleValue)


def run(args) -> int:
    try:
        if args.command == "check-edit":
            return report(check_edit(args.allow_root, args.target))
        return report(check_cmd(args.cmd, args.allow_scratch))
    except (OSError, ValueError, RuntimeError):
        return report("invalid_input")


def main(argv=None) -> int:
    parser = GuardParser(description=__doc__, allow_abbrev=False)
    add_commands(parser.add_subparsers(dest="command", required=True))
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
