"""Keep scripts/ free of circular imports and verify import_graph catches hidden cycles."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import import_graph
from scripts.import_graph import audit_imports, format_report

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


class LiveScriptsTests(unittest.TestCase):
    def test_scripts_have_zero_circular_imports(self):
        report = audit_imports(SCRIPTS)
        self.assertEqual(report["cycles"], [], "\n" + format_report(report))
        self.assertTrue(report["ok"], "\n" + format_report(report))
        self.assertEqual(report["modules"], len(list(SCRIPTS.rglob("*.py"))))


class AuditTests(unittest.TestCase):
    def tree(self, files, folder="repo"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / folder
            for name, source in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")
            return audit_imports(root)

    def audit(self, **modules):
        return self.tree({f"{name}.py": source for name, source in modules.items()}, "scripts")

    def test_every_import_form_counts(self):
        forms = {
            "plain": "import a",
            "qualified": "import scripts.a",
            "from package": "from scripts import a",
            "from module": "from scripts.a import x",
            "bare from": "from a import x",
            "relative": "from . import a",
            "relative module": "from .a import x",
            "inside a function": "def f():\n    import a",
            "type checking": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import a",
            "except fallback": "try:\n    import missing\nexcept ImportError:\n    import a",
            "importlib": "import importlib\nimportlib.import_module('scripts.a')",
            "dunder import": "__import__('a')",
            "byte order mark": "\ufeffimport a",
        }
        for label, source in forms.items():
            with self.subTest(form=label):
                report = self.audit(a="import b", b=source)
                self.assertEqual(report["exit_code"], 1, report)
                self.assertEqual([c["path"] for c in report["cycles"]], [["a.py", "b.py", "a.py"]])

    def test_clean_graph_passes_with_leaf_first_layers(self):
        report = self.audit(top="import mid, leaf", mid="import leaf", leaf="import json")
        self.assertEqual((report["exit_code"], report["cycles"]), (0, []))
        self.assertEqual(report["layers"], [["leaf.py"], ["mid.py"], ["top.py"]])

    def test_each_cycle_is_listed_once_with_its_lines(self):
        report = self.audit(health="import coord\nimport gate", coord="import health\nimport gate", gate="\nimport health")
        self.assertEqual([c["path"] for c in report["cycles"]], [
            ["coord.py", "health.py", "coord.py"],
            ["gate.py", "health.py", "gate.py"],
            ["coord.py", "gate.py", "health.py", "coord.py"],
        ])
        self.assertEqual(report["cycles"][1]["imports"][0], {"from": "gate.py", "to": "health.py", "lines": [2]})

    def test_module_importing_itself_is_a_cycle(self):
        self.assertEqual(self.audit(a="from scripts import a")["exit_code"], 1)

    def test_packages_and_src_layouts(self):
        cyclic = {"src/pkg/__init__.py": "", "src/pkg/a.py": "from pkg.sub import b",
                  "src/pkg/sub/__init__.py": "", "src/pkg/sub/b.py": "from ..a import x"}
        self.assertEqual([c["path"] for c in self.tree(cyclic)["cycles"]],
                         [["src/pkg/a.py", "src/pkg/sub/b.py", "src/pkg/a.py"]])
        reexport = {"pkg/__init__.py": "from .a import x", "pkg/a.py": "from .b import y", "pkg/b.py": "y = 1"}
        self.assertTrue(self.tree(reexport)["ok"])
        through_init = {"pkg/__init__.py": "from .a import x\nz = 1", "pkg/a.py": "from . import z"}
        self.assertEqual(self.tree(through_init)["exit_code"], 1)

    def test_same_named_outside_packages_are_not_cycles(self):
        for files in ({"pkg/__init__.py": "", "pkg/logging.py": "import logging"},
                      {"pkg/__init__.py": "", "pkg/json.py": "from .a import x", "pkg/a.py": "import json"},
                      {"requests.py": "import requests"}):
            with self.subTest(files=files):
                self.assertTrue(self.tree(files)["ok"])

    def test_unusable_input_never_passes(self):
        self.assertEqual(self.audit(a="def broken(:")["exit_code"], 2)
        self.assertEqual(self.tree({"notes.txt": "x"})["exit_code"], 2)
        self.assertEqual(audit_imports(SCRIPTS / "no_such_folder")["exit_code"], 2)

    def test_partial_cycle_list_still_fails(self):
        with patch.object(import_graph, "MAX_SEARCH_STEPS", 0):
            report = self.audit(a="import b", b="import a")
        self.assertEqual((report["exit_code"], report["cycle_list_complete"]), (1, False))

    def test_command_line_checks_every_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.py").write_text("import b", encoding="utf-8")
            Path(tmp, "b.py").write_text("import a", encoding="utf-8")
            for paths, code in (([], 0), ([tmp], 1), ([str(SCRIPTS), tmp], 1)):
                with self.subTest(paths=paths):
                    done = subprocess.run(
                        [sys.executable, "-B", str(SCRIPTS / "import_graph.py"), "--json", *paths],
                        capture_output=True, text=True, check=False)
                    self.assertEqual(done.returncode, code, done.stderr)
                    self.assertEqual(len(json.loads(done.stdout)), max(1, len(paths)))


if __name__ == "__main__":
    unittest.main()
