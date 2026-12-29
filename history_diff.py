"""Explain why new TCBS history differs from the frozen U5-B sample. Display only."""
import numpy as np
import pandas as pd
from signal_engine_core import local_days,END
from daily_data_quality import OHLCV

def describe(new,old):
    """Compare frames on shared dates, with the scanner's tolerance. Empty string: no change."""
    days=old.index.intersection(new.index)
    if not len(days): return ""
    cols=list(new.columns)
    a=new.loc[days,cols].to_numpy(dtype=float);b=old.loc[days,cols].to_numpy(dtype=float)
    diff=~np.isclose(a,b,rtol=1e-9,atol=1e-8,equal_nan=True)
    if not diff.any(): return ""
    rows=np.flatnonzero(diff.any(axis=1));day=lambda i:days[i].date().isoformat()
    msg=f"{len(rows)}/{len(days)} phiên khác mẫu, {day(rows[0])} → {day(rows[-1])}"
    price=np.array([c!="volume" for c in cols])
    cells=diff&price&(b!=0)&np.isfinite(a)
    if cells.any():
        r=a[cells]/b[cells];lo,mid,hi=r.min(),np.median(r),r.max()
        msg+=f"; giá mới/mẫu {mid:.4f} (từ {lo:.4f} đến {hi:.4f})"
        msg+="; tỷ lệ gần đều, có thể do điều chỉnh giá" if hi-lo<=0.005 and np.array_equal(rows,np.arange(len(rows))) else "; không giống điều chỉnh giá, cần kiểm tra dữ liệu"
    if (diff&~price).any(): msg+=f"; khối lượng khác {int((diff&~price).sum())} phiên"
    i=rows[0];j=np.flatnonzero(diff[i])[0]
    return msg+f". Ví dụ {day(i)} {cols[j]}: mẫu {b[i,j]:g}, mới {a[i,j]:g}"

def explain_symbol(raw,frozen):
    """Diagnosis for one raw provider frame; never raises, so a scan is not affected."""
    try:
        x=raw[list(OHLCV)].copy()
        x.index=local_days(pd.DatetimeIndex(pd.to_datetime(raw["time"])))
        missing=frozen.index[frozen.index<=END].difference(x.index)
        parts=[f"Thiếu {len(missing)} phiên (đầu tiên {missing[0].date()})"] if len(missing) else []
        parts.append(describe(x,frozen))
        return ". ".join(p for p in parts if p)
    except Exception as exc:
        return f"Không phân tích được ({type(exc).__name__})"

def explain_index(ix,reference):
    try:
        x=ix[["close"]].copy();x.index=local_days(x.index)
        return describe(x,reference.to_frame("close"))
    except Exception as exc:
        return f"Không phân tích được ({type(exc).__name__})"
