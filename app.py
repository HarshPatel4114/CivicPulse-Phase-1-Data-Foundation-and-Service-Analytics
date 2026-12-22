"""ASGI entry point for the CivicPulse Streamlit dashboard."""

from pathlib import Path

import streamlit as st

app = st.App(Path(__file__).resolve().with_name("dashboard.py"))
