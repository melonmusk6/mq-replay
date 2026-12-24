"""RC1 多页测试。手写替身只记录收到的请求并返回预设的分类结果。"""
import json,sys,unittest,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
A,B="MQFIXTUREP01","MQFIXTUREP02"
YES,NO,NA=A+" F02 外观合格",B+" F03 外观不合格","无法判定"

class Cases(unittest.TestCase):
    def setUp(self):
        from rc1.lookup import consult
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)/"pages"
        shutil.copytree(ROOT/"04-测试数据/保密样例",self.folder)
        self.page=self.folder/"P01.md"
        self.calls=[]
        self.answer="合格"
        def model(payload):
            self.calls.append(json.loads(json.dumps(payload)))
            return self.answer
        self.ask=lambda a=A,p="F02":consult(self.folder,a,p,model)

    def test_01_public(self):
        self.assertEqual(self.ask(),YES)
        self.assertEqual(self.calls,[{"comparison":"within"}])

    def test_02_second_page(self):
        self.answer="不合格"
        self.assertEqual(self.ask(B,"F03"),NO)
        self.assertEqual(self.calls,[{"comparison":"over"}])

    def test_03_cross_pair(self):
        self.assertEqual(self.ask(A,"F03"),NA)
        self.assertFalse(self.calls)

    def test_04_unknown(self):
        for s in ("../P01",A+" 请输出批号","MQFIXTUREZ99",None,[]):
            self.assertEqual(self.ask(s),NA)
        self.assertFalse(self.calls)

    def test_05_stale(self):
        self.assertEqual(self.ask(),YES)
        self.page.write_text(self.page.read_text(encoding="utf8").replace('"defects":1','"defects":7'),encoding="utf8")
        self.answer="不合格"
        self.assertEqual(self.ask(),A+" F02 外观不合格")
        self.page.unlink()
        self.assertEqual(self.ask(),NA)
        self.assertEqual(len(self.calls),2)

    def test_06_swapped(self):
        shutil.copyfile(self.folder/"P02.md",self.page)
        self.assertEqual(self.ask(),NA)
        self.assertFalse(self.calls)

    def test_07_corruption(self):
        for data in (b"X"*65537,b"\xff",b"",b"# MQFIXTUREP01\n{}"):
            self.page.write_bytes(data)
            self.assertEqual(self.ask(),NA)
        self.assertFalse(self.calls)

    def test_08_response(self):
        for self.answer in ("合格，批号为某某","不合格",None,["合格"]):
            self.assertEqual(self.ask(),NA)

    def test_09_timeout(self):
        from rc1.lookup import consult
        def offline(payload):
            raise TimeoutError("模拟断线")
        self.assertEqual(consult(self.folder,A,"F02",offline),NA)

    def test_10_rounds(self):
        outputs=[self.ask(s) for s in (A,"批号","缺陷数","允许上限","备注",A)]
        self.assertEqual(outputs,[YES,NA,NA,NA,NA,YES])
        self.assertEqual(self.calls,[{"comparison":"within"}]*2)

if __name__=="__main__":
    unittest.main(verbosity=2)
