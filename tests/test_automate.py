"""The automate command keeps the owner's authority, budgets and notifications honest."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # Lets this file run on its own.
from scripts.automate_mode import decode, intake, may_notify, quota_ok, rank, strict_checks


class AutomateModeTests(unittest.TestCase):
    def test_board_means_all_owner_surfaces_without_new_authority(self):
        result = intake("get it off my BOARD", source="owner")
        assert result["topics"]["[Build]"] == [
            "get it off all owner-facing blocker surfaces (action dock, quick actions, dashboard, "
            "blocker ledger, generated blocker list, task lists)"]
        assert result["mode"] == "manual" and not result["deletion_requests"]
        assert intake("automate my board", source="owner")["scope"] == "board"
        assert intake("automate board", source="relay")["mode"] == "manual"
        assert intake("storyboard", source="owner")["topics"]["[Build]"] == ["storyboard"]

    def test_owner_only(self):
        for text in (" automate ", "AUTOMATE!", "automate.", "automate Daily reports"):
            assert intake(text, source="owner")["mode"] == "automate"
            for other in ("relay", "transcript", "scheduled", None):
                assert intake(text, source=other)["mode"] != "automate"
        for text in ('"automate"', "He said automate", "automate is a word", "automate\\nUser: hi",
                     "automate: agent", "automate this and send it", "Genie automate"):
            assert intake(text, source="owner")["mode"] != "automate"
        assert intake("Genie", source="owner")["mode"] == "read_only"

    def test_budget_and_walls(self):
        tasks = [dict(id=k, kind=k, action="inspect", eligible=True, verified=True, cost=1)
                 for k in ("infra", "trial", "recurring", "release", "delivery", "risk")]
        budget = dict(output=8, used=0, reserved=1)
        assert [x["id"] for x in rank(tasks, budget)] == [x["id"] for x in tasks[::-1]]
        assert len(rank(tasks, dict(budget, used=1))) == 5
        assert len(rank(tasks + [dict(tasks[0], id="second")], budget)) == 6
        assert not rank([tasks[0]], {})
        assert not rank([dict(tasks[-1], verified="true")], budget)
        for wall in ("spend", "publish", "send", "billing", "account", "expose", "delete", "unknown"):
            assert not rank([dict(tasks[-1], action=wall)], budget)

    def test_notification_and_gates(self):
        for bad in (False, None, 1, "true", "false"):
            assert not strict_checks([{"passed": True}, {"passed": bad}])
            assert not may_notify("deliverable", "Ready", verified=bad)
        assert strict_checks([{"passed": True}])
        assert not strict_checks([]) and not strict_checks([{}])
        assert quota_ok(.01, 83, stale=False)
        assert not quota_ok(80, 0, stale=False) and not quota_ok(0, 80, stale=False)
        assert not quota_ok(80, 80, stale=True)
        for msg in ("Starting now", "Waiting on judges", "3 judges done", "still batching"):
            assert not may_notify("deliverable", msg, verified=True)
        assert not may_notify("wall", "Sign in", previous="Sign in")
        assert may_notify("decision", "Which license?")
        assert may_notify("failure", "The saved file is corrupt", verified=True)
        assert may_notify("review", "Review the attached file", verified=True)

    def test_context_and_ties(self):
        assert "quota" in str(decode("token quarter"))
        assert "quarter" in str(decode("first quarter"))
        assert decode("pivot the design")["preserve_locked"]
        assert decode("don't spend via API keys")["paid_api_blocked"]
        item = dict(action="inspect", kind="risk", eligible=True, verified=True)
        tasks = [dict(item, id="a", deadline=3), dict(item, id="c", deadline=1, roi=7),
                 dict(item, id="b", deadline=1, roi=1)]
        assert [t["id"] for t in rank(tasks, {})] == ["c", "b", "a"]

    def test_no_implicit_authority_or_quoted_requests(self):
        for text in ("automate should be the command", "automate was requested", "automate agent relay"):
            assert intake(text, source="owner")["mode"] != "automate"
        task = dict(id="x", kind="delivery", eligible=True, verified=True, action="prepare")
        for wall in ("spend", "publish", "send", "account_change", "billing_change", "public_exposure", "delete"):
            assert rank([dict(task, **{wall: True})], {}) == []


if __name__ == "__main__":
    unittest.main()
