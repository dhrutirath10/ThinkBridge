
import streamlit as st

from database import init_db
from coach import coach_dashboard
from learner import learner_dashboard
from auth import auth_page

st.set_page_config(
    page_title="ThinkBridge",
    page_icon="🧠",
    layout="wide"
)

init_db()

if "user" not in st.session_state:
    auth_page()
    st.stop()

user = st.session_state["user"]

st.sidebar.title("🧠 ThinkBridge")

st.sidebar.write(f"Welcome, {user['username']}")

st.sidebar.caption(f"{user['role']} Workspace")

st.sidebar.divider()

if st.sidebar.button("Sign Out"):
    st.session_state.clear()
    st.rerun()

st.title("ThinkBridge")

st.caption("An AI-mediated coaching platform")

if user["role"] == "Coach":
    coach_dashboard()

else:
    learner_dashboard()
