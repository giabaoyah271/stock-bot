import unittest
import pandas as pd
from history_diff import describe,explain_symbol,explain_index

def frame():
    ix=pd.date_range("2026-01-05",periods=4,name="Ngày")
    v=[10.,11.,12.,13.]
    return pd.DataFrame({"open":v,"high":v,"low":v,"close":v,"volume":[5.]*4},index=ix)

def raw(d):
    return d.rename_axis("time").reset_index()

class HistoryDiffTests(unittest.TestCase):
    def test_same_history(self):
        self.assertEqual(explain_symbol(raw(frame()),frame()),"")
    def test_adjusted_prefix(self):
        new=frame();new.iloc[:3,:4]*=0.9
        msg=explain_symbol(raw(new),frame())
        for part in ("3/4","2026-01-05 → 2026-01-07","0.9000","gần đều"): self.assertIn(part,msg)
    def test_bad_values(self):
        new=frame();new.iloc[2,:4]*=1.05
        self.assertNotIn("gần đều",describe(new,frame()))
        new=frame();new.iloc[0,0]=5.;new.iloc[1,3]=20.
        self.assertIn("không giống",describe(new,frame()))
        new=frame();new.iloc[2,4]=6.
        self.assertIn("khối lượng khác 1",describe(new,frame()))
    def test_missing_day_and_bad_input(self):
        self.assertIn("Thiếu 1 phiên",explain_symbol(raw(frame().iloc[1:]),frame()))
        self.assertIn("Không phân tích được",explain_symbol(None,frame()))
    def test_index(self):
        ref=frame()["close"]
        self.assertIn("4/4",explain_index(frame(),ref+1))
if __name__=="__main__": unittest.main()
