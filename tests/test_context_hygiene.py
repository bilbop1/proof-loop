"""Synthetic offline controls for the read-only scanner."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest

from scripts import context_hygiene as gate


class ContextHygieneTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(text.encode())
        return path

    def cli(self, *args):
        out = StringIO()
        with redirect_stdout(out):
            code = gate.main(list(map(str, args)))
        return code, json.loads(out.getvalue())

    def test_root_caps_are_utf8_bytes_and_have_token_estimates(self):
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.put(name, "\u00e9" * 2250)
        code, result = self.cli(self.root, "--strict")
        self.assertEqual((code, result["status"]), (0, "PASS"))
        self.assertEqual([f["estimated_tokens"] for f in result["files"]], [1125, 1125])
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.put(name, "\u00e9" * 2250 + "x")
        self.assertEqual(self.cli(self.root)[0], 0)
        code, result = self.cli(self.root, "--strict")
        self.assertEqual((code, result["counts"]), (1, {"oversized_root": 2}))

    def test_duplicate_agent_content_only_counts_extra_copies(self):
        for name in ("AGENTS.md", "a/AGENTS.md", "b/AGENTS.md", ".git/AGENTS.md", "CLAUDE.md"):
            self.put(name, "common")
        self.put("other/AGENTS.md", "different")
        self.assertEqual(gate.scan([self.root] * 2)["counts"], {"duplicate_agents": 2})
        self.put(".codex/AGENTS.md", "shared")
        self.put(".codex/skills/AGENTS.md", "shared")
        self.assertEqual(gate.scan(home=self.root)["counts"], {"duplicate_agents": 1})

    def test_memory_limit_by_either_axis(self):
        for size, lines, count in [(12000, 200, 0), (12001, 200, 1), (12000, 201, 1)]:
            self.put(".codex/memories/MEMORY.md", "x" * (size - lines) + "\n" * lines)
            report = gate.scan(home=self.root)
            self.assertEqual(report["counts"].get("oversized_memory", 0), count)

    def test_staleness_uses_newest_note_and_skips_archived_pointers(self):
        now = 1900000000
        index = self.put(".claude/projects/a/memory/MEMORY.md", "old")
        nested = self.put(".claude/projects/a/memory/sub/note.md", "topic")
        pointer = self.put(".claude/projects/b/memory/MEMORY.md", "# Archived project memory\n")
        for path in (index, nested, pointer):
            os.utime(path, (now, now - 30 * 86400))
        self.assertEqual(gate.scan(home=self.root, now=now)["counts"], {})
        for path in (index, pointer):
            os.utime(path, (now, now - 30 * 86400 - 1))
        self.assertEqual(gate.scan(home=self.root, now=now)["counts"], {})
        os.utime(nested, (now, now - 30 * 86400 - 1))
        result = gate.scan(home=self.root, now=now)
        self.assertEqual(result["stale"], [str(index.parent)])
        self.assertEqual(result["counts"], {"stale_memory": 1})

    def test_secret_categories_and_redaction(self):
        marker = "synthetic" * 4
        samples = [
            ("sudo_literal", "sudo password is " + marker),
            ("sudo_literal", "printf '" + marker + "\\n' | sudo -S"),
            ("bearer_literal", 'experimental_bearer_token = "' + marker + '"'),
            ("bearer_literal", '"bearer_token": "' + marker + '"'),
            ("extension_literal", "PLAYWRIGHT_MCP_EXTENSION_TOKEN=" + marker),
            ("api_token", "sk-" + marker),
            ("repository_token", "ghp_" + marker),
            ("private_key", "-----BEGIN " + "OPENSSH PRIVATE KEY-----"),
        ]
        for category, sample in samples:
            with self.subTest(category=category):
                self.assertEqual(gate.secret_counts(sample), {category: 1})
        self.put("AGENTS.md", "\n".join(value for _, value in samples))
        code, result = self.cli(self.root, "--strict")
        self.assertEqual(code, 1)
        self.assertEqual(result["secret_matches"], len(samples))
        self.assertNotIn(marker, json.dumps(result))

    def test_safe_references_and_excluded_files(self):
        self.put("CLAUDE.md", 'sudo -n\nbearer_token = "$TOKEN"\nPLAYWRIGHT_MCP_EXTENSION_TOKEN=$TOKEN\n'
                 'sudo password: [REDACTED]\nbearer_token = "<value>"\n')
        self.put(".env", "ghp_" + "z" * 30)
        self.put(".claude/projects/p/session.jsonl", "sk-" + "r" * 30)
        self.assertEqual(self.cli(self.root, "--home", self.root, "--strict")[0], 0)

    def test_missing_literal_allow_and_trust_paths_only(self):
        exists = self.put("allowed/some file", "ok").as_posix()
        missing = (self.root / "no such file").as_posix()
        self.put(".codex/config.toml", f'[projects."{missing}"]\ntrust_level="trusted"\n'
                 f'[projects."{exists}"]\ntrust_level="trusted"\n'
                 f'[projects."{missing}2"]\ntrust_level="untrusted"\n')
        allowed = [f"Read({missing}/**)", f'Bash(python "{missing}" --flag)',
                   f"Read({exists})", "Read(~/allowed/**)", "Bash(ls:*)", "Edit(src/**)"]
        self.put(".claude/settings.json", json.dumps({"permissions": {"allow": allowed}}))
        report = gate.scan(home=self.root)
        self.assertEqual(report["counts"], {"dead_trust": 1, "dead_allow": 2})
        self.assertNotIn(missing, json.dumps(report))
        self.assertEqual(gate.scan([self.root])["counts"], report["counts"])
        self.assertEqual(self.cli("--home", self.root / "missing")[0], 2)

    def test_invalid_inputs_are_reported_without_source(self):
        marker = "unprintable_private_input"
        self.put(".codex/config.toml", marker)
        self.put(".claude/settings.json", marker)
        self.put("MEMORY.md", "").write_bytes(b"\xff")
        code, result = self.cli(self.root, self.root / "absent", "--home", self.root)
        self.assertEqual(code, 2)
        self.assertEqual(result["counts"], {"invalid_settings": 2, "missing_root": 1, "unreadable": 1})
        self.assertNotIn(marker, json.dumps(result))

    def test_stable_report_and_no_writes(self):
        self.put("AGENTS.md", "a")
        self.put(".claude/settings.local.json", '{"permissions": {"allow": []}}')

        def snapshot():
            return [(p, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
                    for p in sorted(self.root.rglob("*"))]

        before = snapshot()
        self.assertEqual(self.cli(self.root, "--home", self.root), self.cli(self.root, "--home", self.root))
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
