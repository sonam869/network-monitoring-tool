"""Dashboard overview page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.charts import (
    availability_chart,
    diagnostic_history_chart,
    http_response_chart,
    latency_chart,
)


def render_overview(
    latency_records: list[dict],
    availability_records: list[dict],
    http_records: list[dict],
    history_records: list[dict],
) -> None:
    """Render summary metrics and interactive charts."""
    st.title("Network Health Dashboard")
    st.caption("Live overview of diagnostic activity.")

    availability_frame = pd.DataFrame(availability_records)
    latency_frame = pd.DataFrame(latency_records)

    reachable_count = 0
    unreachable_count = 0

    if not availability_frame.empty and "status" in availability_frame:
        statuses = availability_frame["status"].astype(str).str.lower()
        reachable_count = int(statuses.eq("online").sum())
        unreachable_count = int(statuses.eq("offline").sum())

    total_hosts = (
        availability_frame["host"].nunique()
        if not availability_frame.empty and "host" in availability_frame
        else 0
    )

    average_latency = None
    if not latency_frame.empty and "latency_ms" in latency_frame:
        valid_latency = pd.to_numeric(
            latency_frame["latency_ms"],
            errors="coerce",
        ).dropna()

        if not valid_latency.empty:
            average_latency = float(valid_latency.mean())

    successful_http = sum(
        1
        for record in http_records
        if isinstance(record.get("status_code"), int)
        and 200 <= record["status_code"] < 400
    )

    metric_columns = st.columns(5)
    metric_columns[0].metric("Hosts Checked", total_hosts)
    metric_columns[1].metric("Reachable", reachable_count)
    metric_columns[2].metric("Unreachable", unreachable_count)
    metric_columns[3].metric(
        "Average Latency",
        f"{average_latency:.1f} ms"
        if average_latency is not None
        else "N/A",
    )
    metric_columns[4].metric("Successful HTTP", successful_http)

    if total_hosts == 0:
        health = "No Data"
    elif unreachable_count == 0:
        health = "Healthy"
    elif reachable_count > unreachable_count:
        health = "Degraded"
    else:
        health = "Poor"

    st.subheader(f"Network Health: {health}")

    left_chart, right_chart = st.columns(2)

    with left_chart:
        st.plotly_chart(
            latency_chart(latency_records),
            use_container_width=True,
            key="dashboard_latency_chart",
        )

    with right_chart:
        st.plotly_chart(
            availability_chart(availability_records),
            use_container_width=True,
            key="dashboard_availability_chart",
        )

    left_chart, right_chart = st.columns(2)

    with left_chart:
        st.plotly_chart(
            http_response_chart(http_records),
            use_container_width=True,
            key="dashboard_http_response_chart",
        )

    with right_chart:
        st.plotly_chart(
            diagnostic_history_chart(history_records),
            use_container_width=True,
            key="dashboard_diagnostic_history_chart",
        )