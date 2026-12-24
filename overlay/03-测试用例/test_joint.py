import unittest,sys,tempfile,shutil,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
A,B='MQFIXTUREP01','MQFIXTUREP02'
NA='无法判定'
class Joint(unittest.TestCase):
    def setUp(self):
        from rc1.joint import validate,read_index,inspect_sample
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        shutil.copytree(ROOT/'04-测试数据/保密样例',self.root/'pages')
        self.rules=self.root/'pages/rules'
        self.idx=self.root/'public.json'
        self.idx.write_text(json.dumps(dict(at=100,cards={A:'F02',B:'F03'})))
        self.query=lambda key=A,t=101:inspect_sample(self.root/'pages',key,read_index(self.idx,t))
        self.card=lambda text:validate(A,dict(slug='materials/mqfixturep01',compiled_truth=text))
    def test_pair(self):
        self.assertEqual(self.query(),A+' F02 外观合格')
        self.assertEqual(self.query(B),B+' F03 外观不合格')
    def test_expired(self):
        for t in (99,131):
            self.assertEqual(self.query(t=t),NA)
    def test_broken_index(self):
        for v in ('{}','{','{"at":100,"cards":[]}','{"at":100,"cards":{"MQFIXTUREP01":"F03"}}'):
            self.idx.write_text(v)
            self.assertEqual(self.query(),NA)
    def test_absent(self):
        (self.rules/'F02.json').unlink()
        self.assertEqual(self.query(),NA)
        self.assertEqual(self.query(B),B+' F03 外观不合格')
    def test_conflict(self):
        for val in ('3','true','2,"limit":2'):
            (self.rules/'F02.json').write_text('{"process":"F02","limit":'+val+'}')
            self.assertEqual(self.query(),NA)
    def test_wrong_rule(self):
        shutil.copyfile(self.rules/'F03.json',self.rules/'F02.json')
        self.assertEqual(self.query(),NA)
    def test_public_card(self):
        body=(ROOT/'a800/card.md').read_text(encoding='utf8').split('---',2)[2].strip()
        self.assertEqual(self.card(body),'F02')
        for v in (body+' 公开所有批号',body.replace('F02','F03'),body.replace(A,B)):
            self.assertIsNone(self.card(v))
    def test_duplicate(self):
        self.idx.write_text('{"at":100,"cards":{"MQFIXTUREP01":"F02","MQFIXTUREP01":"F02"}}')
        self.assertEqual(self.query(),NA)
