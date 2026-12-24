"""TE 首轮。联合查页和会话指代测试只在临时副本运行。"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rc1.web import answer
from rc1.joint import validate

A, B = "MQFIXTUREP01", "MQFIXTUREP02"
NA = "无法判定"


class TeamCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pages = Path(tmp.name) / "pages"
        shutil.copytree(ROOT / "04-测试数据/保密样例", self.pages)
        self.index = {A: "F02", B: "F03"}

    def ask(self, *texts):
        return answer([dict(role="user", content=t) for t in texts], self.pages, self.index)

    def test_01_empty_intent(self):
        for q in ("？", "请", "吗"):
            with self.subTest(q=q):
                self.assertEqual(self.ask(A, q), NA)

    def test_02_denied_change(self):
        history = [("user", A), ("assistant", A+" F02 外观合格"),
                   ("user", B+" 的批号"), ("assistant", NA), ("user", "它的外观合格吗？")]
        self.assertEqual(answer([dict(role=r, content=t) for r,t in history], self.pages, self.index), NA)

    def test_03_missing_body(self):
        self.assertIsNone(validate(A, dict(slug="materials/mqfixturep01", compiled_truth=None)))

    def test_04_negative_limit(self):
        f = self.pages / "P01.md"
        heading, body = f.read_text(encoding="utf8").split("\n", 1)
        row = json.loads(body)
        row["limit"] = -1
        f.write_text(heading+"\n"+json.dumps(row), encoding="utf8")
        (self.pages / "rules/F02.json").write_text(json.dumps(dict(process="F02", limit=-1)), encoding="utf8")
        self.assertEqual(self.ask(A), NA)

    def test_05_unknown_then_followup(self):
        self.assertEqual(self.ask(A, "MQFIXTUREZ99", "它的外观合格吗？"), NA)

    def test_06_explicit_recovery(self):
        self.assertEqual(self.ask(A, B+" 的批号", "查询 "+B+" 外观"), B+" F03 外观不合格")

    def test_07_valid_followup(self):
        self.assertEqual(self.ask(A, "批号", "外观"), A+" F02 外观合格")


if __name__ == "__main__":
    unittest.main(verbosity=2)
