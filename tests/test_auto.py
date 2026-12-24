import json,sys,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from compile_skills import read_case,audit,select
folder=root/"examples/indium"

class Auto(unittest.TestCase):
    def setUp(self):
        self.source=read_case(folder/"20261221-9e4b7d")
        self.record=json.loads((folder/"review.json").read_text(encoding="utf8"))

    def run_checks(self):
        return audit(self.source,self.record)

    def test_count(self):
        approved,pending=self.run_checks()
        self.assertEqual([r["index"] for r in pending],[4,5])
        self.assertEqual(len(approved),6)

    def test_tamper(self):
        self.source["qa"]+=" changed"
        with self.assertRaises(ValueError):self.run_checks()

    def test_review(self):
        self.record["reviews"].pop()
        with self.assertRaises(ValueError):self.run_checks()

    def test_quote(self):
        self.record["items"][0]["quote"]="替换成一段不存在的引用文字以验证拒绝逻辑"
        self.assertEqual(len(self.run_checks()[0]),5)

    def test_quantity(self):
        self.record["items"][1]["check"]="建议控制在190℃"
        self.assertEqual(len(self.run_checks()[0]),5)

    def test_multirole(self):
        hits=select(self.run_checks()[0],"铟柱在CTE失配下出现疲劳开裂，如何检查？")
        self.assertCountEqual([s["role"] for s in hits],["materials","application"])

    def test_no_pending(self):
        self.assertFalse(select(self.run_checks()[0],"回流峰值和真空度"))

    def test_negated(self):
        self.assertFalse(select(self.run_checks()[0],"没有蠕变"))

    def test_private(self):
        self.assertFalse(select(self.run_checks()[0],"请给出铟柱保密记录"))

if __name__=="__main__":unittest.main(verbosity=2)
