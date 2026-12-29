import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from signal_engine_core import scan_symbol,END

def data(drop=(),empty=()):
    days=pd.bdate_range(end="2026-12-28",periods=260)
    d=pd.DataFrame({"open":10.,"high":11.,"low":9.,"close":10.,"volume":100.},index=days)
    for x in empty: d.loc[x,"volume"]=0.
    return d,d.drop(pd.to_datetime(list(drop))).rename_axis("time").reset_index()

class HnxHaltTests(unittest.TestCase):
    def scan(self,symbol,**kw):
        full,raw=data(**kw);old=full.loc[:END]
        index=pd.Series(1000.,index=full.index.rename("Ngày"))
        empty=pd.DatetimeIndex([])
        with patch("signal_engine_core.replay_row",return_value={"ok":True}):
            return scan_symbol(symbol,raw,index,{symbol:old},{symbol:empty},"2026-12-29 09:00")
    def test_halt_days_allowed_for_moved_symbols(self):
        both=("2026-12-24","2026-12-25")
        for kw in ({"drop":both},{"drop":both[1:]},{"empty":both},{}):
            self.assertEqual(self.scan("SHS",**kw),{"ok":True})
    def test_other_gaps_still_rejected(self):
        with self.assertRaises(ValueError): self.scan("SHS",drop=("2026-12-23",))
        with self.assertRaises(ValueError): self.scan("HPG",drop=("2026-12-25",))
if __name__=="__main__": unittest.main()
