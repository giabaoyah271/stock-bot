import unittest
import numpy as np
import pandas as pd
from price_adjustment import find_adjustment,compare_signals
from paper_acceptance import event
from paper_trading_core import new_account,append_session,replay,digest

def frame():
    ix=pd.date_range("2026-01-05",periods=80,name="Ngày")
    p=np.round(np.linspace(20,30,80),2)
    return pd.DataFrame({"open":p,"high":p+.5,"low":p-.5,"close":p,"volume":1000.},index=ix)

def adjusted(k):
    d=frame();d.iloc[:,:4]=(d.iloc[:,:4]*k).round(2);return d

class AdjustmentTests(unittest.TestCase):
    def test_uniform_factor(self):
        self.assertAlmostEqual(find_adjustment(adjusted(.7993),frame()),.7993,places=3)
        d=adjusted(.5);d["volume"]=2000.
        self.assertAlmostEqual(find_adjustment(d,frame()),.5,places=3)
    def test_rejects_other_changes(self):
        self.assertIsNone(find_adjustment(frame(),frame()))
        d=adjusted(.8);d.iloc[10,3]+=.1
        self.assertIsNone(find_adjustment(d,frame()))
        d=adjusted(.8);d.iloc[:40,:4]=frame().iloc[:40,:4]
        self.assertIsNone(find_adjustment(d,frame()))
        d=adjusted(.8);d.iloc[3,4]=5000.
        self.assertIsNone(find_adjustment(d,frame()))
        self.assertIsNone(find_adjustment(adjusted(1.2),frame()))
    def test_recent_signals_must_match(self):
        old=pd.DataFrame({"Trend":1,"Reason":""},index=frame().index)
        new=old.copy();new.iloc[0,0]=-1
        self.assertEqual(compare_signals(new,old),1)
        new.iloc[-60,0]=-1
        with self.assertRaises(ValueError): compare_signals(new,old)

def without(e,*symbols):
    for s in symbols: e["rows"].pop(s);e["excluded"][s]="lệch"
    return e

class PaperExclusionTests(unittest.TestCase):
    def start(self):
        a=new_account("TEST","2026-11-23T16:00:00+07:00")
        e1=event("2026-11-24",changes={"HPG":{"trend":1,"rs":30.},"FPT":{"trend":1,"rs":20.}})
        return append_session(a,e1),e1
    def test_excluded_candidate_is_skipped(self):
        a,e1=self.start()
        r=replay(append_session(a,without(event("2026-11-25",e1),"HPG","ABB")))
        self.assertEqual({o["Mã"]:o["Lệnh"] for o in r["orders"]},{"HPG":"Bỏ mua","FPT":"Mua mô phỏng"})
    def test_adjusted_candidate_is_skipped_others_continue(self):
        a,e1=self.start();e2=event("2026-11-25",e1)
        e2["rows"]["HPG"]["previous_sha"]=digest("adjusted");e2["rows"]["ACB"]["previous_sha"]=digest("adjusted")
        r=replay(append_session(a,e2))
        self.assertEqual({o["Mã"]:o["Lệnh"] for o in r["orders"]},{"HPG":"Bỏ mua","FPT":"Mua mô phỏng"})
    def test_held_symbol_stops_session(self):
        a,e1=self.start();e2=event("2026-11-25",e1);a=append_session(a,e2)
        with self.assertRaises(ValueError): append_session(a,without(event("2026-11-26",e2),"HPG"))
        e3=event("2026-11-26",e2);e3["rows"]["HPG"]["previous_sha"]=digest("adjusted")
        with self.assertRaises(ValueError): append_session(a,e3)
    def test_too_many_excluded(self):
        a,e1=self.start()
        with self.assertRaises(ValueError): append_session(a,without(event("2026-11-25",e1),*list(e1["rows"])[:16]))
if __name__=="__main__": unittest.main()
