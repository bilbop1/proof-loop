"""Offline PRE-PUBLIC-ADVERSARIAL-GATE. Never publishes or executes export files."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tokenize
import unicodedata

IDENTITY = "Release <release" + "@example.invalid>"
TEXT = set("md txt rst csv json jsonl yaml yml toml ini cfg py js jsx ts tsx gd tscn godot webmanifest mjs css html xml sh ps1 rs go c h cpp java rb sql gitignore gitattributes editorconfig".split())
OCTET = r"(?:25[0-5]|2[0-4]\d|[01]?\d?\d)"
HANDLE = re.compile(r"(?<!\w)@([\w-]{2,})")
SYNTAX_TAGS = frozenset((
    "media keyframes import layer tailwind supports font-face charset namespace page property "
    "container scope starting-style apply theme custom-variant utility variant plugin source reference "
    "param return returns type typedef deprecated see example ts-expect-error ts-ignore ts-nocheck"
).split())
RULES = {
    "path": r"(?i)(?:(?<!\w)[a-z]:[\\/]|/(?:users|home|volumes)/|\\\\[\w.-]+\\)",
    "network": (
        rf"(?i)(?:(?<!\d\.)\b(?:10\.{OCTET}|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])"
        rf"|192\.168|172\.(?:1[6-9]|2\d|3[01])|169\.254)\.{OCTET}\.{OCTET}\b(?!\.\d)"
        r"|\.ts\.net\b|\.local\b)"
    ),
    "contact": r"(?i)(?:[\w.+-]+@[\w.-]+\.\w+|\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b)",
    "credential": r"""(?ix)(?:-----BEGIN[ A-Z]*PRIVATE[ ]KEY|(?:authorization|set-cookie|cookie)\s*:|\bbearer\s+\S+|(?:api[_-]?key|token|password|passwd|secret|access[_-]?key|cookie)["']?\s*[:=]\s*["']?[\w+./~-]+|(?:gh[pousr]_|github_pat_|sk-|AKIA|AIza|xox[baprs]-)[\w-]{8,}|://[^/\s]+:[^/\s]+@)""",
    "metadata": r"(?i)(?:exif\x00|<x:xmpmeta|ICC_PROFILE\x00|/Author\s*\(|/EmbeddedFile\b|data:[^,\s]+;base64,)",
}


def has_contact(line, *, decorator=False):
    # Check the entire line even when a syntax token is present.
    if re.search(RULES["contact"], line):
        return True
    for match in HANDLE.finditer(line):
        if decorator and not line[:match.start()].strip():
            continue
        if match[1].casefold() in SYNTAX_TAGS:
            continue
        if re.match(r"(?i)(?:/|%2f)[a-z0-9_~-]", line[match.end():]):
            continue
        return True
    return False


def decorator_lines(source):
    """Only a leading Python operator qualifies, never text inside a string."""
    lines = set()
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if (token.type == tokenize.OP and token.string == "@"
                    and not token.line[:token.start[1]].strip()):
                lines.add(token.start[0])
    except (tokenize.TokenError, SyntaxError):
        return set()
    return lines


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate receipt key")
    return dict(pairs)


def check_receipt(data, head):
    require(isinstance(data, dict) and set(data) == {"rounds"}, "receipt schema")
    rounds = data["rounds"]
    require(isinstance(rounds, list) and len(rounds) == 2, "two rounds required")
    seen = set()
    for index, item in enumerate(rounds):
        require(isinstance(item, dict) and set(item) == {"commit", "reviewers", "open"}, "round schema")
        sha = item["commit"]
        require(isinstance(sha, str) and re.fullmatch("[0-9a-f]{%d}" % len(head), sha), "commit")
        require(index == 0 or sha == head, "stale final review")
        require(item["open"] == [], "unresolved findings")
        reviews = item["reviewers"]
        require(isinstance(reviews, list), "reviewer list")
        families = set()
        for review in reviews:
            require(isinstance(review, dict) and set(review) == {"family", "context", "cold", "evidence"}, "review schema")
            require(review["cold"] is True, "shared context")
            for field in ("family", "context", "evidence"):
                value = review[field]
                require(isinstance(value, str) and value.strip(), "missing review data")
            context = review["context"].strip().casefold()
            require(context not in seen, "reused context")
            seen.add(context)
            families.add(review["family"].strip().casefold())
        require(len(families) >= 2, "cross-family review required")


def scan(root, blocklist):
    def git(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_NO_REPLACE_OBJECTS="1", GIT_ALLOW_PROTOCOL="")
        return subprocess.check_output(
            ["git", "--no-pager", "-c", "core.fsmonitor=false", *args],
            cwd=root, env=env, stderr=subprocess.DEVNULL, timeout=60)

    def normalize(value):
        return unicodedata.normalize("NFKC", value).casefold()

    terms = [normalize(t.strip()) for t in blocklist.read_text(encoding="utf-8-sig").splitlines() if t.strip()]
    require(terms, "empty blocklist")
    issues = set()

    def inspect(label, raw, *, python=False, patch=False):
        try:
            value = raw.decode("utf-8")
        except UnicodeError:
            issues.add((label, 0, "binary"))
            return
        if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
            issues.add((label, 0, "binary"))
        decorators = decorator_lines(value) if python else set()
        in_python_patch = False
        for number, line in enumerate(value.splitlines(), 1):
            decorator = number in decorators
            if patch:
                if line.startswith("diff --git "):
                    in_python_patch = False
                elif line.startswith("+++ b/"):
                    in_python_patch = line.endswith(".py")
                elif line.startswith("+"):
                    # The Git marker is not an email local part. The full blob
                    # is also checked with Python tokenization below.
                    line = line[1:]
                    decorator = in_python_patch and line.lstrip().startswith("@")
            line = normalize(line)
            if any(term in line for term in terms):
                issues.add((label, number, "private term"))
            for name, pattern in RULES.items():
                if (has_contact(line, decorator=decorator) if name == "contact" else re.search(pattern, line)):
                    issues.add((label, number, name))

    repo = root / ".git"
    require(repo.is_dir() and repo.resolve() == repo and not (repo / "shallow").exists()
            and not (repo / "info/grafts").exists() and not (repo / "objects/info/alternates").exists(),
            "fresh standalone export required")
    head = git("rev-parse", "--verify", "HEAD").decode().strip()
    require(git("rev-list", "--all", "--parents").splitlines() == [head.encode()], "orphan required")
    refs = git("for-each-ref", "--format=%(refname)").splitlines()
    require(len(refs) == 1 and refs[0].startswith(b"refs/heads/"), "extra refs")
    require(not git("remote").strip(), "export must be offline")
    inspect("ref", refs[0])
    require(not git("fsck", "--full", "--unreachable", "--no-reflogs").strip(), "unreachable objects")
    commit = git("cat-file", "commit", head)
    headers = commit.split(b"\n\n", 1)[0].splitlines()
    require(len(headers) == 3 and headers[0].startswith(b"tree "), "unexpected commit metadata")
    for tag in (b"author ", b"committer "):
        require(any(re.fullmatch(re.escape(tag + IDENTITY.encode()) + rb" \d+ [+-]\d{4}", row) for row in headers), "release identity")
    inspect("message", commit.partition(b"\n\n")[2])
    inspect("history", git("log", "--all", "-p", "--no-ext-diff", "--no-textconv", "--format=", "--no-color",
                           "--src-prefix=a/", "--dst-prefix=b/"), patch=True)
    tracked = {}
    for record in git("ls-tree", "-rz", head).split(b"\0")[:-1]:
        fields, path = record.split(b"\t", 1)
        mode, kind, oid = fields.split()
        require(mode in (b"100644", b"100755") and kind == b"blob", "special entry")
        tracked[path.decode()] = oid
    disk = set()

    def fail(error):
        raise error

    for base, dirs, files in os.walk(root, onerror=fail):
        if Path(base) == root:
            dirs.remove(".git")
        dirs.sort()
        for name in sorted(dirs + files):
            p = Path(base) / name
            require(not p.is_symlink() and p.resolve() == p, "linked entry")
            rel = p.relative_to(root).as_posix()
            label = "entry-%d" % (len(disk) + 1)
            inspect(label + "-name", rel.encode())
            if name in dirs:
                continue
            disk.add(rel)
            require(p.is_file(), "special file")
            if name.lower().split(".")[-1] not in TEXT and name not in ("LICENSE", "NOTICE", "Makefile"):
                issues.add((label, 0, "unapproved format"))
            if re.search(r"(?i)(^|\.)(env|sqlite3?|db|log|pem|key|p12|cookies?|netrc|npmrc)(\.|$)", name):
                issues.add((label, 0, "private file"))
                continue
            data = p.read_bytes()
            if data.startswith((b"%PDF-", b"GIF87a", b"GIF89a", b"PK\x03\x04", b"ID3", b"RIFF")):
                issues.add((label, 0, "binary signature"))
            inspect(label, data, python=p.suffix == ".py")
            if rel in tracked:
                blob = git("cat-file", "blob", tracked[rel].decode())
                if blob != data:
                    inspect(label + "-commit", blob, python=p.suffix == ".py")
                    issues.add((label, 0, "modified"))
    require(disk == set(tracked), "untracked, ignored or missing files")
    require(not git("diff-index", "--cached", "--name-only", head, "--"), "staged changes")
    require("AGENT-INSTALL.md" in tracked, "missing installation guide")
    guide = (root / "AGENT-INSTALL.md").read_text(encoding="utf-8")
    require(all(re.search(r"(?mi)^## " + heading + r"\s*$", guide) for heading in
                ("Prerequisites", "Install", "Verify", "Recovery")) and len(guide.split()) >= 80,
            "incomplete installation guide")
    require(head == git("rev-parse", "HEAD").decode().strip(), "HEAD changed")
    for label, number, reason in sorted(issues):
        print("%s:%d %s" % (label, number, reason))
    require(not issues, "privacy findings")
    return head


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--blocklist", required=True, type=Path)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    try:
        root = args.export.resolve(strict=True)
        for path in (args.blocklist, args.receipt):
            if path:
                require(not path.resolve(strict=True).is_relative_to(root), "private inputs must be outside export")
        head = scan(root, args.blocklist)
        print("PRIVACY_HITS: 0", head)
        if not args.receipt:
            print("HOLD: independent reviews required")
            return 2
        check_receipt(json.loads(args.receipt.read_text(encoding="utf-8-sig"), object_pairs_hook=unique), head)
        print("Ready for owner review only", head)
        return 0
    except (OSError, UnicodeError, subprocess.SubprocessError, ValueError, TypeError, KeyError) as error:
        print("HOLD:", str(error) if type(error) is ValueError else type(error).__name__)
        return 1


if __name__ == "__main__":
    sys.exit(main())
