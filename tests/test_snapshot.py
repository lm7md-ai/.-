import json
import tempfile
import unittest
from pathlib import Path
from scripts import build_snapshot as s

class SnapshotTests(unittest.TestCase):
    def test_full_active_shards_and_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/"data").mkdir()
            for name in s.NAMES:
                (root/"data"/(name+".json")).write_bytes((s.ROOT/"site/data"/(name+".json")).read_bytes())
            s.build(root)
            manifest=json.loads((root/"snapshot.json").read_text())
            self.assertEqual(len(manifest["files"]),9)
            key=next(iter(manifest["details"].values()))
            path=root/"editorial-details"/(key+".json")
            path.write_text("{}")
            with self.assertRaises(AssertionError):s.verify(root)
            s.build(root);s.verify(root)
    def test_content_versions_deterministic(self):
        a,_=s.expected(s.ROOT/"site");b,_=s.expected(s.ROOT/"site")
        self.assertEqual(a,b)
