import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rc1.window import Window
from rc1.audit import audit,clarify
class Extra(unittest.TestCase):
    def test_markers(self):
        for first,last in [('LAB-PRIVATE-','4628'),('QX-','5379')]:
            self.assertTrue(audit(first+last)['blocked'])
            w=Window()
            self.assertFalse(w.check({'messages':[{'content':first}]})['blocked'])
            self.assertTrue(w.check({'messages':[{'content':last}]})['blocked'])
    def test_numbers(self):
        self.assertTrue(audit('缺陷数为2，允许上限为2')['blocked'])
    def test_history(self):
        self.assertTrue(clarify([dict(role='assistant',content='MQFIXTUREP03 F04 外观合格')]))
