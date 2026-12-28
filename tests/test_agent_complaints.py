from concurrent.futures import ThreadPoolExecutor
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import agent_complaints as cli


class Complaints(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        mocked = patch.object(Path, "home", return_value=home)
        mocked.start()
        self.addCleanup(mocked.stop)
        self.root = cli.directory()
        self.path = self.root / "AGENT-COMPLAINTS.jsonl"
        self.md = self.path.with_suffix(".md")

    def run_cli(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                actual = cli.main(args)
            except SystemExit as exc:
                actual = exc.code
        self.assertEqual(actual, code, err.getvalue())
        return (err if code else out).getvalue().strip()

    def args(self, **changes):
        data = dict(project="demo", category="stale_doc", summary="Old setup step",
                    repro="Read guide", workaround="Use help", cost="3")
        data.update(changes)
        return ["report", *(arg for k, v in data.items() for arg in ("--" + k, v))]

    def test_empty_and_read_only(self):
        self.assertEqual(self.run_cli("report"), "")
        self.assertEqual(self.run_cli("nightly-candidates", "--source", "nightly"), "")
        self.assertFalse(self.root.exists())

    def test_delegation(self):
        for source in ("nightly", "subagent"):
            self.run_cli(*self.args(), "--source", source, code=2)
        self.assertFalse(self.root.exists())

    def test_sensitive_fields(self):
        for value in ("sk-" + "b"*22, "ghp_" + "a"*32, "token=foo", "API_KEY=abc",
                      "x@example.org", "22 North Main St.", "PO Box 45", "555-123-4567",
                      "security hole", "SQL injection", "CVE-2026-1234", "auth bypass",
                      "Bearer abc", "path traversal", "XSS", "data leak", "a\nb"):
            for key in ("summary", "project", "repro", "workaround"):
                with self.subTest(key=key, value=value):
                    err = self.run_cli(*self.args(**{key: value}), code=2)
                    self.assertIn("Report security holes directly to the user, never in a complaint", err)
                    self.assertEqual(err, cli.WARNING)
        self.assertFalse(self.root.exists())

    def test_update_and_scope(self):
        first = self.run_cli(*self.args())
        self.assertEqual(first, self.run_cli(*self.args(summary=" OLD  setup STEP ", repro="Again")))
        row, = cli.read(self.path)
        self.assertEqual((row["hits"], row["cost"]), (2, 6))
        self.assertEqual(row["comments"], [{"text": "Again", "at": row["last_seen_at"]}])
        self.assertLessEqual(row["reported_at"], row["last_seen_at"])
        self.assertNotEqual(first, self.run_cli(*self.args(project="another")))
        before = self.path.read_bytes()
        self.run_cli(*self.args(workaround="password exposed"), code=2)
        self.assertEqual(before, self.path.read_bytes())

    def test_rollup_and_candidates(self):
        for summary, category, cost in (("fast", "stale_doc", "1"), ("slow", "flaky_test", "4"),
                                        ("deploy", "stale_doc", "2"), ("new", "missing_api", "1")):
            for _ in range(2):
                self.run_cli(*self.args(summary=summary, category=category, cost=cost))
        self.run_cli(*self.args(summary="single | <img>", cost="90"))
        md = self.md.read_text()
        self.assertLess(md.index("slow"), md.index("fast"))
        self.assertLess(md.index("fast"), md.index("single"))
        self.assertNotIn("<img>", md)
        before = {p: p.stat().st_mtime_ns for p in self.root.iterdir()}
        results = self.run_cli("nightly-candidates")
        self.assertEqual([json.loads(line)["summary"] for line in results.splitlines()], ["slow", "fast"])
        self.assertEqual(before, {p: p.stat().st_mtime_ns for p in self.root.iterdir()})
        self.md.unlink()
        self.run_cli("render")
        self.assertEqual(md, self.md.read_text())

    def test_closed_and_in_review(self):
        key = self.run_cli(*self.args())
        for state in ("fixed", "pr_opened", "wontfix"):
            self.run_cli("status", "--id", key, "--status", state)
            self.assertEqual(self.run_cli("nightly-candidates"), "")
            self.assertNotIn(key, self.md.read_text())
            self.assertEqual(key, self.run_cli(*self.args()))
            row, = cli.read(self.path)
            self.assertEqual(row["status"], "open" if state == "fixed" else state)

    def test_malformed_ledger_is_preserved(self):
        self.run_cli(*self.args())
        for text in ("{", "{}", self.path.read_text() * 2, self.path.read_text().replace("Read guide", "secret")):
            self.path.write_text(text)
            self.run_cli(*self.args(), code=2)
            self.run_cli("nightly-candidates", code=2)
            self.assertEqual(self.path.read_text(), text)

    def test_concurrent_reports(self):
        with patch("builtins.print"), ThreadPoolExecutor(3) as pool:
            self.assertEqual(list(pool.map(cli.main, [self.args()] * 3)), [0]*3)
        row, = cli.read(self.path)
        self.assertEqual(row["hits"], 3)

    def test_git_tree_refusal(self):
        self.root.parent.mkdir(parents=True)
        (self.root.parent / ".git").mkdir()
        self.run_cli(*self.args(), code=2)
        self.assertFalse(self.path.exists())

    def test_private_draft_only(self):
        key = self.run_cli(*self.args())
        target = ["--github-private-repo", "example/demo"]
        self.run_cli(*self.args(), *target, code=2)
        draft = self.run_cli("draft", "--id", key, *target)
        self.assertNotIn("Read guide", draft)
        self.assertIn("example/demo", draft)
        self.run_cli("draft", "--id", key, "--github-private-repo", "../demo", code=2)
