"""Phase 4 Streamlit application."""

from __future__ import annotations
import json
import pandas as pd
import streamlit as st
from utils.history import add_diagnostic

from utils.history import (
    clear_diagnostic_history,
    get_diagnostic_history,
)
from modules.connectivity import check_connectivity
from modules.dns_lookup import lookup_dns

from modules.port_scanner import (
    ALLOWED_PORTS,
    scan_ports,
    validate_scan_ports,
)
from modules.http_checker import check_http
from utils.validators import validate_host, validate_url
from modules.network_info import (
    get_default_gateways,
    get_hostname,
    get_local_ip,
    get_network_interfaces,
)
from dashboard.overview import render_overview
from utils.history import initialize_database
import datetime as dt
initialize_database()

if "latency_records" not in st.session_state:
    st.session_state.latency_records = []

if "availability_records" not in st.session_state:
    st.session_state.availability_records = []

if "http_records" not in st.session_state:
    st.session_state.http_records = []

if "history_records" not in st.session_state:
    st.session_state.history_records = []
st.set_page_config(
    page_title="Network Monitoring Tool",
    page_icon="🌐",
    layout="wide",
)

with st.sidebar:
    st.title("Network Monitoring")
    st.caption("Diagnostic dashboard")
    page = st.radio(
        "Navigation",
        options=["Dashboard Overview","Connectivity", "DNS Lookup","TCP Port Checker","HTTP/HTTPS Checker","Network Information","History",],
        label_visibility="collapsed",
    )

st.markdown(
    """
    <style>
    [data-testid="stMetric"] {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 12px;
        padding: 16px;
    }
    [data-testid="stMetricLabel"] {
        font-weight: 700;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
#dashboard
if page == "Dashboard Overview":
    render_overview(
        latency_records=st.session_state.latency_records,
        availability_records=st.session_state.availability_records,
        http_records=st.session_state.http_records,
        history_records=st.session_state.history_records,
    )

#connectivity
elif page == "Connectivity":
    st.title("Network Connectivity Checker")
    st.caption("Phase 4: Connectivity and DNS diagnostics.")

    host = st.text_input(
        "Hostname or IP address",
        value="127.0.0.1",
        placeholder="example.com or 192.168.1.1",
        key="connectivity_host",
    )

    ping_count = st.slider("Ping count", 1, 10, 4)
    timeout_ms = st.select_slider(
        "Response timeout per packet",
        options=[500, 1000, 1500, 2000, 3000, 5000],
        value=1000,
        format_func=lambda milliseconds: f"{milliseconds} ms",
    )

    if st.button("Check connectivity", type="primary"):
        try:
            normalized_host = validate_host(host)
        except ValueError as exc:
            st.error(str(exc))
        else:
            with st.spinner(f"Pinging {normalized_host}..."):
                result = check_connectivity(
                    host=normalized_host,
                    count=ping_count,
                    timeout_ms=timeout_ms,
                )

            add_diagnostic(
            diagnostic_type="Connectivity",
            target=result["host"],
            status=result["status"],
            latency_ms=result["average_latency_ms"],
            details={
                "packet_loss_percent": result["packet_loss_percent"],
                "ping_count": ping_count,
                "timeout_ms": timeout_ms,
            },
            error=result["error"],
            )    

            if result["status"] == "Online":
                st.success(f"{normalized_host} is online")
            else:
                st.error(f"{normalized_host} is offline or unreachable")

            status_column, latency_column, loss_column = st.columns(3)

            status_column.metric("Status", result["status"])

            average_latency = result["average_latency_ms"]
            if average_latency is None:
                latency_display = "N/A"
            elif average_latency == 0:
                latency_display = "< 1 ms (rounded)"
            else:
                latency_display = f"{average_latency:.1f} ms"

            latency_column.metric("Average Latency", latency_display)

            packet_loss = result["packet_loss_percent"]
            loss_column.metric(
                "Packet Loss",
                f"{packet_loss:.1f}%"
                if isinstance(packet_loss, (int, float))
                else "Unknown",
            )
            if result["error"]:
             st.caption(result["error"])
    with st.expander("Raw ping output"):
        st.text(result["raw_output"] or "No output captured.")

    timestamp = dt.datetime.now().isoformat(timespec="seconds")

    st.session_state.latency_records.append(
    {
        "timestamp": timestamp,
        "host": result["host"],
        "latency_ms": result["average_latency_ms"],
    }
    )

    st.session_state.availability_records.append(
      {
        "timestamp": timestamp,
        "host": result["host"],
        "status": result["status"],
       }
    )

    st.session_state.history_records.append(
       {
        "timestamp": timestamp,
        "diagnostic_type": "Connectivity",
       }
    )
#tcp port
elif page == "TCP Port Checker":
    st.title("Authorized TCP Port Checker")
    st.caption(
        "Scan only hosts you own or are explicitly authorized to test."
    )

    host = st.text_input(
        "Hostname or IP address",
        value="127.0.0.1",
        key="port_host",
    )

    timeout = st.select_slider(
        "Connection timeout",
        options=[0.5, 1.0, 1.5, 2.0, 3.0, 5.0],
        value=1.5,
        format_func=lambda seconds: f"{seconds:g} seconds",
    )

    selected_ports = st.multiselect(
        "Authorized TCP ports",
        options=ALLOWED_PORTS,
        default=[80, 443],
    )

    authorized = st.checkbox(
        "I confirm that I am authorized to scan this target."
    )

    if st.button("Check ports", type="primary"):
        if not authorized:
            st.warning(
                "Authorization confirmation is required before scanning."
            )
        else:
            try:
                normalized_host = validate_host(host)
                normalized_ports = validate_scan_ports(selected_ports)
            except ValueError as exc:
                st.error(str(exc))
            else:
                with st.spinner(
                    f"Checking approved ports on {normalized_host}..."
                ):
                    results = scan_ports(
                        normalized_host,
                        normalized_ports,
                        timeout=timeout,
                    )
                 # Save each port result to SQLite.
                for port_result in results:
                  add_diagnostic(
                diagnostic_type="TCP Port",
                target=f"{port_result['host']}:{port_result['port']}",
                status=port_result["status"],
                 details={
                    "service": port_result["service"],
                     "status_detail": port_result["status_detail"],
                 },
                  error=port_result["error"],
                )
                frame = pd.DataFrame(results)
                frame = frame[
                    ["host", "port", "service", "status", "status_detail"]
                ]

                st.dataframe(
                    frame,
                    use_container_width=True,
                    hide_index=True,
                )

                open_count = sum(
                    1 for result in results if result["status"] == "Open"
                )
                unknown_count = sum(
                    1 for result in results
                    if result["status"] != "Open"
                    and result["status"] != "Closed"
                )

                first, second, third = st.columns(3)
                first.metric("Ports Checked", len(results))
                second.metric("Open", open_count)
                third.metric("Closed / Unknown", len(results) - open_count)

elif page == "HTTP/HTTPS Checker":
    st.title("HTTP/HTTPS Website Checker")
    st.caption("Check status, response time, redirects, and headers.")

    url = st.text_input(
        "Website URL",
        value="https://example.com",
        placeholder="https://example.com",
        key="http_url",
    )

    method_column, timeout_column = st.columns(2)

    method = method_column.radio(
        "Request method",
        options=["GET", "HEAD"],
        horizontal=True,
    )

    timeout = timeout_column.select_slider(
        "Request timeout",
        options=[1.0, 2.0, 3.0, 5.0, 10.0, 15.0, 30.0],
        value=5.0,
        format_func=lambda seconds: f"{seconds:g} seconds",
    )

    if st.button("Check website", type="primary"):
        try:
            validated_url = validate_url(url)
        except ValueError as exc:
            st.error(str(exc))
        else:
            with st.spinner(f"Requesting {validated_url}..."):
                result = check_http(
                    validated_url,
                    method=method,
                    timeout=timeout,
                )
             # Save the HTTP result to SQLite.
            add_diagnostic(
                diagnostic_type="HTTP",
                target=result["final_url"] or result["url"],
                status="Success" if result["success"] else "Failure",
                status_code=result["status_code"],
                latency_ms=result["response_time_ms"],
                details={
                     "method": result["method"],
                    "reason": result["reason"],
                    },
                 error=result["error"],
                )
            status_column, response_column, url_column = st.columns(3)

            status_column.metric(
                "HTTP Status",
                result["status_code"]
                if result["status_code"] is not None
                else "Error",
            )

            if isinstance(result["response_time_ms"], (int, float)):
                response_column.metric(
                    "Response Time",
                    f"{result['response_time_ms']:.2f} ms",
                )
            else:
                response_column.metric("Response Time", "N/A")

            url_column.metric(
                "Request Method",
                result["method"],
            )

            if result["success"]:
                st.success(
                    f"Website responded successfully "
                    f"(HTTP {result['status_code']})."
                )
            elif result["error"]:
                st.error(result["error"])
            elif result["status_code"] is not None:
                st.warning(
                    f"Website responded with HTTP "
                    f"{result['status_code']} {result['reason']}."
                )

            if result["final_url"]:
                st.caption(f"Final URL: {result['final_url']}")

            if result["headers"]:
                st.subheader("Response Headers")
                header_frame = pd.DataFrame(
                    [
                        {"Header": name, "Value": value}
                        for name, value in result["headers"].items()
                    ]
                )
                st.dataframe(
                    header_frame,
                    use_container_width=True,
                    hide_index=True,
                )
    timestamp = dt.datetime.now().isoformat(timespec="seconds")

    st.session_state.http_records.append(
    {
        "timestamp": timestamp,
        "url": result["final_url"] or result["url"],
        "status_code": result["status_code"],
        "response_time_ms": result["response_time_ms"],
    }
    )

    st.session_state.history_records.append(
    {
        "timestamp": timestamp,
        "diagnostic_type": "HTTP",
    }
    )   
   
elif page == "Network Information":
    st.title("Network Interface Information")
    st.caption("Information about this computer and its network configuration.")

    hostname_column, ip_column = st.columns(2)

    hostname_column.metric("Hostname", get_hostname())
    ip_column.metric("Local IP Address", get_local_ip())

    gateways = get_default_gateways()

    if gateways:
        st.subheader("Default Gateway")
        for gateway in gateways:
            st.code(gateway)
    else:
        st.info(
            "No default gateway was returned. "
            "Gateway discovery may be unsupported or unavailable."
        )

    st.subheader("Detected Network Addresses")

    interfaces = get_network_interfaces()

    if interfaces:
        rows = []

        for interface in interfaces:
            rows.append(
                {
                    "Interface": interface["interface"],
                    "IPv4": ", ".join(interface["IPv4"])
                    if interface["IPv4"]
                    else "None",
                    "IPv6": ", ".join(interface["IPv6"])
                    if interface["IPv6"]
                    else "None",
                    "Status": interface["status"],
                }
            )

        interface_frame = pd.DataFrame(rows)
        st.dataframe(
            interface_frame,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.warning("No network interface addresses were detected.")

else:
    st.title("DNS Lookup")
    st.caption("Resolve A, AAAA, MX, and NS records.")

    domain = st.text_input(
        "Domain name",
        value="example.com",
        placeholder="example.com",
        key="dns_domain",
    )

    timeout = st.select_slider(
        "DNS timeout",
        options=[1.0, 2.0, 3.0, 5.0, 10.0],
        value=3.0,
        format_func=lambda seconds: f"{seconds:g} seconds",
    )
    lifetime = st.slider(
        "Maximum lookup lifetime",
        min_value=3.0,
        max_value=15.0,
        value=5.0,
        step=1.0,
    )

    if st.button("Lookup DNS", type="primary"):
        try:
            normalized_domain = validate_host(domain)
        except ValueError as exc:
            st.error(str(exc))
        else:
            with st.spinner(f"Resolving {normalized_domain}..."):
                result = lookup_dns(
                    normalized_domain,
                    timeout=timeout,
                    lifetime=lifetime,
                )

            ipv4_count = len(result["A"])
            ipv6_count = len(result["AAAA"])

            ipv4_column, ipv6_column, mx_column, ns_column = st.columns(4)
            ipv4_column.metric("A Records", ipv4_count)
            ipv6_column.metric("AAAA Records", ipv6_count)
            mx_column.metric("MX Records", len(result["MX"]))
            ns_column.metric("NS Records", len(result["NS"]))

            record_tabs = st.tabs(["A", "AAAA", "MX", "NS"])

            record_data = {
                "A": result["A"],
                "AAAA": result["AAAA"],
                "MX": result["MX"],
                "NS": result["NS"],
            }

            for tab, record_type in zip(record_tabs, ("A", "AAAA", "MX", "NS")):
                with tab:
                    records = record_data[record_type]

                    if records:
                        if record_type in {"A", "AAAA"}:
                            frame = pd.DataFrame({"Address": records})
                        elif record_type == "MX":
                            frame = pd.DataFrame(
                                [
                                    {
                                        "Priority": record.split(" ", 1)[0],
                                        "Mail Server": record.split(" ", 1)[1],
                                    }
                                    for record in records
                                ]
                            )
                        else:
                            frame = pd.DataFrame({"Nameserver": records})

                        st.dataframe(
                            frame,
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.info(
                            result["errors"].get(
                                record_type,
                                f"No {record_type} records were returned.",
                            )
                        )
                    for record_type in ("A", "AAAA", "MX", "NS"):
                        add_diagnostic(
                          diagnostic_type=f"DNS {record_type}",
                           target=normalized_domain,
                         status="Success" if result[record_type] else "No Records",
                         details={
                         "records": result[record_type],
                         },
                         error=result["errors"].get(record_type),
                          )

    elif page == "History":
      st.title("Diagnostic History")
      st.caption("Previous checks stored in SQLite.")

    history = get_diagnostic_history(limit=100)

    if history:
        frame = pd.DataFrame(history)

        for record in history:
            if record["details"]:
                try:
                    json.loads(record["details"])
                except (json.JSONDecodeError, TypeError):
                    pass

        st.dataframe(
            frame[
                [
                    "id",
                    "created_at",
                    "diagnostic_type",
                    "target",
                    "status",
                    "latency_ms",
                    "status_code",
                    "error",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        if st.button("Clear diagnostic history", type="secondary"):
            clear_diagnostic_history()
            st.success("Diagnostic history cleared.")
            st.rerun()
    else:
        st.info("No diagnostic history has been recorded.")