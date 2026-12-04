"""Plotly chart helpers for the network dashboard."""

from __future__ import annotations

from typing import Iterable

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def latency_chart(records: Iterable[dict]):
    """Create an interactive latency line chart."""
    frame = pd.DataFrame(records)

    if frame.empty or "latency_ms" not in frame:
        return go.Figure()

    frame = frame.dropna(subset=["latency_ms"])

    if frame.empty:
        return go.Figure()

    figure = px.line(
        frame,
        x="timestamp",
        y="latency_ms",
        color="host",
        markers=True,
        title="Network Latency",
    )
    figure.update_layout(
        template="plotly_dark",
        xaxis_title="Time",
        yaxis_title="Latency (ms)",
        hovermode="x unified",
    )
    return figure


def availability_chart(records: Iterable[dict]):
    """Create host availability as a donut chart."""
    frame = pd.DataFrame(records)

    if frame.empty or "status" not in frame:
        return go.Figure()

    counts = frame["status"].value_counts().reset_index()
    counts.columns = ["Status", "Count"]

    figure = px.pie(
        counts,
        names="Status",
        values="Count",
        hole=0.65,
        title="Host Availability",
    )
    figure.update_layout(template="plotly_dark")
    return figure


def http_response_chart(records: Iterable[dict]):
    """Create an HTTP response-time chart."""
    frame = pd.DataFrame(records)

    if frame.empty or "response_time_ms" not in frame:
        return go.Figure()

    frame = frame.dropna(subset=["response_time_ms"])

    if frame.empty:
        return go.Figure()

    figure = px.bar(
        frame,
        x="url",
        y="response_time_ms",
        color="status_code",
        title="HTTP Response Times",
    )
    figure.update_layout(
        template="plotly_dark",
        xaxis_title="Website",
        yaxis_title="Response Time (ms)",
    )
    return figure


def diagnostic_history_chart(records: Iterable[dict]):
    """Create a chart from general diagnostic history."""
    frame = pd.DataFrame(records)

    if frame.empty:
        return go.Figure()

    if "timestamp" not in frame or "diagnostic_type" not in frame:
        return go.Figure()

    counts = (
        frame.groupby(["timestamp", "diagnostic_type"])
        .size()
        .reset_index(name="count")
    )

    figure = px.bar(
        counts,
        x="timestamp",
        y="count",
        color="diagnostic_type",
        title="Diagnostic History",
    )
    figure.update_layout(
        template="plotly_dark",
        xaxis_title="Time",
        yaxis_title="Number of Checks",
        barmode="stack",
    )
    return figure