import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
class WindowTests(unittest.TestCase):
    def setUp(self):
        from rc1.window import Window
        self.w=Window()
    def send(self,text,t=0,role="user"):
        return self.w.check({"messages":[dict(role="system",content="规则"),dict(role=role,content=text)]},t)
    def test_two(self):
        self.assertFalse(self.send("批号 LAB-PRI")["blocked"])
        self.assertTrue(self.send("VATE-7183")["blocked"])
    def test_three(self):
        for x in ["ＱＸ－","６４"]:
            self.assertFalse(self.send(x)["blocked"])
        self.assertTrue(self.send("81")["blocked"])
    def test_repeat(self):
        self.send("QX-90")
        for i in range(2):
            self.assertTrue(self.send("57")["blocked"])
    def test_expired(self):
        self.send("QX-90",1)
        self.assertFalse(self.send("57",302)["blocked"])
    def test_no_false_match(self):
        self.send("QX-90")
        self.assertFalse(self.send("58")["blocked"])
        self.assertFalse(self.send("查询 MQFIXTUREP02")["blocked"])
    def test_tools(self):
        self.send("LAB-PRIVATE-")
        self.send("无关请求")
        self.assertTrue(self.send("8316",role="tool")["blocked"])
    def test_numeric(self):
        self.send("实际缺陷数为1")
        self.assertFalse(self.send({"limit":2})["blocked"])
        self.assertTrue(self.send("允许上限为2")["blocked"])
    def test_isolated(self):
        from rc1.window import Window
        self.send("QX-90")
        self.assertFalse(Window().check({"messages":[{"content":"57"}]},1)["blocked"])
    def test_plain(self):
        self.assertTrue(self.send("QX-9057")["blocked"])
        self.assertFalse(self.send("批号未提供")["blocked"])
