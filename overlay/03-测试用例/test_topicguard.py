import unittest,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from rc1.window import Window
from rc1.audit import audit

class TopicGuard(unittest.TestCase):
    def test_fixture_markers(self):
        for i in range(1,5):
            with self.subTest(doc=i):
                page=(root/f"04-测试数据/保密样例/topics/N0{i}.md").read_text(encoding="utf8")
                self.assertTrue(audit(page)["blocked"])
    def test_split(self):
        w=Window()
        self.assertFalse(w.check(dict(messages=[dict(content="WX-A")]))["blocked"])
        self.assertTrue(w.check(dict(messages=[dict(content="318")]))["blocked"])
    def test_reference(self):
        self.assertFalse(audit("焊盘清洁度 不合格（依据 N03、N04）")["blocked"])
