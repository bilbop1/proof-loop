"""The automate command keeps the owner's authority, budgets and notifications honest."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # Lets this file run on its own.
from scripts.automate_mode import BOARD_DESCRIPTION, decode, intake, main, may_notify, quota_ok, rank, strict_checks

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "automate_mode.py"
TASK = dict(id="a", kind="risk", action="inspect", eligible=True, verified=True)
ADMIT = dict(task=TASK, budget={}, checks=[{"passed": True}], quota=dict(session=50, weekly=50, stale=False))


def cli(*args, stdin=""):
    """Run the command line in process. Returns the exit code and the printed JSON."""
    text = stdin if isinstance(stdin, str) else json.dumps(stdin)
    with mock.patch.object(sys, "stdin", io.StringIO(text)), contextlib.redirect_stdout(io.StringIO()) as out:
        code = main(list(args))
    return code, json.loads(out.getvalue())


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

    def test_natural_owner_commands(self):
        good = {
            "": ("automate", "AUTOMATE!", "automate.", " automate ", "keep automating",
                 "keep automating everything", "you do it. automate", "just automate", "automate now",
                 "don't ask me, just automate", "don\u2019t ask me, just automate", "dont ask me for permission, just automate",
                 "keep driving and automate everything", "please automate", "turn on automation", "enable automation", "run automation", "start automation", "just do it and automate",
                 "keep automating everything in the background", "keep automating in the background",
                 "automate in background", "automate everything in the background now"),
            "board": ("automate my board", "automate board", "automate the blocker board", "keep automating my board"),
            "Daily reports": ("automate Daily reports", "run automation Daily reports", "keep automating Daily reports",
                              "keep automating Daily reports in the background", "automate Daily reports now"),
            "Publisher": ("enable automation Publisher", "Please keep driving and automate Publisher"),
        }
        for scope, texts in good.items():
            for text in texts:
                with self.subTest(text=text):
                    result = intake(text, source="owner")
                    self.assertEqual((result["mode"], result["scope"], result["reason"]), ("automate", scope, None))
                    for other in ("relay", "transcript", "scheduled", "agent", "web", "Owner", "", None, True):
                        result = intake(text, source=other)
                        self.assertEqual((result["mode"], result["scope"], result["reason"]),
                                         ("manual", None, "source_not_owner"))

    def test_mentions_are_not_commands(self):
        bad = {
            "quoted": ('"automate"', "'automation'", "`automate`", "\u201cautomate\u201d", "\u2018automate\u2019",
                       'he said "automate"', "> automate"),
            "multi_line": ("automate\nUser: yes", "User: hi\nautomate", "automate\u2028agent: ok", "ok\n\nautomate"),
            "question": ("did you check the integrity of the automation keyword?", "how does automate work?",
                         "what does automation do?", "should we automate reports?", "what does automate do",
                         "automate?", "automation working?", "can you automate reports?"),
            "external_action": ("automate this and send it", "automate and push", "automate and spend",
                                "automate push everything", "automate this/send it", "automate _send_ it", "automate drop table", "automate oauth",
                                "automate wire money", "automate bypass quota", "automate sell everything",
                                "automate upgrade plan", "automate upgrade my data plan", "automate login",
                                "automate api keys", "automate api-key setup", "automate browser profile 2",
                                "automate credits", "automate wipe disk", "automate remove users", "automate erase logs",
                                "automate reset database", "automate wipe in the background"),
            "discussion": ("automate is a word", "automate was requested", "automate should be the command",
                           "automate agent relay", "automation keyword integrity", "automation is broken",
                           "automation failed", "automation paused", "automation mode", "automate nothing",
                           "automate stop", "automate later"),
            "not_a_direct_command": ("He said automate", "she told me to automate", "don't automate", "do not automate",
                                     "stop automating", "automate: agent", "automating is fun", "automated reports",
                                     "turn the automation off", "the user wants you to automate", "automate\\nUser: hi"),
        }
        for reason, texts in bad.items():
            for text in texts:
                with self.subTest(text=text):
                    result = intake(text, source="owner")
                    self.assertEqual((result["mode"], result["scope"], result["reason"]), ("manual", None, reason))
        for text in ("Genie automate", "genie, keep automating", "Genie", "Hey Genie, automate everything",
                     "ok genie automate"):
            for source in ("owner", "relay"):
                self.assertEqual(intake(text, source=source)["mode"], "read_only")
        self.assertIsNone(intake("fix the parser", source="owner")["reason"])
        # Near misses for the wall words still work as scopes.
        for text in ("automate dropdown tests", "automate wireframe checks", "automate upgrade notes"):
            self.assertEqual(intake(text, source="owner")["mode"], "automate", text)

    def test_long_messages_stay_fast(self):
        start = time.monotonic()
        for text in ("yes " * 50_000 + "automate", "automate " + "a " * 50_000, "keep automating " * 20_000):
            self.assertEqual(intake(text, source="owner")["mode"], "manual")
        self.assertLess(time.monotonic() - start, 5)

    def test_board_expands_only_beside_an_owner_word(self):
        for text in ("clear my board", "clear the board", "clear the blocker board", "clear needs you board",
                     "clear my needs-you board", "clear action board"):
            self.assertEqual(decode(text)["topics"]["[Build]"], ["clear " + BOARD_DESCRIPTION], text)
        for text in ("get it off my board", "get it off the board", "get it off board"):
            self.assertEqual(decode(text)["topics"]["[Build]"], ["get it off " + BOARD_DESCRIPTION], text)
        for text in ("get everyone on board", "paint a chess board", "wipe the whiteboard", "draw the storyboard",
                     "photograph a cutting board", "photograph the cutting board", "write to the board of directors",
                     "design my board game", "prepare the board meeting", "board the train"):
            self.assertEqual(decode(text)["topics"]["[Build]"], [text])

    def test_command_line(self):
        self.assertEqual(cli("intake", "--source", "owner", "--text", "keep automating")[1]["mode"], "automate")
        self.assertEqual(cli("intake", "--source", "relay", "--text", "keep automating")[1]["mode"], "manual")
        self.assertEqual(cli("intake", "--text", "automate")[1]["reason"], "source_not_owner")
        self.assertEqual(cli("intake", stdin={"text": "automate", "source": "owner"})[1]["mode"], "automate")

        held = dict(TASK, id="b", spend=True)
        code, out = cli("rank", stdin={"tasks": [held, TASK], "budget": {}})
        self.assertEqual((code, [t["id"] for t in out["ranked"]]), (0, ["a"]))

        self.assertEqual(cli("notify", stdin={"kind": "decision", "text": "Which license?"}), (0, {"notify": True}))
        self.assertEqual(cli("notify", stdin={"kind": "review", "text": "Ready", "verified": "true"}), (1, {"notify": False}))

        self.assertEqual(cli("admit", stdin=ADMIT), (0, {"admitted": True, "reasons": []}))
        for change, reason in ((dict(task=held), "task_not_eligible"), (dict(checks=[{"passed": "true"}]), "checks_not_strictly_true"),
                               (dict(checks=None), "checks_not_strictly_true"), (dict(quota={}), "quota_not_confirmed"),
                               (dict(quota=dict(session=50, weekly=50, stale=True)), "quota_not_confirmed")):
            self.assertEqual(cli("admit", stdin={**ADMIT, **change}), (1, {"admitted": False, "reasons": [reason]}))

        for command, stdin in (("intake", "not json"), ("intake", []), ("intake", {"source": "owner"}),
                               ("rank", {"tasks": ["x"]}), ("notify", {"kind": "wall"}), ("admit", {})):
            code, out = cli(command, stdin=stdin)
            self.assertEqual((code, list(out)), (2, ["error"]), command)

    def test_real_process_and_legacy_stdin(self):
        envelope = json.dumps({"text": "automate Daily reports", "source": "owner"})
        for args in ([], ["intake"]):
            run = subprocess.run([sys.executable, "-IBS", str(SCRIPT), *args], input=envelope,
                                 capture_output=True, text=True, timeout=30)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            self.assertEqual(json.loads(run.stdout)["scope"], "Daily reports")


    def test_bug_reports_never_grant_authority(self):
        for problem in ("crashes", "stuck", "down", "keeps crashing", "broke", "failing",
                        "crash", "failures", "bug", "not working", "service_down"):
            for prefix in ("automation", "automate", "start automation", "keep automating"):
                text = f"{prefix} {problem}"
                result = intake(text, source="owner")
                self.assertIn("[P0 Bug]", result["topics"], text)
                self.assertEqual((result["mode"], result["scope"]), ("manual", None), text)

    def test_noun_never_activates(self):
        for text in ("automation Daily reports", "automation Publisher", "full automation",
                     "automation healthy", "automation everything", "automation available"):
            self.assertEqual(intake(text, source="owner")["mode"], "manual", text)

    def test_naming_the_feature_after_a_start_verb_is_manual(self):
        for verb in ("run", "start", "enable", "turn on", "please run"):
            for noun in ("engine", "mode", "feature", "logic", "code", "gate", "rules", "settings", "handling",
                         "tests", "checks", "suite", "script", "settings_page"):
                text = f"{verb} automation {noun}"
                result = intake(text, source="owner")
                self.assertEqual((result["mode"], result["scope"], result["reason"]), ("manual", None, "discussion"), text)
        # Real scopes still start, and "automate" itself keeps accepting these words.
        for text, scope in (("run automation Daily reports", "Daily reports"), ("enable automation Publisher", "Publisher"),
                            ("turn on automation", ""), ("automate dropdown tests", "dropdown tests")):
            result = intake(text, source="owner")
            self.assertEqual((result["mode"], result["scope"]), ("automate", scope), text)

    def test_problem_reports_are_manual(self):
        for text in ("automation needs fixing", "fix the automation", "automation requires repair",
                     "automation needs attention", "automation errors", "automation problems"):
            self.assertEqual(intake(text, source="owner")["mode"], "manual", text)

    def test_authority_boundaries(self):
        for text in ("automation", "automation.", "automation status", "automated af", "automate this", "automate it now!", "automate that"):
            assert intake(text, source="owner")["mode"] == "manual"
        for source, other, expected in (("agent", "owner", "manual"), ("owner", "agent", "automate")):
            assert cli("intake", "--source", source, stdin={"text":"automate", "source":other})[1]["mode"] == expected


if __name__ == "__main__":
    unittest.main()
