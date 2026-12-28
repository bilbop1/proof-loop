import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.context_glue import compile_run_brief, route_skills
from scripts.jarvis_audit import audit


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_audit_is_read_only(self):
        for name in ("scripts/render_gate.py", "state/goals.json", "goals.json",
                     "services/job.service", "skills/write/SKILL.md", "AGENTS.md"):
            f = self.root / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(("a" * 9000 if name == "AGENTS.md" else "/worktrees/" + name), "utf8")
        db = sqlite3.connect(self.root / "index.sqlite")
        db.executescript("CREATE TABLE evidence(id); CREATE TABLE canon_facts(superseded_by);")
        db.close()
        def snapshot():
            return {f: f.read_bytes() for f in self.root.rglob("*") if f.is_file()}
        before = snapshot()
        report = audit(self.root, [self.root / "other"])
        self.assertEqual(len(report["findings"]), 7)
        self.assertEqual(before, snapshot())
        (self.root / "docs").mkdir()
        (self.root / "docs/release.md").write_text("python scripts/render_gate.py", "utf8")
        self.assertEqual(len(audit(self.root, [self.root / "other"])["findings"]), 6)

    def test_wal_inspection_leaves_no_sidecars(self):
        (self.root / "folder.sqlite").mkdir()
        path = self.root / "example.sqlite3"
        db = sqlite3.connect(path)
        try:
            db.executescript("PRAGMA journal_mode=WAL; CREATE TABLE evidence(id); INSERT INTO evidence VALUES(1);")
            before = {f: f.read_bytes() for f in self.root.iterdir() if f.is_file()}
            self.assertEqual(audit(self.root)["counts"], {"example.sqlite3/evidence": 1})
            self.assertEqual(before, {f: f.read_bytes() for f in self.root.iterdir() if f.is_file()})
        finally:
            db.close()
        self.assertEqual(list(self.root.glob("example.sqlite3-*")), [])
        result = audit(self.root)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["counts"], {"example.sqlite3/evidence": 1})
        self.assertEqual(list(self.root.glob("example.sqlite3-*")), [])

    def test_scope_tokens_are_exact(self):
        skill = self.root / "skill.md"
        skill.write_text("quartz", "utf8")
        for scope in ("demo-private", "other, demo-private", ["demo-private"], "demo-*"):
            self.assertEqual(route_skills("quartz", "demo", {skill: scope}), [])
        for scope in ("other, demo", "demo other", ["demo"], "*"):
            self.assertEqual(route_skills("quartz", "demo", {skill: scope}), [str(skill)])

    def test_isolated_upgrade_import(self):
        import subprocess
        script = Path(__file__).resolve().parents[1] / "scripts/upgrade_alerts.py"
        code = ("import runpy,sys,pathlib; m=runpy.run_path(sys.argv[1]); "
                "assert 'jarvis_audit' in m['check_upgrades'](m['REPO_ROOT'],pathlib.Path.cwd(),[])")
        subprocess.run([sys.executable, "-IBS", "-c", code, str(script)], cwd=self.root,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=True)

    def test_body_scope_limit_and_byte_budget(self):
        catalog = {}
        for name in "abcd":
            f = self.root / name
            f.write_text("---\ndescription: general\n---\nquartz calibration", "utf8")
            catalog[f] = {"other" if name == "a" else "demo"}
        self.assertEqual(route_skills("quartz", "demo", catalog), [str(self.root / x) for x in "bc"])
        seen = []
        def build(task):
            return compile_run_brief("demo", "verbatim", "ref", task, ["forbidden"], [], [],
                                     catalog, ["check"], seen.append)
        self.assertEqual(json.loads(build("quartz"))["INTENT-LOCK"], "verbatim")
        self.assertEqual(seen, ["quartz"])
        with self.assertRaises(ValueError):
            build("\u2603" * 1000)
