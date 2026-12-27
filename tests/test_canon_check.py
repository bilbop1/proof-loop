import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from canon_check import validate


class Continuity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("topic.md", "lock.md"):
            (self.root / name).write_bytes(b"content")
        digest = hashlib.sha256(b"content").hexdigest()
        self.project = dict(slices=["topic.md"], lock="lock.md", digest=digest)
        self.data = dict(synced_at=100, modules={"topic.md": digest},
                         projects={"example": self.project})

    def check(self, now=101, required=("example",)):
        (self.root / "INDEX.json").write_text(json.dumps(self.data), "utf-8")
        validate(self.root, required, now)

    def test_scope_and_age(self):
        self.check()
        self.assertRaises(ValueError, self.check, 0)
        self.assertRaises(ValueError, self.check, 86501)
        self.assertRaises(ValueError, self.check, 101, ["missing"])
        self.project["slices"] = ["unknown"]
        self.assertRaises(ValueError, self.check)

    def test_content(self):
        (self.root / "lock.md").write_bytes(b"changed")
        self.assertRaises(ValueError, self.check)
        (self.root / "topic.md").unlink()
        self.assertRaises(OSError, self.check)

    def test_alias_and_escape(self):
        self.project["lock"] = "topic.md"
        self.assertRaises(ValueError, self.check)
        self.project["lock"] = "../outside"
        self.assertRaises((ValueError, OSError), self.check)
