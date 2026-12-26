"""Skip frames too short for V1 indicators (no Trend column) instead of crashing."""
import pandas as pd
import streamlit as st

def skip_short(get_data):
    def wrapped(symbol,tf,*args,**kwargs):
        d=get_data(symbol,tf,*args,**kwargs)
        if not d.empty and "Trend" not in d.columns:
            st.warning(f"Bỏ qua {symbol}: chỉ có {len(d)} nến ở khung {tf}; cần ít nhất 200 nến để tính tín hiệu.")
            return pd.DataFrame()
        return d
    return wrapped
