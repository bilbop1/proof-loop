"""Exercise the voice gate at the CLI boundary, plus its rules in-process."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from scripts import verify_proof_loop, voice_gate


class BioRulesTests(unittest.TestCase):
    def test_public_bio_only(self):
        for code, samples in {
            "DEV_PROCESS_LEAK": ("agent", "agents", "subagent", "subagents", "orchestrator",
                                 "context window", "voice_gate", "proof-loop"),
            "PROPERTY_DOX": ("12 acres", "0.5-acre", "acreage"),
            "FOUNDER_SLOGAN_SLOP": ("building in public", "proving it live", "1-person studio",
                                    "out-ship a whole studio", "working thesis:",
                                    "without making slop", "instead of hiring a whole team"),
        }.items():
            for sample in samples:
                with self.subTest(sample=sample):
                    draft = "I make radios.\n" + sample.upper()
                    report = voice_gate.evaluate(draft, "bio")
                    self.assertIn(code, report["reason_codes"])
                    self.assertEqual(report["findings"][0]["line"], 2)
                    self.assertNotIn(code, voice_gate.evaluate(draft)["reason_codes"])

    def test_opt_in_is_exact_and_local(self):
        rules = voice_gate.parse_profile(
            '{"registers":{"bio":{"allow_terms":["agents","12 acres"]}}}', "bio")
        report = voice_gate.evaluate("Agents on 12 acres", "bio", rules)
        self.assertTrue(report["ok"], report)
        self.assertEqual(len(report["allowed_by_profile"]), 2)
        self.assertFalse(voice_gate.evaluate("subagents on 13 acres", "bio", rules)["ok"])
        self.assertTrue(voice_gate.evaluate("I mend radio receivers.", "bio")["ok"])


ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "voice_gate.py"

DM = """Hey Sam, saw your post about the crane inspection backlog. I built a small tool that
reads the PDF reports and flags expired certs. It caught 14 out of 212 on the last batch I ran.
Want me to run it on one of yours? Takes about ten minutes. If it's useless, tell me and I'll drop it.
"""
APPLICATION = """I fix irrigation controllers for a living. Last spring a farmer handed me a dead unit and a
$2,400 quote for a new one. The fault was a 90 cent capacitor.

I took apart 31 more after that. Nineteen had the same failure. So I wrote a test rig that finds it in
four minutes, and I've been lending it to two repair shops since June. One of them broke it twice, which
is how I learned the clips were too weak.

The grant pays for 20 rigs and the parts to repair them. I don't know yet if shops will keep using it
once I stop visiting. That's the main thing I want to find out, and I'll publish the repair logs either way.
"""
BIO = """Dana Ortiz builds test equipment for old farm electronics. She spent eleven years as a field tech
before writing her first line of code. Her rigs are in two repair shops. She lives near a very loud grain elevator.
"""
SLOP_ESSAY = """I am thrilled to apply for this opportunity.
In today's rapidly evolving landscape, my work sits at the intersection of technology and community.
It is worth noting that I leverage robust systems to foster innovation.
Moreover, this grant would unlock the potential of countless makers.
In conclusion, it is a testament to what we can build as we embark on a journey together.
"""
SLOP_DM = """I hope this message finds you well! I've long admired your incredible work.
As a passionate builder, I'm uniquely positioned to help. No worries if your inbox is slammed!
"""
DASH_SPAM = """It's not just a tool \u2014 it's a movement. Not only does it save time, but it also builds trust.
This isn't a product. It's a promise \u2014 a bold one \u2014 and we mean it.
"""
FLAT_ESSAY = """The project helps local shops repair old equipment quickly. The team has built a rig that tests
each board. The shops do not have the tools to do this work. The grant will pay for parts and for some
training. The results will be shared with every shop we visit. The work is going to start in the early spring.
"""


def codes(text: str, register: str = "general", rules: dict | None = None) -> list[str]:
    profile = voice_gate.parse_profile(json.dumps(rules), register) if rules is not None else None
    return voice_gate.evaluate(text, register, profile)["reason_codes"]


class VoiceGateCliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name: str, content: str | bytes) -> Path:
        path = self.dir / name
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path

    def gate(self, expected: int, *argv, stdin: str | None = None, script: Path = GATE, command: tuple = ()) -> dict:
        proc = subprocess.run(
            [sys.executable, "-B", "-W", "error", str(script), *command, *map(str, argv)],
            input=(stdin or "").encode("utf-8"), capture_output=True, check=False,
        )
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        self.assertEqual(proc.stderr, b"")
        report = json.loads(proc.stdout)
        self.assertIs(report["ok"], expected == 0)
        return report

    def test_plain_builder_drafts_pass(self):
        for register, text in (("dm", DM), ("application", APPLICATION), ("bio", BIO)):
            with self.subTest(register=register):
                report = self.gate(0, self.write("draft.md", text), "--register", register)
                self.assertEqual((report["findings"], report["reason_codes"]), ([], []))

    def test_slop_essay_reports_exact_phrases_lines_and_codes(self):
        report = self.gate(2, self.write("draft.md", SLOP_ESSAY), "--register", "application")
        found = {(f["line"], f["code"], f["match"]) for f in report["findings"]}
        for expected in (
            (1, "AI_CLICHE", "thrilled to"),
            (2, "THROAT_CLEARING", "In today's rapidly evolving landscape"),
            (2, "AI_CLICHE", "landscape"),
            (2, "AI_CLICHE", "at the intersection of"),
            (3, "THROAT_CLEARING", "It is worth noting"),
            (3, "AI_CLICHE", "leverage"),
            (3, "AI_CLICHE", "robust"),
            (3, "AI_CLICHE", "foster"),
            (4, "AI_CLICHE", "Moreover"),
            (4, "AI_CLICHE", "unlock the potential"),
            (5, "AI_CLICHE", "In conclusion"),
            (5, "AI_CLICHE", "testament"),
            (5, "AI_CLICHE", "embark on a journey"),
        ):
            self.assertIn(expected, found)
        for finding in report["findings"]:
            self.assertIn(finding["match"], finding["excerpt"])
            self.assertTrue(finding["message"])

    def test_slop_dm_and_dash_antithesis_spam_block(self):
        report = self.gate(2, "-", "--register", "dm", stdin=SLOP_DM)
        self.assertEqual(report["reason_codes"], ["AI_CLICHE", "GLAZING", "HUMILITY_THEATER"])
        report = self.gate(2, "--register", "general", stdin=DASH_SPAM)
        self.assertEqual(report["reason_codes"], ["ANTITHESIS_CRUTCH", "EM_DASH_DENSITY"])
        self.assertEqual((report["metrics"]["antithesis"], report["metrics"]["em_dashes"]), (3, 3))

    def test_profile_bans_and_sentence_cap_block_a_draft_that_otherwise_passes(self):
        draft = self.write("draft.md", DM)
        profile = self.write("voice.json", json.dumps({"banned_terms": ["backlog", "cert*"], "max_mean_sentence_words": 8}))
        self.gate(0, draft, "--register", "dm")
        report = self.gate(2, draft, "--register", "dm", "--profile", profile)
        self.assertEqual(report["reason_codes"], ["PROFILE_BANNED_TERM", "SENTENCE_LENGTH"])
        self.assertEqual([f["match"] for f in report["findings"] if f["code"] == "PROFILE_BANNED_TERM"], ["backlog", "certs"])
        self.assertEqual(report["limits"]["max_mean_sentence_words"], 8)

    def test_unusable_profiles_fail_closed_on_a_clean_draft(self):
        draft = self.write("draft.md", DM)
        bad = {
            "not_json": "# Voice\nShort sentences.",
            "not_object": "[]",
            "empty": "{}",
            "notes_only": '{"notes": "short"}',
            "empty_register": '{"registers": {"dm": {}}}',
            "typo_key": '{"banned_term": ["x"]}',
            "typo_in_other_register": '{"plain_english": true, "registers": {"bio": {"max_words": 3}}}',
            "unknown_register": '{"registers": {"tweet": {"plain_english": true}}}',
            "string_for_list": '{"banned_terms": "synergy"}',
            "number_in_list": '{"banned_terms": [3]}',
            "blank_term": '{"banned_terms": [" "]}',
            "bare_wildcard": '{"banned_terms": ["*"]}',
            "string_number": '{"max_mean_sentence_words": "12"}',
            "bool_number": '{"max_antithesis": true}',
            "nan": '{"max_mean_sentence_words": NaN}',
            "negative": '{"min_burstiness_cv": -1}',
            "zero_cap": '{"max_mean_sentence_words": 0}',
            "duplicate_key": '{"plain_english": true, "plain_english": false}',
            "ban_and_allow": '{"banned_terms": ["Robust"], "allow_terms": ["robust"]}',
            "bad_swap": '{"plain_swaps": {"utilize": ""}}',
            "not_utf8": b"\xff\xfe{\x00}\x00",
        }
        for name, content in bad.items():
            with self.subTest(profile=name):
                raw = content if isinstance(content, bytes) else content.encode()
                with self.assertRaises(voice_gate.InvalidInput) as caught:
                    voice_gate.parse_profile(voice_gate._read(str(self.write("voice.json", raw)), "INVALID_PROFILE"), "dm")
                self.assertEqual(caught.exception.code, "INVALID_PROFILE")
        self.assertEqual(self.gate(2, draft, "--profile", self.write("voice.json", "{"))["reason_codes"], ["INVALID_PROFILE"])
        for missing in (self.dir / "missing.json", self.dir, "-"):
            self.assertEqual(self.gate(2, draft, "--profile", missing)["reason_codes"], ["INVALID_PROFILE"])

    def test_unusable_drafts_and_arguments_fail_closed(self):
        self.assertEqual(self.gate(2, self.dir / "missing.md")["reason_codes"], ["INVALID_DRAFT"])
        self.assertEqual(self.gate(2, self.write("utf16.md", DM.encode("utf-16")))["reason_codes"], ["INVALID_DRAFT"])
        for empty in ("", " \n\n", "---\n***\n"):
            self.assertEqual(self.gate(2, stdin=empty)["reason_codes"], ["EMPTY_DRAFT"])
        for argv in (("--register", "tweet"), ("--profil", "x"), ("a", "b")):
            self.assertEqual(self.gate(2, *argv)["reason_codes"], ["INVALID_ARGUMENTS"])

    def test_byte_order_mark_is_accepted(self):
        profile = self.write("voice.json", b"\xef\xbb\xbf" + b'{"plain_english": true}')
        self.gate(0, self.write("draft.md", b"\xef\xbb\xbf" + DM.encode()), "--profile", profile)

    def test_verifier_runs_the_same_gate(self):
        script = ROOT / "scripts" / "verify_proof_loop.py"
        draft = self.write("draft.md", SLOP_ESSAY)
        self.assertEqual(
            self.gate(2, draft, "--register", "application", script=script, command=("check-voice",)),
            self.gate(2, draft, "--register", "application"),
        )
        self.gate(0, self.write("clean.md", DM), script=script, command=("check-voice",))
        self.gate(2, "--register", "tweet", script=script, command=("check-voice",))


class VoiceGateRuleTests(unittest.TestCase):
    def test_every_named_cliche_blocks_alone(self):
        for phrase in (
            "We delve into repairs.", "A tapestry of parts.", "It is a testament to work.", "This underscores the need.",
            "The repair landscape is hard.", "I am deeply passionate.", "I was thrilled to join.",
            "I hope this message finds you well.", "I work at the intersection of art and code.", "We leverage parts.",
            "We foster trust.", "A robust plan.", "Moreover, it works.", "Furthermore, it works.", "In conclusion, it works.",
            "It is worth noting that it works.", "It's worth noting that it works.", "We embark on a new journey.",
            "It is a game-changer.", "It is a game changer.", "Unlock the potential of shops.", "A cutting edge rig.",
            "Your post caught my eye.", "It moved the needle.", "No worries if your inbox is slammed.",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(codes(phrase))

    def test_literal_uses_pass(self):
        for phrase in (
            "I shoot landscape photos.", "I grew up in foster care.", "She fosters dogs.", "He teaches the New Testament.",
            "Use underscores in file names.", "We used robust standard errors.", "The shop is at the intersection of 5th and Oak.",
            "The leverage ratio fell.", "See https://example.com/delve-robust-tapestry for logs.",
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(codes(phrase), [])

    def test_formatting_does_not_hide_a_phrase(self):
        for phrase in (
            "It\u2019s worth noting this.", "I work at the\nintersection of art and code.", "We de\u200blve into it.",
            "We **delve** into it.", "We _delve_ into it.", "I am deeply **passionate**.", "\uff44\uff45\uff4c\uff56\uff45 in.",
            "WE DELVE IN.", "It is a game\u2011changer.",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(codes(phrase))
        self.assertEqual(codes("We met at the\n\nintersection of two roads."), [])

    def test_antithesis_limits(self):
        one = "It's not just a tool, it's a habit. We ship on Friday."
        self.assertEqual(codes(one, "application"), [])
        self.assertEqual(codes(one, "dm"), ["ANTITHESIS_CRUTCH"])
        self.assertEqual(codes(one + " Not only is it cheap, but it lasts.", "application"), ["ANTITHESIS_CRUTCH"])
        self.assertEqual(codes(one, "dm", {"max_antithesis": 1}), [])
        self.assertEqual(codes("It's not done yet. It's missing the rollback path.", "dm"), [])

    def test_dash_limits(self):
        self.assertEqual(codes("I built it in June \u2014 it still runs."), [])
        self.assertEqual(codes("I built it \u2014 in June \u2014 and it runs."), ["EM_DASH_DENSITY"])
        self.assertEqual(codes("I built it -- in June -- and it runs."), ["EM_DASH_DENSITY"])
        self.assertEqual(codes("I built it in June \u2014 it still runs.", rules={"max_em_dashes_per_100w": 0}), ["EM_DASH_DENSITY"])
        self.assertEqual(codes("Run it with --profile and --register.\n\n---\n\nIt was open 9\u20135."), [])

    def test_sentence_length_defaults_and_baseline(self):
        long = " ".join(["the shop runs the rig and logs each board"] * 5) + "."
        self.assertEqual(codes(long), ["SENTENCE_LENGTH"])
        self.assertEqual(codes(APPLICATION, "application", {"baseline_mean_sentence_words": 12}), [])
        self.assertEqual(codes(APPLICATION, "application", {"baseline_mean_sentence_words": 7}), ["SENTENCE_LENGTH"])
        # With both set, the stricter one wins.
        both = {"baseline_mean_sentence_words": 12, "max_mean_sentence_words": 10}
        self.assertEqual(codes(APPLICATION, "application", both), ["SENTENCE_LENGTH"])

    def test_abbreviations_do_not_split_sentences(self):
        text = ("We ran A vs. B at 9 a.m. and won. Dr. Lee, e.g. the vet on Main St. near us, agreed. "
                "Mr. Cho, i.e. my boss, did too. It ended at 5 p.m. We left. So did I. Version 3.5 shipped.")
        normal, _ = voice_gate.normalize(text)
        self.assertEqual([normal[a:b].strip() for a, b, _ in voice_gate.sentences(normal)], [
            "We ran A vs. B at 9 a.m. and won.", "Dr. Lee, e.g. the vet on Main St. near us, agreed.",
            "Mr. Cho, i.e. my boss, did too.", "It ended at 5 p.m.", "We left.", "So did I.", "Version 3.5 shipped.",
        ])

    def test_chat_lines_and_wrapped_paragraphs_count_correctly(self):
        self.assertEqual(len(voice_gate.sentences("hey, quick one\nsaw your post\nbuilt a thing")), 3)
        self.assertEqual(len(voice_gate.sentences(BIO)), 4)

    def test_burstiness_and_contractions_are_opt_in_thresholds(self):
        rhythm, casual = {"min_burstiness_cv": 0.4}, {"min_contractions_per_100w": 1.5}
        self.assertEqual(codes(FLAT_ESSAY, "application"), [])
        self.assertEqual(codes(FLAT_ESSAY, "application", rhythm), ["FLAT_RHYTHM"])
        self.assertEqual(codes(FLAT_ESSAY, "application", casual), ["LOW_CONTRACTIONS"])
        self.assertEqual(codes(APPLICATION, "application", {**rhythm, **casual}), [])
        report = voice_gate.evaluate(FLAT_ESSAY, "application", voice_gate.parse_profile(json.dumps(casual), "application"))
        self.assertEqual((report["findings"][0]["match"], report["findings"][0]["line"]), ("do not", 2))

    def test_contractions_exclude_possessives(self):
        metric = lambda text: voice_gate.evaluate(text)["metrics"]["contractions_per_100w"]
        self.assertEqual(metric("Dana's rig broke the farmer's board."), 0)
        self.assertEqual(metric("It's fine and I don't mind, we\u2019ll go."), 37.5)

    def test_skipped_averages_are_reported(self):
        profile = voice_gate.parse_profile('{"min_burstiness_cv": 0.4, "min_contractions_per_100w": 1.5}', "dm")
        report = voice_gate.evaluate("The rig is ready. Want one?", "dm", profile)
        self.assertTrue(report["ok"])
        self.assertEqual(report["not_checked"], ["min_burstiness_cv", "min_contractions_per_100w"])

    def test_registers_override_numbers_and_extend_lists(self):
        rules = {"banned_terms": ["crane"], "max_mean_sentence_words": 30,
                 "registers": {"dm": {"banned_terms": ["backlog"], "max_mean_sentence_words": 5}}}
        self.assertEqual(codes(DM, "general", rules), ["PROFILE_BANNED_TERM"])
        self.assertEqual(codes(DM, "dm", rules), ["PROFILE_BANNED_TERM", "SENTENCE_LENGTH"])
        report = voice_gate.evaluate(DM, "dm", voice_gate.parse_profile(json.dumps(rules), "dm"))
        self.assertEqual([f["match"] for f in report["findings"] if f["code"] == "PROFILE_BANNED_TERM"], ["crane", "backlog"])

    def test_allowed_terms_are_waived_visibly_and_narrowly(self):
        text = "The robust clamp held. We leverage it."
        report = voice_gate.evaluate(text, "general", voice_gate.parse_profile('{"allow_terms": ["robust"]}', "general"))
        self.assertEqual([f["match"] for f in report["findings"]], ["leverage"])
        self.assertEqual([a["match"] for a in report["allowed_by_profile"]], ["robust"])

    def test_plain_english_rules(self):
        text = "We utilize the rig in order to test remuneration."
        self.assertEqual(codes(text), [])
        report = voice_gate.evaluate(text, "general", voice_gate.parse_profile(
            '{"plain_english": true, "plain_swaps": {"remuneration": "pay"}}', "general"))
        self.assertEqual({f["match"] for f in report["findings"]}, {"utilize", "in order to", "remuneration"})
        self.assertEqual(report["reason_codes"], ["PLAIN_ENGLISH"])

    def test_custom_terms_match_whole_words_and_wrapped_phrases(self):
        self.assertEqual(codes("The category moved.", rules={"banned_terms": ["cat"]}), [])
        self.assertEqual(codes("Let me circle\nback.", rules={"banned_terms": ["circle back"]}), ["PROFILE_BANNED_TERM"])
        self.assertEqual(codes("A follow-up.", rules={"banned_terms": ["follow up"]}), ["PROFILE_BANNED_TERM"])
        self.assertEqual(codes("Wow!! Nice.", rules={"banned_terms": ["!!"]}), ["PROFILE_BANNED_TERM"])

    def test_social_bio_ai_slogans_and_staccato_tricolons_fail_closed(self):
        for bad, expected in (
            ("No traditional code. No team. No slop.", "STACCATO_TRICOLON"),
            ("No fluff. No hype. Just results.", "STACCATO_TRICOLON"),
            ("Compute got cheap. Judgment and verification didn't.", "ANTITHESIS_CRUTCH"),
            ("Code is free. Taste isn't.", "ANTITHESIS_CRUTCH"),
            ("Building the proof in public.", "SOCIAL_SLOGAN_SLOP"),
            ("Proving it live every week.", "SOCIAL_SLOGAN_SLOP"),
            ("Working thesis: clear intent beats headcount.", "SOCIAL_SLOGAN_SLOP"),
            ("Proving one person can out-ship a whole studio.", "SOCIAL_SLOGAN_SLOP"),
            ("Running a 1-person studio from scratch.", "SOCIAL_SLOGAN_SLOP"),
            ("Obsessed with craft and turning chaos into reality.", "SOCIAL_SLOGAN_SLOP"),
        ):
            with self.subTest(bad=bad):
                self.assertIn(expected, codes(bad, "bio"))
        for clean_bio in (
            BIO,
            "fixing broken irrigation rigs and logging what actually breaks.",
            "making videos, software, and music until something sticks.",
        ):
            with self.subTest(clean_bio=clean_bio):
                self.assertEqual(codes(clean_bio, "bio"), [])

    def test_degenerate_text_stays_fast(self):
        started = time.perf_counter()
        for text in ("." * 20_000 + "x", "\n" * 20_000 + "x", "not just " * 2_000, "a\n" * 10_000):
            voice_gate.evaluate(text)
        self.assertLess(time.perf_counter() - started, 20)


class AuthorVoiceWiringTests(unittest.TestCase):
    def test_guide_example_profile_is_valid(self):
        guide = (ROOT / "references" / "author-voice.md").read_text(encoding="utf-8")
        example = guide.split("```json\n")[1].split("```")[0]
        for register in voice_gate.REGISTERS:
            voice_gate.parse_profile(example, register)
        documented = set(voice_gate.re.findall(r"`([a-z_0-9]+)`", guide))
        self.assertLessEqual(voice_gate.RULE_KEYS, documented)

    def test_verifier_pins_the_guide_routes_and_personal_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            for rel in ("SKILL.md", "README.md", "references/author-voice.md", "scripts/voice_gate.py"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / rel, root / rel)
            check = verify_proof_loop.check_author_voice
            self.assertEqual(check(root), [])

            guide = root / "references" / "author-voice.md"
            original = guide.read_text(encoding="utf-8")
            for name, pattern in verify_proof_loop.AUTHOR_VOICE_REFERENCE_PATTERNS.items():
                with self.subTest(removed=name):
                    guide.write_text(pattern.sub("REMOVED", original), encoding="utf-8")
                    self.assertEqual(check(root), [f"MISSING_AUTHOR_VOICE_RULE:references/author-voice.md:{name}"])
            guide.write_text(original, encoding="utf-8")

            for label in ("SKILL.md", "README.md"):
                surface = root / label
                text = surface.read_text(encoding="utf-8")
                surface.write_text(text.replace("author-voice.md", "gone.md").replace("voice_gate.py", "gone.py"), encoding="utf-8")
                self.assertEqual(check(root), [f"MISSING_AUTHOR_VOICE_RULE:{label}:route", f"MISSING_AUTHOR_VOICE_RULE:{label}:gate"])
                surface.write_text(text, encoding="utf-8")

            (root / "references" / "Voice-Profile.md").write_text("private", encoding="utf-8")
            self.assertEqual(check(root), ["PERSONAL_VOICE_PROFILE_IN_REPO:references/Voice-Profile.md"])


if __name__ == "__main__":
    unittest.main()
