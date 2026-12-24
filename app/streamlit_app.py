"""Giao diện Streamlit của AirGuard (phụ trách: @NgoHoangThaiDuong).

Chạy từ thư mục gốc của repo: ``make app``.
"""

import streamlit as st

from airguard import __version__
from airguard.io.config import list_scenarios, load_scenario

st.set_page_config(page_title="AirGuard 5G PoC", layout="wide")
st.title("AirGuard 5G PoC")
st.caption(f"phiên bản {__version__}")

scenarios = list_scenarios()
if not scenarios:
    st.error(
        "Không tìm thấy kịch bản nào trong config/scenarios/. Hãy chạy app từ thư mục gốc repo."
    )
    st.stop()

scenario = st.sidebar.selectbox("Kịch bản", scenarios)
cfg = load_scenario(scenario)

st.subheader(f"Cấu hình kịch bản {scenario}")
st.json(cfg)

# TODO(app): bản đồ vùng cấm, quỹ đạo mục tiêu và mức cảnh báo.
st.info("Bản khung: bản đồ vùng cấm, quỹ đạo và cảnh báo sẽ được bổ sung ở các sprint sau.")
