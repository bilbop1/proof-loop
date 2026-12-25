"""One shared repo copy for tests that plant a defect and expect the verifier to name it.

Each planted defect runs only the check that owns it, in this process. The command line,
and the wiring of every check into it, is covered once per check in test_instruction_budget.py.
"""
from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Callable, Iterator
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))  # Lets a test file that uses this run on its own, from any folder.
from scripts import verify_proof_loop as verify

VERIFY_SCRIPT = REPO_ROOT / "scripts" / "verify_proof_loop.py"

# Which check reports each kind of issue. An unlisted kind raises KeyError, so nothing is skipped quietly.
OWNER = {kind: check for check, kinds in {
    verify.check_relative_links: "BROKEN_LINK BROKEN_ANCHOR",
    verify.check_skill_frontmatter: "MISSING_SKILL INVALID_FRONTMATTER MISSING_FRONTMATTER_FIELD",
    verify.check_bundled_skills: "MISSING_BUNDLED_SKILL BUNDLED_SKILL_NON_ASCII BUNDLED_SKILL_OVERSIZE "
                                 "SKILL_NAME_MISMATCH SLASH_LOCKED_SKILL MISSING_TRIGGER_PHRASE MISSING_SKILL_CONTRACT",
    verify.check_command_guide: "MISSING_COMMAND_GUIDE MISSING_COMMAND_ROUTE MISSING_BUNDLED_SKILL_LINK "
                                "MISSING_DEFAULT_BEHAVIOR MISSING_PINNED_TASK_LIST_RULE MISSING_CREATIVE_RELEASE_LAW "
                                "MISSING_ASSUMPTION_RESET MISSING_ZERO_ASK_LAW",
    verify.check_one_window: "THREAD_HOPPING_ADVICE MISSING_ONE_WINDOW_RULE",
    verify.check_frontier_research: "MISSING_FRONTIER_RESEARCH_RULE",
    verify.check_instruction_budget: "SKILL_OVERSIZE LINE_TOO_LONG",
    verify.check_privacy_hygiene: "PRIVACY_LEAK",
}.items() for kind in kinds.split()}


def copy_repo(dst: Path) -> Path:
    shutil.copytree(REPO_ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    return dst


def run_verify(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(VERIFY_SCRIPT), "--root", str(root)],
        capture_output=True, text=True, check=False,
    )


@lru_cache(maxsize=None)
def live_run() -> subprocess.CompletedProcess[str]:
    """The real command line on the real repo. Nothing changes the repo mid-suite, so once is enough."""
    return run_verify(REPO_ROOT)


class RepoCopyCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = copy_repo(Path(tmp.name) / "repo")
        cls.known_clean = set()

    @contextmanager
    def planted(self, rel: str, change: Callable[[str], str] | None) -> Iterator[None]:
        """Change one file in the copy, or delete it when `change` is None. Always put it back."""
        path = self.root / rel
        before, text = path.read_bytes(), path.read_text(encoding="utf-8")
        try:
            if change is None:
                path.unlink()
            else:
                changed = change(text)
                self.assertNotEqual(text, changed, f"the change did nothing to {rel}")
                path.write_text(changed, encoding="utf-8", newline="\n")
            yield
        finally:
            path.write_bytes(before)

    def assert_caught(self, expected: str, rel: str, change: Callable[[str], str] | None) -> None:
        """The owning check is clean without the defect and names it once planted."""
        check = OWNER[expected.split(":", 1)[0]]
        if check not in self.known_clean:
            self.assertEqual(check(self.root), [])
            self.known_clean.add(check)
        with self.planted(rel, change):
            issues = check(self.root)
        self.assertTrue(any(expected in issue for issue in issues), f"{expected} not in {issues}")
