import tempfile
import unittest
from pathlib import Path
from story import Story

class NotebookTests(unittest.TestCase):
    def test_funding_and_deferral(self):
        s=Story()
        self.assertFalse(s.decide(True))
        for i in range(2):
            s.stage=3
            self.assertTrue(s.decide(True))
        self.assertEqual(s.budget,5)
        s.stage=3
        self.assertFalse(s.decide(True))
        self.assertEqual(s.chapter,2)
        self.assertTrue(s.decide(False))
        self.assertFalse(s.decide(True))
    def test_save_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.json";s=Story();s.stage=3;s.decide(True)
            s.write(p);self.assertEqual(s,Story.read(p))
            p.write_text("{");self.assertIsNone(Story.read(p))

if __name__=="__main__":unittest.main()
