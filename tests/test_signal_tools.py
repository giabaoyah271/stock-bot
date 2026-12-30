import unittest
import numpy as np
import pandas as pd
from paper_trading_core import risk_preview
from signal_tools import plan_orders,buy_candidates,signal_history,scorecard,BUY,MATCH

def row(sector="Ngân hàng",close=20.,atr=.5,rs=1.,signal=BUY):
    return {"Ngành":sector,"Close (nghìn VND)":close,"ATR (nghìn VND)":atr,"RS60 (đpt)":rs,"Buy Score (%)":50.,"Tín hiệu":signal,"Kỹ thuật":MATCH}

class PlanTests(unittest.TestCase):
    def test_matches_paper_engine(self):
        plan,heat=plan_orders({"ACB":row()},["ACB"],1e8,1e8)
        ref=risk_preview(1e8,1e8,20000.,20000.,500.,0.,0.,0)
        self.assertEqual(plan[0]["Số CP nên mua"],ref["qty"])
        self.assertAlmostEqual(heat,ref["risk"]);self.assertAlmostEqual(plan[0]["Vốn cần (VND)"],ref["cost"])
        self.assertEqual(plan[0]["Cắt lỗ tham chiếu (nghìn)"],19.)
    def test_limits_accumulate(self):
        rows={s:row() for s in ("ACB","BID","CTG","MBB","STB")}
        plan,_=plan_orders(rows,list(rows),1e8,1e8)
        used=sum(p["Vốn cần (VND)"] for p in plan)
        self.assertLessEqual(used,1e8*.25*1.01)
        self.assertTrue(any("Tỷ trọng ngành" in p["Ghi chú"] or p["Số CP nên mua"]<plan[0]["Số CP nên mua"] for p in plan[1:]))
    def test_held_and_full(self):
        h=[{"Mã":"ACB","Ngành":"Ngân hàng","Giá trị Close":1e7,"Rủi ro ban đầu":4e5}]
        plan,heat=plan_orders({"ACB":row()},["ACB"],1e8,9e7,h)
        self.assertEqual(plan[0]["Số CP nên mua"],0);self.assertEqual(heat,4e5)
    def test_order_of_signals(self):
        rows={"AAA":row(rs=1),"BBB":row(rs=5),"CCC":row(signal="Đứng ngoài")}
        self.assertEqual(buy_candidates(rows),["BBB","AAA"])

class HistoryTests(unittest.TestCase):
    def test_entry_next_open_and_costs(self):
        ix=pd.date_range("2025-01-01",periods=8)
        d=pd.DataFrame({"Trend":[-1,-1,1,1,1,1,1,1],"open":[10.,10,10,11,12,13,14,15],"close":[10.,10,10,12,13,14,15,16]},index=ix)
        h=signal_history({"AAA":d},pd.Series(100.,index=ix),horizons=(2,),warmup=1)
        hit=h[h.signal]
        self.assertEqual(len(hit),1)
        self.assertAlmostEqual(hit.ret.iloc[0],13*(.999*.9975)/(11*1.001*1.0015)-1,places=9)
        self.assertEqual(hit.excess.iloc[0],hit.ret.iloc[0])
        self.assertEqual(set(scorecard(h)["Nhóm"]),{"Sau tín hiệu mua","Ngày không có tín hiệu"})
if __name__=="__main__": unittest.main()
