"""Every test file must run under `unittest discover`. A bare `def test_...` there is silently skipped."""
from __future__ import annotations

import ast
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # Lets this file run on its own.


def skipped_by_unittest(source: str) -> list[str]:
    return [node.name for node in ast.parse(source).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")]


class SuiteDiscoveryTests(unittest.TestCase):
    def test_the_check_tells_a_skipped_test_from_a_real_one(self) -> None:
        self.assertEqual(skipped_by_unittest("def test_a():\n    assert False\n"), ["test_a"])
        self.assertEqual(skipped_by_unittest("class A(TestCase):\n    def test_a(self):\n        pass\n"), [])

    def test_no_test_file_is_silently_skipped(self) -> None:
        for path in sorted(Path(__file__).parent.glob("test_*.py")):
            with self.subTest(file=path.name):
                self.assertEqual(skipped_by_unittest(path.read_text(encoding="utf-8")), [])
                loader = unittest.TestLoader()
                found = loader.discover(str(path.parent), pattern=path.name).countTestCases()
                self.assertEqual(loader.errors, [])  # An import error would otherwise count as one test.
                self.assertGreater(found, 0)


if __name__ == "__main__":
    unittest.main()
