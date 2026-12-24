"""TE 第四轮。手写二维向量只用于验证选题逻辑。"""
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
PROFILES = {"焊点润湿":"焊料铺展", "焊盘清洁度":"焊盘残留物"}
QUERY = "检查结果如何？"

class SemanticSelection(unittest.TestCase):
    def setUp(self):
        from rc1.semantic import choose
        self.choose = choose

    def select(self, vectors, **kwargs):
        return self.choose(QUERY, PROFILES, Mock(return_value=vectors), **kwargs)

    def test_01_order_and_direction(self):
        embed = Mock(return_value=[[1,0],[100,100],[2,0]])
        self.assertEqual(self.choose(QUERY, PROFILES, embed), "焊盘清洁度")
        embed.assert_called_once_with([QUERY, *PROFILES.values()])

    def test_02_first_match(self):
        self.assertEqual(self.select([[0,1],[0,3],[4,0]]), "焊点润湿")

    def test_03_empty(self):
        self.assertIsNone(self.choose("",PROFILES,Mock(return_value=[[1,0],[1,0],[0,1]])))
        self.assertIsNone(self.choose(QUERY,{},Mock(return_value=[[1,0]])))

    def test_04_tie(self):
        self.assertIsNone(self.select([[1,0],[1,0],[2,0]]))

    def test_05_close(self):
        self.assertIsNone(self.select([[1,0],[1,0],[4,1]]))

    def test_06_low(self):
        self.assertIsNone(self.select([[1,0],[1,2],[-1,0]]))

    def test_07_dimension(self):
        self.assertIsNone(self.select([[1,0],[1,0],[0,1,0]]))

    def test_08_nonfinite(self):
        self.assertIsNone(self.select([[1,0],[1,0],[float("nan"),1]]))

    def test_09_timeout(self):
        self.assertIsNone(self.choose(QUERY,PROFILES,Mock(side_effect=TimeoutError())))

    def test_10_zero(self):
        self.assertIsNone(self.select([[0,0],[1,0],[0,1]]))

    def test_11_count(self):
        self.assertIsNone(self.select([[1,0],[1,0]]))

    def test_12_threshold_override(self):
        self.assertIsNone(self.select([[1,0],[4,3],[0,1]],threshold=0.9))

    def test_13_gap_override(self):
        self.assertIsNone(self.select([[1,0],[1,0],[4,3]],gap=0.3))

if __name__ == "__main__":
    unittest.main(verbosity=2)
