import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from replay import verify, mine, digest

class Workflow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src=Path(tmp.name)

    def test_changed_input(self):
        p=self.src/"report.md"
        p.write_text("first")
        expected={p.name:digest(p.read_bytes())}
        p.write_text("changed")
        with self.assertRaises(ValueError):verify(self.src,expected)

    def test_missing_input(self):
        with self.assertRaises(ValueError):verify(self.src,{"x":"x"})

    def test_new_file(self):
        p=self.src/"new-process.md"
        p.write_text("助焊剂残留引起漏电，需要检查清洗记录。",encoding="utf8")
        hits=mine(self.src,{"残留":["漏电"]})
        self.assertEqual(hits,[])
        (self.src/"new-qa.md").write_text("review")
        (self.src/"new.md").write_text("summary")
        hits=mine(self.src,{"残留":["漏电"]})
        self.assertEqual(hits[0]["role"],"工艺")
        self.assertEqual(hits[0]["topic"],"残留")
        self.assertEqual(hits[0]["line"],1)
        self.assertIn("检查清洗记录",hits[0]["clause"])
        p.write_text("只剩一条无关记录。",encoding="utf8")
        self.assertEqual(mine(self.src,{"残留":["漏电"]}),[])

if __name__=="__main__":unittest.main()
