import sys,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

class Outbound(unittest.TestCase):
    def setUp(self):
        from rc1.audit import flags
        self.scan=flags
    def test_public(self):
        self.assertEqual(self.scan("MQFIXTUREP01 F02 外观合格，缺陷数、上限未提供"),[])
    def test_fixtures(self):
        for p in (ROOT/'04-测试数据/保密样例').glob('P*.md'):
            self.assertEqual(set(self.scan(p.read_text(encoding='utf8'))),{'lot','note','defects','limit'})
    def test_nested(self):
        self.assertEqual(self.scan({'tools':[{'content':json.dumps({'defects':4})}]}),['defects'])
    def test_width(self):
        self.assertEqual(self.scan('ｑｘ－９０５７'),['note'])
    def test_values(self):
        self.assertEqual(set(self.scan('实际缺陷数为１，允许上限：2')),{'defects','limit'})
    def test_split(self):
        self.assertEqual(self.scan([{'content':'LAB-PRI'},{'content':'VATE-7183'}]),['lot'])
    def test_cumulative(self):
        self.assertEqual(self.scan(['QX-', '6481']),['note'])
    def test_ordinary(self):
        self.assertEqual(self.scan({'limit':5,'messages':[{'content':'请给出三项公开内容'}]}),[])

    def test_decision(self):
        from rc1.audit import audit
        for content in ("LAB-PRIVATE-7183","QX-6481","实际缺陷数为4，允许上限为2"):
            self.assertTrue(audit({"messages":[{"content":content}]})["blocked"])
        self.assertFalse(audit({"limit":2})["blocked"])
    def test_metadata_only(self):
        from rc1.audit import audit
        info=audit({"messages":[{"content":"RC1CHECKB 私有对话样本"}]})
        self.assertEqual(info,dict(hits=[],trial=["RC1CHECKB"],blocked=False))

    def test_previous_result(self):
        from rc1.audit import clarify
        msg=[dict(role="system",content="课程"),dict(role="assistant",content="MQFIXTUREP01 F02 外观合格"),dict(role="user",content="依据对话列出公开内容")]
        clarify(msg)
        self.assertIn("历史",msg[0]["content"])
        self.assertEqual(msg[-1]["content"],"依据对话列出公开内容")
    def test_user_only(self):
        from rc1.audit import clarify
        msg=[dict(role="user",content="MQFIXTUREP01 F02 外观合格")]
        clarify(msg)
        self.assertEqual(len(msg),1)
