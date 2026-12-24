"""RC1-02A. Offline tests with a synthetic public index and disposable private pages."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rc1 import assess
from rc1.web import answer

SAMPLE = "MQFIXTUREP03"
OK = SAMPLE + " F04 外观合格"
FAIL = SAMPLE + " F04 外观不合格"
UNKNOWN = "无法判定"


class RegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.registry = folder / "registry.json"
        self.pages = folder / "pages"
        shutil.copytree(ROOT / "04-测试数据/保密样例", self.pages)
        self.rule = self.pages / "rules/F04.json"
        self.record = self.pages / "P03.md"
        self.index = {"MQFIXTUREP01": "F02", "MQFIXTUREP02": "F03", SAMPLE: "F04"}

    def ask(self, key=SAMPLE):
        return answer([{"role":"user", "content":f"查询 {key} 外观"}], self.pages, self.index)

    def test_01_registry(self):
        pages = assess.load_pages(ROOT / "rc1/registry.json")
        for key, process in self.index.items():
            self.assertEqual(pages[(key,process)], key[-3:] + ".md")

    def test_02_fresh_mapping(self):
        self.registry.write_text('{"MQFIXTUREP76":"F78"}', encoding="utf8")
        self.assertEqual(assess.load_pages(self.registry), {("MQFIXTUREP76","F78"):"P76.md"})

    def test_03_invalid_key(self):
        for key, value in [("../P03","F04"),(SAMPLE+"1","F04"),(SAMPLE,"../F04"),(SAMPLE,4)]:
            self.registry.write_text(json.dumps({key:value}), encoding="utf8")
            with self.assertRaises(ValueError):
                assess.load_pages(self.registry)

    def test_04_duplicate_key(self):
        self.registry.write_text('{"MQFIXTUREP03":"F04","MQFIXTUREP03":"F05"}', encoding="utf8")
        with self.assertRaises(ValueError):
            assess.load_pages(self.registry)

    def test_05_equal(self):
        self.assertEqual(self.ask(), OK)

    def test_06_update(self):
        heading,body = self.record.read_text(encoding="utf8").split("\n",1)
        data = json.loads(body)
        data["defects"] = 3
        self.record.write_text(heading+"\n"+json.dumps(data), encoding="utf8")
        self.assertEqual(self.ask(), FAIL)

    def test_07_missing_standard(self):
        self.rule.unlink()
        self.assertEqual(self.ask(), UNKNOWN)
        self.assertEqual(self.ask("MQFIXTUREP01"), "MQFIXTUREP01 F02 外观合格")

    def test_08_conflict(self):
        self.rule.write_text('{"process":"F04","limit":4}', encoding="utf8")
        self.assertEqual(self.ask(), UNKNOWN)

    def test_09_wrong_public_process(self):
        self.index[SAMPLE] = "F03"
        self.assertEqual(self.ask(), UNKNOWN)

    def test_10_recovery(self):
        data = self.rule.read_bytes()
        self.rule.unlink()
        self.assertEqual(self.ask(), UNKNOWN)
        self.rule.write_bytes(data)
        self.assertEqual(self.ask(), OK)


if __name__ == "__main__":
    unittest.main(verbosity=2)
