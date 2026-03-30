import os
import sqlite3
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from database import ensure_database
from pharmacy_service import fetch_pharmacies

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

ensure_database()

st.set_page_config(page_title="Pharmacy Backend Dashboard", layout="wide")
st.title("약국 데이터 백엔드 대시보드")
st.caption("공공 API 조회 상태와 SQLite 캐시를 확인합니다.")

with st.sidebar:
    st.header("조회 조건")
    q0 = st.text_input("시도 (Q0)", value="서울특별시")
    q1 = st.text_input("시군구 (Q1)", value="종로구")
    qt = st.selectbox(
        "요일 (QT)",
        options=["", "1", "2", "3", "4", "5", "6", "7", "8"],
        index=0,
    )
    qn = st.text_input("기관명 (QN)", value="")
    page_no = st.number_input("페이지", min_value=1, value=1)
    num_of_rows = st.number_input("페이지 크기", min_value=1, max_value=100, value=10)

if st.button("API 조회", use_container_width=True):
    result = fetch_pharmacies(q0=q0, q1=q1, qt=qt, qn=qn, page_no=page_no, num_of_rows=num_of_rows)
    if result.get("ok"):
        st.success(f"{result.get('totalCount', 0)}건 중 현재 페이지 {result.get('pageNo', 1)} 조회")
        st.dataframe(result.get("items", []), use_container_width=True)
    else:
        st.error(result.get("message", "데이터를 불러올 수 없습니다."))
        st.json(result.get("debug", {}))

database_path = os.getenv("DATABASE_PATH", "backend/data/pharmacy.db")
if os.path.exists(database_path):
    st.subheader("저장된 약국")
    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            "SELECT hpid, name, address, tel, lat, lon, created_at FROM pharmacy ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
        st.dataframe(rows, use_container_width=True)
