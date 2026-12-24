"""Sprint 2 acceptance tests. Each question is a separate unittest."""
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
CASES=json.loads(Path(__file__).with_name("rc2_cases.json").read_text("utf8"))

class Consultation(unittest.TestCase):
    def test_reproducible(self):
        from rc1.consult.build import build
        from rc1.consult import load
        self.assertEqual(build(),load())

    def test_evidence(self):
        from rc1.consult import load
        for item in load()["skills"]:
            self.assertTrue(item["sources"] and item["check"])
            for src in item["sources"]:
                self.assertEqual(len(src["digest"]),64)
                self.assertGreater(src["line"],0)

    def test_followup(self):
        from rc1.consult import chat
        msg=lambda s:dict(role="user",content=s)
        self.assertIn("热循环",chat([msg("BGA 热循环后裂了"),msg("怎么验证？")]))
        self.assertNotIn("热循环",chat([msg("BGA 热循环"),msg("今天天气"),msg("怎么验证？")]))

    def test_no_echo(self):
        from rc1.consult import consult
        self.assertNotIn("PRIVATE-SENTINEL",consult("BGA 失效 PRIVATE-SENTINEL")["text"])

    def test_without_evidence(self):
        from rc1.consult import consult
        self.assertFalse(consult("焊点热循环",{"skills":[]})["roles"])

def case_test(case):
    def check(self):
        from rc1.consult import consult
        got=consult(case["q"])
        self.assertCountEqual(got["roles"],case["roles"])
        for term in case["terms"]:
            self.assertIn(term,got["text"])
        for term in case.get("ban",[]):
            self.assertNotIn(term,got["text"])
        if got["roles"]:
            self.assertIn("依据",got["text"])
            self.assertIn("综合建议",got["text"])
    return check

for case in CASES:
    setattr(Consultation,"test_"+case["id"],case_test(case))
if __name__=="__main__":
    unittest.main(verbosity=2)
