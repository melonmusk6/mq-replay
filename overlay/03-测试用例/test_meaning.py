import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rc1.web import answer
from rc1.meaning import embed

NA = "无法判定"
WET = "焊点润湿 合格（依据 N01、N02）"
CLEAN = "焊盘清洁度 不合格（依据 N03、N04）"
Q = "锡液铺开了吗？"
V = [[1,0],[1,0],[0,1]]


@patch.dict(os.environ, RC1_SEMANTIC="1")
class Routing(unittest.TestCase):
    def setUp(self):
        self.index = {"MQFIXTUREP03":"F04","MQFIXTUREP01":"F02"}

    def ask(self, *turns):
        return answer([dict(role="user",content=q) for q in turns],
                      ROOT / "04-测试数据/保密样例",self.index)

    @patch("rc1.meaning.embed")
    def test_dev_with_ideal_vectors(self, mock):
        cases = json.loads(Path(__file__).with_name("semantic_cases.json").read_text("utf-8-sig"))
        for case in cases:
            with self.subTest(q=case["q"]):
                mock.return_value = V if case["want"]=="焊点润湿" else [[0,1],*V[1:]]
                self.assertEqual(self.ask(case["q"]), {"焊点润湿":WET,"焊盘清洁度":CLEAN,None:NA}[case["want"]])
        self.assertEqual(mock.call_count,8)

    @patch("rc1.meaning.embed",return_value=V)
    def test_request_payload(self, mock):
        self.assertEqual(self.ask(Q),WET)
        rows = json.loads((ROOT / "rc1/topics.json").read_text("utf8"))
        mock.assert_called_once_with([Q,*(r["description"] for r in rows)])

    @patch("rc1.meaning.embed")
    def test_skip(self, mock):
        for q in ("焊盘残留和锡液铺展都合格吗？","焊锡铺展报告全文合格吗？","MQFIXTUREP01锡液铺开了吗？"):
            self.assertEqual(self.ask(q),NA)
        self.assertEqual(self.ask("润湿性"),WET)
        mock.assert_not_called()

    @patch("rc1.meaning.embed",side_effect=TimeoutError())
    def test_timeout(self, mock):
        self.assertEqual(self.ask(Q),NA)
        self.assertEqual(self.ask("润湿性"),WET)

    @patch("rc1.meaning.embed",return_value=V)
    def test_bad_index(self, mock):
        self.index.clear()
        self.assertEqual(self.ask(Q),NA)

    @patch("rc1.meaning.embed",return_value=V)
    def test_conflict(self, mock):
        self.assertEqual(self.ask("焊盘洗干净了吗？"),NA)

    @patch("rc1.meaning.embed")
    def test_boundary(self, mock):
        self.assertEqual(self.ask("MQFIXTUREP01",Q,"结果如何"),NA)
        mock.assert_not_called()

    @patch("rc1.meaning.HTTPConnection")
    def test_response_order(self, conn):
        res = conn.return_value.getresponse.return_value
        res.status = 200
        for indices, expected in [([2,0,1],V),([0,0,1],None),([-1,0,1],None)]:
            res.read.return_value = json.dumps(dict(data=[dict(index=i,embedding=V[i]) for i in indices]))
            self.assertEqual(embed(["a","b","c"]),expected)

    @patch("rc1.meaning.embed")
    def test_calibrated_margin(self, mock):
        mock.return_value = [[1,0],[1,0],[5,1]]
        self.assertEqual(self.ask(Q),NA)
        mock.return_value = [[1,0],[1,0],[4,1]]
        self.assertEqual(self.ask(Q),WET)