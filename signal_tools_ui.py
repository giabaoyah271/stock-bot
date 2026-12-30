"""Streamlit sections for the order calculator and signal track record."""
import pandas as pd
import streamlit as st
from paper_trading_core import POLICY,replay
from signal_engine_core import read_reference
from signal_tools import MATCH,plan_orders,buy_candidates,signal_history,scorecard

def money(x): return f"{x:,.0f}".replace(",",".")

@st.cache_data(show_spinner="Đang tính lịch sử tín hiệu...",max_entries=2)
def _history(data):
    old,_,index=read_reference(data)
    return signal_history(old,index)

def render_calculator(saved,account):
    st.subheader("Máy tính lệnh")
    if not saved: st.info("Quét phiên mới để tính khối lượng cho các tín hiệu mua.");return
    state=replay(account) if account else None
    use=bool(state) and st.checkbox("Tính theo tài khoản Paper đang nạp",value=True,key="calc_paper")
    a,b=st.columns(2)
    if use:
        equity,cash,holdings=state["equity"],state["cash"],state["holdings"]
        a.metric("Vốn Paper (VND)",money(equity))
    else:
        equity=cash=float(a.number_input("Vốn (VND)",min_value=1_000_000,value=int(POLICY.capital),step=10_000_000,key="calc_capital"));holdings=[]
    risk=b.selectbox("Rủi ro mỗi lệnh (% vốn)",[0.25,0.5,1.0],index=1,key="calc_risk",help="Paper dùng 0,5%. Hồi cứu: tăng lên 1% làm mức sụt giảm sâu nhất từ khoảng 7% lên 13%.")/100
    rows=saved["rows"];signals=buy_candidates(rows)
    others=sorted(s for s,r in rows.items() if r.get("Kỹ thuật")==MATCH and s not in signals)
    extra=st.selectbox("Tính thử cho một mã không có tín hiệu",["(không)",*others],key="calc_extra")
    symbols=signals+([] if extra=="(không)" else [extra])
    if not symbols: st.info("Phiên này không có tín hiệu mua mới.");return
    plan,heat=plan_orders(rows,symbols,equity,cash,holdings,risk)
    table=pd.DataFrame(plan);table.insert(1,"Loại",["Tín hiệu mua" if s in signals else "Tính thử" for s in table["Mã"]])
    st.dataframe(table,hide_index=True,use_container_width=True,column_config={
        "Giá tham chiếu (nghìn)":st.column_config.NumberColumn(format="%.2f"),"Cắt lỗ tham chiếu (nghìn)":st.column_config.NumberColumn(format="%.2f"),
        "Vốn cần (VND)":st.column_config.NumberColumn(format="%.0f"),"Lỗ dự kiến nếu cắt (VND)":st.column_config.NumberColumn(format="%.0f")})
    st.metric("Tổng rủi ro đang mở nếu mua theo bảng",f"{money(heat)} VND ({100*heat/equity:.2f}% vốn)")
    st.caption("Giá tham chiếu là giá đóng cửa phiên tín hiệu, giá khớp phiên sau có thể khác. Mức cắt lỗ là Close − 2 ATR, dùng để tính khối lượng; "
        "không phải lệnh dừng tự động. Lỗ thực tế có thể lớn hơn do giá nhảy, giá sàn hoặc cổ phiếu chưa về (T+2.5). Không phải khuyến nghị mua.")

def render_reliability(data,saved):
    st.subheader("Độ tin cậy của tín hiệu mua")
    if not data: st.info("Nạp ZIP U5-B để xem lịch sử tín hiệu.");return
    if not st.toggle("Hiện thống kê lịch sử",key="rel_show"): return
    try: h=_history(data)
    except Exception as exc: st.error(f"Không tính được thống kê ({type(exc).__name__})");return
    fmt={k:st.column_config.NumberColumn(format="%.2f") for k in ("Tỷ lệ có lãi (%)","Lãi trung bình (%)","Lãi trung vị (%)","Hơn/kém VN-Index (đpt)")}
    st.dataframe(scorecard(h),hide_index=True,use_container_width=True,column_config=fmt)
    st.caption("115 mã, 2022 đến 23/11/2026. Mua giá mở cửa phiên sau tín hiệu, định giá ở Close sau số phiên đã ghi, đã trừ phí và trượt giá. "
        "Chưa tính trần/sàn, T+2.5. Danh sách mã được chọn sau khi đã biết lịch sử và các mẫu chồng lấn nhau, nên đây không phải xác suất thắng của lệnh kế tiếp.")
    with st.expander("Theo năm (20 phiên)"):
        st.dataframe(scorecard(h[h.h==20].assign(h=h["Năm"])).rename(columns={"Sau (phiên)":"Năm"}),hide_index=True,use_container_width=True,column_config=fmt)
    signals=buy_candidates(saved["rows"]) if saved else []
    if signals:
        s=st.selectbox("Lịch sử riêng của mã có tín hiệu",signals,key="rel_symbol")
        own=h[(h["Mã"]==s)&h.signal]
        if len(own):
            st.dataframe(scorecard(own).drop(columns="Nhóm"),hide_index=True,use_container_width=True,column_config=fmt)
            n=int(own[own.h==own.h.min()].shape[0])
            if n<20: st.warning(f"{s} chỉ có {n} tín hiệu trong lịch sử, quá ít để kết luận.")
        else: st.info(f"{s} chưa có tín hiệu đủ lịch sử để đánh giá.")
