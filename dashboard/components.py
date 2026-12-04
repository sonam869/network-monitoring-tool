"""Reusable Streamlit dashboard components."""

from __future__ import annotations

import streamlit as st


def metric_card(title: str, value: str | int | float, help_text: str | None = None):
    """Display a small metric card."""
    st.metric(title, value, help=help_text)


def status_badge(status: str) -> str:
    """Return a HTML status badge."""
    normalized = status.lower()

    if "online" in normalized or "open" in normalized or "success" in normalized:
        color = "#20c997"
    elif "offline" in normalized or "closed" in normalized:
        color = "#ff6b6b"
    else:
        color = "#ffc107"

    return (
        f'<span style="background:{color};color:#fff;padding:4px 10px;'
        f'border-radius:999px;font-size:0.85rem;font-weight:700">'
        f"{status}</span>"
    )


def render_status_badge(status: str) -> None:
    """Render a status badge using Streamlit HTML."""
    st.markdown(status_badge(status), unsafe_allow_html=True)