"""Order calculator and buy-signal track record. Display only: strategy and paper account unchanged."""
import numpy as np
import pandas as pd
from dataclasses import replace
from paper_trading_core import POLICY
from portfolio_core import size_order,_reference

BUY="Mua mới (tín hiệu)"
MATCH="Khớp mẫu KT18"

def plan_orders(rows,symbols,equity,cash,holdings=(),risk=POLICY.risk,heat_cap=POLICY.heat_cap):
    """Size orders one after another with the paper engine's R1 limits.
    rows: scan rows by symbol (prices in thousand VND). holdings: replayed paper holdings."""
    policy=replace(POLICY,risk=risk,heat_cap=max(heat_cap,risk*POLICY.max_positions))
    held={h["Mã"] for h in holdings};count=len(held)
    heat=float(sum(h["Rủi ro ban đầu"] for h in holdings));sector={}
    for h in holdings: sector[h["Ngành"]]=sector.get(h["Ngành"],0.)+h["Giá trị Close"]
    out=[]
    for s in symbols:
        r=rows[s];price=r["Close (nghìn VND)"]*policy.price_scale;atr=r["ATR (nghìn VND)"]*policy.price_scale
        stop=_reference("S0P0",price,{"close":price,"ATR":atr})
        if s in held: qty,unit,why=0,0.,"Đang nắm giữ"
        elif count>=policy.max_positions: qty,unit,why=0,0.,"Đã đủ số vị thế"
        else: qty,unit,why=size_order(equity,cash,price,stop,sector.get(r["Ngành"],0.),heat,policy,"R1")
        cost=qty*price*policy.costs.buy_mult
        if qty:
            cash-=cost;heat+=qty*unit;count+=1;sector[r["Ngành"]]=sector.get(r["Ngành"],0.)+qty*price
        out.append({"Mã":s,"Số CP nên mua":qty,"Giá tham chiếu (nghìn)":price/1000,"Cắt lỗ tham chiếu (nghìn)":stop/1000,
            "Vốn cần (VND)":cost,"Lỗ dự kiến nếu cắt (VND)":qty*unit,"Ghi chú":f"Không mua: {why}" if why else ""})
    return out,heat

def buy_candidates(rows):
    pick=[(s,r) for s,r in rows.items() if r.get("Kỹ thuật")==MATCH and r.get("Tín hiệu")==BUY]
    return [s for s,r in sorted(pick,key=lambda x:(-x[1]["RS60 (đpt)"],-x[1]["Buy Score (%)"],x[0]))]

def signal_history(data,index,horizons=(5,20,60),warmup=200):
    """One row per stock, session and horizon: buy next open, value at the close h sessions after the signal.
    Return is net of the paper fees and slippage; excess subtracts VN-Index close to close."""
    parts=[]
    for s,d in data.items():
        m=index.reindex(d.index).to_numpy(dtype=float);t=d["Trend"].to_numpy();o=d["open"].to_numpy(dtype=float);c=d["close"].to_numpy(dtype=float)
        new=np.r_[False,(t[1:]==1)&(t[:-1]==-1)]
        for h in horizons:
            i=np.arange(warmup,len(d)-h)
            if not len(i): continue
            net=c[i+h]*POLICY.costs.sell_mult/(o[i+1]*POLICY.costs.buy_mult)-1
            parts.append(pd.DataFrame({"Mã":s,"Năm":d.index.year[i],"h":h,"signal":new[i],"ret":net,"excess":net-(m[i+h]/m[i]-1)}))
    return pd.concat(parts,ignore_index=True)

def scorecard(history):
    out=[]
    for (h,signal),g in history.groupby(["h","signal"]):
        out.append({"Sau (phiên)":h,"Nhóm":"Sau tín hiệu mua" if signal else "Ngày không có tín hiệu","Số mẫu":len(g),
            "Tỷ lệ có lãi (%)":100*(g.ret>0).mean(),"Lãi trung bình (%)":100*g.ret.mean(),"Lãi trung vị (%)":100*g.ret.median(),
            "Hơn/kém VN-Index (đpt)":100*g.excess.mean()})
    return pd.DataFrame(out).sort_values(["Sau (phiên)","Nhóm"],ascending=[True,False]).reset_index(drop=True)
