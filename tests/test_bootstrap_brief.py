"""Run the same brief and failure cases against the shipped command."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CHECK = runpy.run_path(str(SCRIPTS / "bootstrap_brief.py"))["check_bootstrap"]
COMMAND = [sys.executable, "-B", str(SCRIPTS / "verify_proof_loop.py"), "check-bootstrap", "--input"]


def brief():
    return {
        "banned_cliches": ["Speed lines", "Glowing keys", "Countdown", "Faux glitch", "Victory fanfare"],
        "non_art_constraint": "Players must keep both thumbs on the sticks.",
        "primary_evidence": "In trial 4 the left thumb left the stick at the first cue.",
        "universe_bible": {
            "why_exist": "Practice the one move the built-in lesson skips.",
            "hidden_rules": "Time keeps moving during the hint.",
            "audience_tension": "The player can finally steer while looking back.",
            "mechanics_and_taste": "A low click marks the turn without hiding the road.",
            "scalability": "Reuse the same turn with different approach speeds.",
        },
        "debate": {
            "mechanisms": ["Audio cue", "Tactile pulse", "Ghost trajectory"],
            "real_rival": {"work": "Corner practice, lesson 4", "evidence": "Top replay count in the series."},
        },
        "cheapest_falsifier": "Watch one returning player take the turn unaided.",
        "failure_threshold": "One missed turn on the first attempt.",
        "platforms": {
            "X": {
                "warmup_and_humanization": "Answer steering questions in my own voice before links.",
                "niche_engagement_position": "Join the weekly time trial thread with steering tips.",
                "native_entry_format": "Open with a silent loop of the missed turn and a question.",
                "sustainment_metric": "Repeat weekly above three player replies, drop below two.",
                "platform_falsifier": "Try one clip and stop if nobody explains the error.",
            },
        },
    }


def cli(raw):
    proc = subprocess.run(COMMAND + ["-"], input=raw, text=True, capture_output=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return proc.returncode, json.loads(proc.stdout)


class BriefTests(unittest.TestCase):
    def test_concept_and_rollout(self):
        data = brief()
        self.assertEqual(cli(json.dumps(data)), (0, {"allowed": True, "decision": "PASS", "errors": []}))
        data["platforms"] = {}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "brief.json"
            path.write_text(json.dumps(data), encoding="utf-8-sig")
            proc = subprocess.run(COMMAND + [str(path)], capture_output=True,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.assertEqual(proc.returncode, 0, proc.stdout)
            self.assertIs(json.loads(proc.stdout)["allowed"], True)

    def test_missing_and_filler_answers(self):
        data = brief()
        for record, keys in (
            (data, ("primary_evidence", "non_art_constraint", "cheapest_falsifier", "failure_threshold")),
            (data["universe_bible"], tuple(data["universe_bible"])),
            (data["debate"]["real_rival"], ("work", "evidence")),
            (data["platforms"]["X"], tuple(data["platforms"]["X"])),
        ):
            for key in keys:
                original = record.pop(key)
                self.assertTrue(CHECK(data), key)
                for value in ("", " \t", " T.B.D. ", "GOOD!", "n/a", "placeholder", "???", None, True, {}, [],
                              "X", "TBD after launch"):
                    with self.subTest(key=key, value=value):
                        record[key] = value
                        self.assertTrue(CHECK(data))
                record[key] = original
        self.assertEqual(CHECK(data), [])

    def test_short_or_duplicate_lists(self):
        data = brief()
        for record, name in ((data, "banned_cliches"), (data["debate"], "mechanisms")):
            items = record[name]
            last = items.pop()
            self.assertTrue(CHECK(data))
            for bad in (items[0].swapcase() + "!", "TBD", {}, False):
                items.append(bad)
                self.assertTrue(CHECK(data))
                items.pop()
            items.append(last)
        self.assertEqual(CHECK(data), [])

    def test_bad_shapes(self):
        for value in ([], None, False, {}, "text"):
            self.assertTrue(CHECK(value))
        for key in brief():
            data = brief()
            del data[key]
            self.assertTrue(CHECK(data), key)
            data[key] = ["fake"]
            self.assertTrue(CHECK(data), key)
        for entry in ({"X": None}, {"": brief()["platforms"]["X"]}, {"TBD": brief()["platforms"]["X"]}):
            self.assertTrue(CHECK(dict(brief(), platforms=entry)))

    def test_second_platform_cannot_hide_missing_x_warmup(self):
        data = brief()
        x = data["platforms"]["X"]
        data["platforms"] = {"TikTok": dict(x, native_entry_format="Show the failed turn in vertical video."), "X": x}
        self.assertEqual(CHECK(data), [])
        del x["warmup_and_humanization"]
        for value in (None, " good ", "TBD"):
            if value is not None:
                x["warmup_and_humanization"] = value
            code, result = cli(json.dumps(data))
            self.assertEqual(code, 2)
            self.assertIs(result["allowed"], False)
            self.assertEqual(result["errors"], ["platforms.X.warmup_and_humanization"])

    def test_cloned_research_and_duplicate_destinations(self):
        data = brief()
        x = data["platforms"]["X"]
        data["platforms"]["TikTok"] = {field: answer.upper() + "!" for field, answer in x.items()}
        self.assertEqual(CHECK(data), ["platforms.TikTok.repeated_research"])
        data["platforms"] = {"X": dict.fromkeys(x, "Have a conversation.")}
        self.assertEqual(CHECK(data), ["platforms.X.repeated_research"])
        data["platforms"] = {"X": x, " x ": dict(x, native_entry_format="Ask a question first.")}
        self.assertEqual(CHECK(data), ["platforms.name"])

    def test_missing_rival_or_mechanisms(self):
        for key in ("real_rival", "mechanisms"):
            data = brief()
            del data["debate"][key]
            self.assertTrue(CHECK(data))

    def test_invalid_json_and_shadowed_keys(self):
        valid = json.dumps(brief())
        for raw in ("", "{", "null", '{"extra": NaN,' + valid[1:], '{"platforms": {},' + valid[1:],
                    valid.replace('"X":', '"X": {}, "X":')):
            code, result = cli(raw)
            self.assertEqual(code, 2)
            self.assertIs(result["allowed"], False)
