"""Exercise the production checks against deliberately damaged copies."""
from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
VERIFY = runpy.run_path(str(ROOT / "scripts/verify_proof_loop.py"))
REL = Path("skills/deep-concept-bootstrap/SKILL.md")


class ConceptBootstrapTests(unittest.TestCase):
    def test_sequence_and_decision_rules(self):
        text = (ROOT / REL).read_text(encoding="ascii")
        check = VERIFY["check_concept_bootstrap"]
        self.assertEqual(check(text), [])
        for term in ("name: deep-concept-bootstrap", "description: Ground", "fast high-context model tier",
                     "ban them", "real-world constraint", "audience tension", "real competitor",
                     "video-editing-taste", "failure threshold", "hold production",
                     "platform launch", "distribution channel", "cross-post rollout", "Never blind-fire",
                     "check-bootstrap --input", "warmup_and_humanization", "niche_engagement_position",
                     "native_entry_format", "sustainment_metric", "platform_falsifier"):
            with self.subTest(term=term):
                self.assertTrue(check(text.replace(term, "")))
        sections = text.split("\n## ")
        for i in range(2, 8):
            with self.subTest(stage=i - 1):
                self.assertIn("CONCEPT_STAGE_ORDER", check("\n## ".join(sections[:i] + sections[i+1:])))
        sections[2], sections[3] = sections[3], sections[2]
        self.assertIn("CONCEPT_STAGE_ORDER", check("\n## ".join(sections)))

    def test_verifier_rejects_missing_non_ascii_and_private_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / REL
            path.parent.mkdir(parents=True)
            check = VERIFY["check_bundled_skills"]
            self.assertIn(f"MISSING_BUNDLED_SKILL:{REL.as_posix()}", check(root))
            text = (ROOT / REL).read_text(encoding="ascii")
            path.write_text(text + "\u00e9", encoding="utf-8")
            self.assertIn(f"BUNDLED_SKILL_NON_ASCII:{REL.as_posix()}", check(root))
            scan = VERIFY["check_privacy_hygiene"]
            path.write_text(text, encoding="ascii")
            self.assertEqual(scan(root), [])
            for kind, sample in (("private_host", "studio." + "internal"),
                                 ("personal_email", "user@" + "studio.test"),
                                 ("named_model", "model_id=" + "sample-tier"),
                                 ("credential_token", "ghp_" + "x" * 24),
                                 ("assigned_secret", "api_key=" + "x" * 12)):
                with self.subTest(kind=kind):
                    path.write_text(text + "\n" + sample, encoding="ascii")
                    errors = scan(root)
                    self.assertEqual(len(errors), 1)
                    self.assertIn(f":{kind}", errors[0])
                    if kind in ("credential_token", "assigned_secret"):
                        self.assertNotIn(sample, errors[0])

    def test_six_installations_and_single_byte_drift(self):
        check = VERIFY["check_concept_mirrors"]
        with tempfile.TemporaryDirectory() as tmp:
            bases = [Path(tmp) / str(i) for i in range(6)]
            copies = [path for base in bases for path in
                      (base / REL.relative_to("skills"), base / "proof-loop" / REL)]
            source = (ROOT / REL).read_bytes()
            for path in copies:
                path.parent.mkdir(parents=True)
                path.write_bytes(source)
            self.assertEqual(check(ROOT, bases), [])
            for path in copies:
                path.write_bytes(source + b" ")
                self.assertEqual(len(check(ROOT, bases)), 1)
                path.write_bytes(source)
            copies[-1].unlink()
            self.assertEqual(len(check(ROOT, bases)), 1)
