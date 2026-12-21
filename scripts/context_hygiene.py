"""Read-only prompt and memory checks. Python 3.11+. Report codes, never excerpts.

Supply project directories explicitly. --home adds known harness instructions,
settings and memory indexes, never session logs, databases or key stores.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import time
import tomllib

ROOT_BYTES = 4500
MEMORY_BYTES = 12000
MEMORY_LINES = 200
STALE_SECONDS = 30 * 86400
SKIP = {".git", ".venv", "node_modules", "__pycache__", ".cache", ".tox", "vendor"}

# Match literal values, excluding environment references and placeholder syntax.
VALUE = r"""["']?(?!\$\{?|<|\[|(?:redacted|none|null)\b)[^\s"'<>$]+"""
SECRETS = {
    "sudo_literal": re.compile(
        r"""\bsudo[_ /-]*(?:password|passwd|pwd|pass)\b["']?\s*(?:is\b|[:=])\s*""" + VALUE
        + r"""|\b(?:echo|printf)\s+(?:-e\s+)?""" + VALUE + r"""["']?\s*\|\s*sudo\s+-S\b""", re.I),
    "bearer_literal": re.compile(r"""\b(?:experimental_)?bearer_token["']?\s*[:=]\s*""" + VALUE, re.I),
    "extension_literal": re.compile(r"""\bPLAYWRIGHT_MCP_EXTENSION_TOKEN["']?\s*[:=]\s*""" + VALUE, re.I),
    "api_token": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    "repository_token": re.compile(r"\bghp_[A-Za-z0-9]{16,}"),
    "private_key": re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
}


def secret_counts(text: str) -> dict[str, int]:
    return {name: count for name, pattern in SECRETS.items()
            if (count := sum(1 for _ in pattern.finditer(text)))}


def _dead_path(value: str, home: Path | None) -> bool:
    # Check only a literal local path or the directory above a glob. No network
    # shares, shell expansion, environment interpolation or relative commands.
    if value.startswith(("//", "\\\\")) or any(c in value for c in "$%{}"):
        return False
    if value.startswith(("~/", "~\\")):
        if home is None:
            return False
        value = str(home / value[2:])
    value = value.removesuffix(":*")
    prefix = re.split(r"[*?\[]", value, maxsplit=1)[0]
    path = Path(prefix)
    if prefix != value and not prefix.endswith(("/", "\\")):
        path = path.parent
    if not path.is_absolute():
        return False
    try:
        path.stat()
    except (FileNotFoundError, NotADirectoryError):
        return True
    return False


def _settings(path: Path, text: str, home: Path | None) -> Counter:
    issues = Counter()
    if path.suffix == ".toml":
        projects = tomllib.loads(text).get("projects", {})
        for target, rule in projects.items():
            if rule.get("trust_level") == "trusted" and _dead_path(target, home):
                issues["dead_trust"] += 1
    else:
        allowed = json.loads(text).get("permissions", {}).get("allow", [])
        if not isinstance(allowed, list):
            raise ValueError
        for item in allowed:
            match = re.fullmatch(r"(Read|Edit|Write|Bash|PowerShell)\((.+)\)", item, re.I)
            if not match:
                continue
            tool, target = match.groups()
            if tool.lower() in ("bash", "powershell"):
                # Only an executable or an explicit file argument, never a
                # command's arbitrary output path or a compound shell program.
                if any(c in target for c in "|;&"):
                    continue
                target = re.sub(r"^(?:python3?|node|bash|cd|pwsh -File)\s+", "", target, flags=re.I)
                token = re.match(r"""["']([^"']+)["']|(\S+)""", target)
                if not token:
                    continue
                target = token[1] or token[2]
            if _dead_path(target, home):
                issues["dead_allow"] += 1
    return issues


def scan(roots=(), *, home: Path | None = None, now: float | None = None) -> dict:
    """Return stable, value-free diagnostics for the supplied scope."""
    cutoff = (time.time() if now is None else now) - STALE_SECONDS
    findings = Counter()
    files = {}
    seen_agents = set()
    memory_dirs = set()

    def inspect(path: Path, kind: str):
        if path in files:
            return
        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeError):
            findings["unreadable"] += 1
            return
        issues = Counter(secret_counts(text))
        size = len(raw)
        lines = len(text.splitlines())
        if kind == "root" and size > ROOT_BYTES:
            issues["oversized_root"] += 1
        if path.name == "AGENTS.md":
            digest = hashlib.sha256(raw).digest()
            if digest in seen_agents:
                issues["duplicate_agents"] += 1
            else:
                seen_agents.add(digest)
        if kind == "memory" and (size > MEMORY_BYTES or lines > MEMORY_LINES):
            issues["oversized_memory"] += 1
        if kind == "settings":
            try:
                issues.update(_settings(path, text, home))
            except (ValueError, TypeError, AttributeError):
                issues["invalid_settings"] += 1
            except OSError:
                issues["unreadable"] += 1
        findings.update(issues)
        files[path] = dict(path=str(path), bytes=size, estimated_tokens=round(size / 4),
                           lines=lines, issues=dict(issues))

    def walk_error(_):
        findings["unreadable"] += 1

    def walk(root):
        for parent, dirs, names in os.walk(root, onerror=walk_error):
            base = Path(parent)
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not (base / d).is_symlink()
                             and not getattr(base / d, "is_junction", lambda: False)())
            yield base, sorted(names)

    projects = sorted({Path(root).absolute() for root in roots})
    for root in projects:
        if not root.is_dir():
            findings["missing_root"] += 1
            continue
        for config in (".codex/config.toml", ".claude/settings.json", ".claude/settings.local.json"):
            if (root / config).is_file():
                inspect(root / config, "settings")
        for base, names in walk(root):
            for name in names:
                if name in ("AGENTS.md", "CLAUDE.md"):
                    inspect(base / name, "root" if base in projects else "nested")
                elif name == "MEMORY.md":
                    inspect(base / name, "memory")
            if base.name == "memory":
                memory_dirs.add(base)

    if home is not None:
        home = home.absolute()
        if not home.is_dir():
            findings["missing_root"] += 1
        for folder, instruction, configs in (
            (".codex", "AGENTS.md", ("config.toml",)),
            (".claude", "CLAUDE.md", ("settings.json", "settings.local.json")),
        ):
            base = home / folder
            for path in (base / instruction, base / "skills" / instruction):
                if path.is_file():
                    inspect(path, "root")
            for config in configs:
                if (base / config).is_file():
                    inspect(base / config, "settings")
        managed = home / ".codex/memories/MEMORY.md"
        if managed.is_file():
            inspect(managed, "memory")
        memory_dirs.update((home / ".claude/projects").glob("*/memory"))

    stale = []
    for folder in sorted(memory_dirs):
        index = folder / "MEMORY.md"
        if index.is_file():
            inspect(index, "memory")
        try:
            notes = [base / name for base, names in walk(folder) for name in names]
            if not notes:
                continue
            if notes == [index] and index.read_bytes().startswith(b"# Archived project memory\n"):
                continue
            if max(p.stat().st_mtime for p in notes) < cutoff:
                stale.append(str(folder))
                findings["stale_memory"] += 1
        except OSError:
            findings["unreadable"] += 1

    return dict(status="WARN" if findings else "PASS", counts=dict(sorted(findings.items())),
                secret_matches=sum(findings[k] for k in SECRETS),
                files=[files[p] for p in sorted(files)], stale=stale)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="*", type=Path)
    parser.add_argument("--home", type=Path, help="Also check this user directory")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on any warning")
    args = parser.parse_args(argv)
    result = scan(args.roots or ([] if args.home else [Path.cwd()]), home=args.home)
    print(json.dumps(result, indent=2, sort_keys=True))
    if any(k in result["counts"] for k in ("missing_root", "unreadable", "invalid_settings")):
        return 2
    return int(args.strict and bool(result["counts"]))


if __name__ == "__main__":
    raise SystemExit(main())
