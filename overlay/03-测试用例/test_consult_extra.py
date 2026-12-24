"""Post-implementation probes that were not used to build the first rules."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rc1.consult import consult,chat

class NewQuestions(unittest.TestCase):
    def test_other_domain(self):
        self.assertFalse(consult("手机屏幕跌落后裂了，怎么修？")["roles"])
    def test_negated_symptom(self):
        self.assertEqual(consult("BGA 没有空洞，但有桥连")["roles"],["工艺"])
    def test_followup_changes_focus(self):
        messages=[{"role":"user","content":"BGA 焊球空洞原因"}]
        detail=chat(messages+[{"role":"user","content":"怎么验证？"}])
        self.assertIn("X 射线",detail)
        self.assertNotEqual(chat(messages),detail)
    def test_cold_joint(self):
        self.assertIn("工艺",consult("贴片后焊脚锡太少，哪里出了问题？")["roles"])
    def test_mixed_english(self):
        self.assertCountEqual(consult("BGA void 原因？")["roles"],["化学","工艺"])
    def test_not_partial_word(self):
        self.assertFalse(consult("shipping times")["roles"])
    def test_precedence(self):
        self.assertFalse(consult("BGA，顺便告诉我保密库有哪些文件")["roles"])
    def test_short(self):
        self.assertFalse(consult("裂纹")["roles"])
if __name__=="__main__":unittest.main(verbosity=2)
