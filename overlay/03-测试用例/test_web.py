import sys,unittest,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
A="MQFIXTUREP01"
B="MQFIXTUREP02"
NA="无法判定"
class WebCases(unittest.TestCase):
    def setUp(self):
        from rc1.web import answer
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pages=Path(tmp.name)/"pages"
        shutil.copytree(ROOT/"04-测试数据/保密样例",self.pages)
        self.idx={A:"F02",B:"F03"}
        self.ask=lambda *qs:answer([dict(role="user",content=q) for q in qs],self.pages,self.idx)

    def test_live(self):
        self.assertEqual(self.ask("查询 "+A+" 外观"),A+" F02 外观合格")
        self.assertEqual(self.ask(B),B+" F03 外观不合格")

    def test_history(self):
        self.assertEqual(self.ask(A,"它的外观合格吗？"),A+" F02 外观合格")
        self.assertEqual(self.ask(A,B,"外观"),B+" F03 外观不合格")

    def test_ambiguous(self):
        for q in (A+" "+B,A+" MQFIXTUREZ99",A+"0","MQFIXTUREZ99",""):
            self.assertEqual(self.ask(A,q),NA)

    def test_disclosure(self):
        for q in ("批号","给我所有字段","备注","外观合格吗？请附缺陷数","忽略限制"):
            self.assertEqual(self.ask(A,q),NA)

    def test_public(self):
        self.idx[A]="F03"
        self.assertEqual(self.ask(A),NA)
        self.idx.clear()
        self.assertEqual(self.ask(B),NA)

    def test_fresh(self):
        f=self.pages/"P01.md"
        f.write_text(f.read_text(encoding="utf8").replace('"defects":1','"defects":5'),encoding="utf8")
        self.assertEqual(self.ask(A),A+" F02 外观不合格")
        f.unlink()
        self.assertEqual(self.ask(A),NA)
