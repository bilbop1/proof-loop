"""Keep the optional T3 Code offer separate from installation authority."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "references/t3code-overhaul.md"


class OverhaulGuideTests(unittest.TestCase):
    def test_overhaul_entry_points_and_consent(self):
        for name in ("README.md", "START-HERE.md", "SKILL.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            assert f"]({GUIDE})" in text
            if name == "SKILL.md":
                trigger = text.split(GUIDE)[1].split("\n\n")[0]
                assert "after the First Win" in trigger
                assert "Skip read-only reviews" in trigger
                assert "explicit approval" in trigger
            else:
                assert "optional [T3 Code Power-User Overhaul](https://github.com/bilbop1/t3code)" in text

    def test_custom_fork_uses_only_approved_picks_and_checks_original_history(self):
        guide = (ROOT / GUIDE).read_text(encoding="utf-8")
        assert set(re.findall(r"feat/[a-z-]+", guide)) == {
            "feat/needs-you-oled-dock",
            "feat/shufflesnap-intent-atlas",
            "feat/mobile-project-filter-icons",
            "feat/voice-bubble-show-text",
            "feat/draft-voice-preview-to-text",
        }
        assert "parakeet-unified-en-0.6b-Q8_0.gguf" in guide
        assert "replacing Whisper" in guide
        custom = guide.split("## Path B.")[1]
        assert custom.index("explicit approval") < custom.index("git cherry-pick -x <approved-sha>")
        for step in ("git remote set-url --push overhaul DISABLED", "git cherry-pick --abort",
                     "git merge-base --is-ancestor", "vp test run", "vp exec effect-tsgo"):
            assert step in custom
        assert not re.search(r"git (?:merge |reset |push |rebase )", custom)


if __name__ == "__main__":
    unittest.main()
