from pathlib import Path
import unittest


class AutoPivotTest(unittest.TestCase):
    def test_rejection_triggers_local_execution(self):
        root = Path(__file__).resolve().parents[1]
        for name in ("SKILL.md", "references/orchestrator.md", "skills/full-stop/SKILL.md"):
            text = (root / name).read_text(encoding="utf-8")
            rule = next(line for line in text.splitlines() if "auto-pivot" in line.lower())
            for term in ("HOLD", "NO-SHIP", "audit failure", "fix", "switch"):
                assert term.lower() in rule.lower(), (name, term)
            assert "retest" in rule or "rerun the failed check" in rule
            assert "same run" in rule or "retest now" in rule
