import streamlit as st

from utils.common import init_store
from utils.theme import apply_theme

st.set_page_config(
    page_title="NovaMail",
    layout="wide",
    initial_sidebar_state="collapsed"
)

init_store()
apply_theme("app")

st.title("NovaMail")

st.subheader("Welcome")

st.write(
    "Manage your AI-powered email campaigns from one place."
)

st.info(
    """
### AI Powered Email Automation Platform

Create AI-generated campaigns

Manage contacts

Track analytics

Send bulk emails

All from one dashboard.
"""
)

st.divider()

col1, col2 = st.columns(2)

with col1:
    if st.button("Create Campaign", use_container_width=True):
        st.switch_page("pages/Create_campaign.py")

with col2:
    if st.button("Open Dashboard", use_container_width=True):
        st.switch_page("pages/Dashboard.py")