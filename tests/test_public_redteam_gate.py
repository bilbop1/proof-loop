import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GATE = runpy.run_path(str(ROOT / "scripts/public_redteam_gate.py"))


class PublicGateTests(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Release", "-c", "user.email=release" + "@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
             "-c", "core.hooksPath=empty-hooks", *args], cwd=self.root).decode().strip()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name)
        self.root = base / "export"
        self.root.mkdir()
        self.private = base / "terms"
        self.private.write_text("synthetic-blocked-term\n")
        self.receipt = base / "reviews"
        self.git("init", "-q")
        (self.root / "AGENT-INSTALL.md").write_bytes((ROOT / "AGENT-INSTALL.md").read_bytes())
        self.git("add", "AGENT-INSTALL.md")
        self.git("commit", "-qm", "Release")
        self.head = self.git("rev-parse", "HEAD")
        self.rounds = [{"commit": self.head, "open": [], "reviewers": [
            {"family": f, "context": f + str(i), "cold": True, "evidence": "local record " + f + str(i)}
            for f in ("one", "two")]} for i in range(2)]

    def invoke(self, expected, receipt=True):
        args = [str(self.root), "--blocklist", str(self.private)]
        if receipt:
            self.receipt.write_text(json.dumps({"rounds": self.rounds}))
            args.extend(["--receipt", str(self.receipt)])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = GATE["main"](args)
        self.assertEqual(code, expected, output.getvalue())
        self.assertNotIn("synthetic-blocked-term", output.getvalue())

    def test_source_and_patch_syntax(self):
        files = {
            "main.gd": "extends Node\n",
            "main.tscn": "[gd_scene format=3]\n",
            "project.godot": "config_version=5\n",
            "app.webmanifest": '{"display":"standalone"}',
            "module.mjs": "export const ready = true;\n",
            "app.py": '@app.get("/items")\n@dataclass\n' '@pytest.mark.example\ndef items(): pass\n',
            "package-lock.json": json.dumps({
                "versions": ["10.13.0", "10.6.0"],
                "packages": ["@radix-ui/react-dialog", "@types/react", "@vitejs/plugin-react"],
                "resolved": "https://registry.npmjs.org/@types/react/-/react-10.13.0.tgz"}),
            "style.css": "@media screen {}\n@keyframes spin {}\n@import 'theme';\n",
            "index.ts": "/** @param name */\n// @ts-expect-error\n",
        }
        with tempfile.TemporaryDirectory() as tmp:
            self.root = Path(tmp)
            self.git("init", "-q")
            files["AGENT-INSTALL.md"] = (ROOT / "AGENT-INSTALL.md").read_text(encoding="utf-8")
            for path, content in files.items():
                (self.root / path).write_bytes(content.encode())
            self.git("add", *files)
            self.git("commit", "-qm", "Release")
            for row in self.rounds:
                row["commit"] = self.git("rev-parse", "HEAD")
            self.invoke(0)

    def test_address_boundaries(self):
        import re
        network = re.compile(GATE["RULES"]["network"])
        for prefix, rest in (("10", "0.0.5"), ("100", "64.0.2"), ("100", "64.0.1"),
                             ("100", "127.255.255"), ("192", "168.1.23"), ("172", "16.0.1"),
                             ("172", "31.9.9"), ("169", "254.0.1"), ("foo", "ts.net"), ("foo", "local")):
            self.assertRegex(prefix + "." + rest, network)
        for clean in ("10.13.0", "10.6.0", "100.63.0.1", "100.128.0.1", "172.32.0.1",
                      "10." + "256.0.1", "10." + "1.2.3.4", "192." + "168.1"):
            self.assertNotRegex(clean, network)

    def test_contacts_are_not_suppressed_by_syntax(self):
        contact = GATE["has_contact"]
        handle = "@" + "realhandle"
        for line in ("user" + "@domain.com", "555-" + "123-4567", GATE["IDENTITY"], handle,
                     "follow " + handle, json.dumps({"owner": handle}), "# " + handle,
                     'name = "' + handle + '"', '@app.get("' + handle + '")',
                     "/** @param name " + handle + " */", "@media screen /* " + handle + " */",
                     "@scope/pkg " + handle):
            self.assertTrue(contact(line, decorator=line.startswith("@app.")), line)
        for keyword in ("media keyframes import layer tailwind supports font-face charset namespace page "
                        "property container scope starting-style apply theme custom-variant utility variant "
                        "plugin source reference param return returns type typedef deprecated see example "
                        "ts-expect-error ts-ignore ts-nocheck").split():
            self.assertFalse(contact("@" + keyword + " value"))
        self.assertTrue(contact("@media-team"))
        self.assertTrue(contact("@app.get"))
        self.assertTrue(contact("@dataclass"))
        self.assertFalse(contact("@dataclass", decorator=True))

    def test_clean_export_needs_receipt(self):
        self.invoke(2, False)
        self.invoke(0)
        self.rounds[1]["commit"] = "0" * 40
        self.invoke(1)

    def test_private_inputs_and_untracked(self):
        self.private = self.root / "private"
        self.private.write_text("term")
        self.invoke(1)
        self.private = self.root.parent / "terms"
        self.invoke(1)

    def test_history(self):
        self.git("commit", "--allow-empty", "-qm", "Second")
        self.invoke(1)

    def test_ignored_file(self):
        (self.root / ".git/info/exclude").write_text("extra.txt\n")
        (self.root / "extra.txt").write_text("local")
        self.invoke(1)

    def test_committed_disclosures(self):
        for payload in (b"synthetic-blocked-term", b"EXIF\0", b"%PDF-1.7", b"api_" + b"key=synth",
                        b"192." + b"168.3.4", b"/Us" + b"ers/test", b"Cookie" + b": sample"):
            with self.subTest(payload=payload):
                # Build a separate orphan without modifying any real checkout.
                with tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    for name in ("AGENT-INSTALL.md",):
                        (repo / name).write_bytes((self.root / name).read_bytes())
                    (repo / "file.txt").write_bytes(payload)
                    previous, self.root = self.root, repo
                    try:
                        self.git("init", "-q")
                        self.git("add", "AGENT-INSTALL.md", "file.txt")
                        self.git("commit", "-qm", "Release")
                        self.invoke(1, False)
                    finally:
                        self.root = previous

    def test_python_string_is_not_a_decorator(self):
        source = '@dataclass\nclass A:\n    bio = """\n@realhandle\n"""\n'
        self.assertEqual(GATE["decorator_lines"](source), {1})

    def test_review_independence(self):
        for field, bad in (("family", "one"), ("context", "one0"), ("cold", False), ("evidence", "")):
            row = self.rounds[1]["reviewers"][1]
            old, row[field] = row[field], bad
            with self.assertRaises(ValueError):
                GATE["check_receipt"]({"rounds": self.rounds}, self.head)
            row[field] = old
        self.rounds[0]["open"].append("unresolved")
        self.invoke(1)

    def test_gate_routes(self):
        for rel in ("SKILL.md", "references/orchestrator.md", "docs/PUBLIC-RELEASE.md"):
            self.assertIn("PRE-PUBLIC-ADVERSARIAL-GATE", (ROOT / rel).read_text(encoding="utf-8"))
        for rel in ("README.md", "SKILL.md"):
            self.assertIn("docs/ECOSYSTEM.md", (ROOT / rel).read_text(encoding="utf-8"))
