"""Accept frozen history that differs only by a uniform price adjustment (PT02 v2)."""
import numpy as np

PRICES=["open","high","low","close"]
RECENT=60  # sessions up to the frozen end whose Trend and Reason must be identical

def find_adjustment(new,old):
    """Price factor if new prices equal factor*old up to provider rounding, else None.
    new/old: aligned frames, prices in thousand VND."""
    a=new[PRICES].to_numpy(dtype=float);b=old[PRICES].to_numpy(dtype=float)
    if a.shape!=b.shape or not np.isfinite(a).all() or not (b>0).all(): return None
    k=float(np.median(a/b))
    if not 0.05<k<0.9999 or not (np.abs(a-k*b)<=0.011+0.0005*a).all(): return None
    # Volume: unchanged, or uniformly scaled up (share issues).
    v=new["volume"].to_numpy(dtype=float);w=old["volume"].to_numpy(dtype=float)
    if not np.allclose(v,w,rtol=1e-9,atol=1e-8):
        m=float(np.median(v[w>0]/w[w>0]))
        if not m>=1 or not (np.abs(v-m*w)<=1+0.001*v).all(): return None
    return k

def compare_signals(out,old):
    """Raise if recent signals differ; return number of older sessions whose Trend differs."""
    new=out.loc[old.index]
    for k in ("Trend","Reason"):
        x=new[k].fillna("").astype(str);y=old[k].fillna("").astype(str)
        if not x.iloc[-RECENT:].equals(y.iloc[-RECENT:]):
            raise ValueError(f"Giá đã điều chỉnh nhưng {k} trong {RECENT} phiên cuối của mẫu bị khác")
    return int((new["Trend"].to_numpy()!=old["Trend"].to_numpy()).sum())
