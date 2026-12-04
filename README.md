# Network Monitoring Tool

A Streamlit-based network diagnostics dashboard for checking connectivity, DNS records, TCP ports, HTTP/HTTPS endpoints, local network configuration, and diagnostic history.

## Features

- **Dashboard overview** — Visual summary of latency, availability, HTTP response, and diagnostic activity
- **Connectivity checker** — Ping hosts and view latency, packet loss, status, and raw output
- **DNS lookup** — Retrieve A, AAAA, MX, and NS records
- **TCP port checker** — Check a restricted set of approved TCP ports with authorization confirmation
- **HTTP/HTTPS checker** — Inspect status codes, response time, redirects, headers, and GET/HEAD responses
- **Network information** — View hostname, local IP, gateways, interfaces, and assigned addresses
- **Diagnostic history** — Store and review previous checks in SQLite

## Requirements

- Python 3.10 or later recommended
- Internet access for remote DNS, HTTP, and connectivity checks
- Platform-compatible `ping` command for connectivity tests
- Permission to scan only hosts and networks you own or are authorized to test

## Installation

Clone the repository:

```bash
git clone https://github.com/sonam869/network-monitoring-tool.git
cd network-monitoring-tool
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Running the Application

```bash
streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`, in the terminal.

## Usage

Use the sidebar to open a diagnostic tool:

1. **Dashboard Overview** — Review data collected during the current Streamlit session.
2. **Connectivity** — Enter a hostname or IP address, choose the ping count and timeout, then run the check.
3. **DNS Lookup** — Enter a domain and resolve supported DNS record types.
4. **TCP Port Checker** — Select approved ports and confirm authorization before scanning a target.
5. **HTTP/HTTPS Checker** — Enter a URL and choose a GET or HEAD request.
6. **Network Information** — Inspect local host and network configuration.
7. **History** — Review or clear SQLite-backed diagnostic results.

### Diagnostic History

Diagnostic results are saved to a local SQLite database managed by `utils/history.py`. The database location is determined at runtime by the application utility module.

## Running Tests

Run the test suite from the repository root:

```bash
pytest
```

For verbose output:

```bash
pytest -v
```

## Project Structure

```text
.
├── app.py                 # Streamlit application and page navigation
├── dashboard/
│   ├── charts.py          # Plotly chart components
│   ├── components.py      # Shared dashboard components
│   └── overview.py        # Dashboard overview rendering
├── modules/
│   ├── connectivity.py    # Ping and connectivity checks
│   ├── dns_lookup.py      # DNS record resolution
│   ├── http_checker.py    # HTTP/HTTPS requests
│   ├── network_info.py    # Local network discovery
│   └── port_scanner.py    # Authorized TCP port checks
├── testing/
│   ├── test_connectivity.py
│   ├── test_dns.py
│   ├── test_http.py
│   ├── test_network_info.py
│   └── test_ports.py
├── utils/
│   ├── history.py         # SQLite diagnostic history
│   └── validators.py      # Host and URL validation
├── requirements.txt
└── .gitignore
```

## Dependencies

- [Streamlit](https://streamlit.io/) — interactive web interface
- [Requests](https://requests.readthedocs.io/) — HTTP requests
- [dnspython](https://www.dnspython.org/) — DNS lookups
- [Pandas](https://pandas.pydata.org/) — tabular data
- [Plotly](https://plotly.com/python/) — charts and visualization
- [pytest](https://pytest.org/) and [pytest-mock](https://pytest-mock.readthedocs.io/) — testing

## Authorization and Responsible Use

Use this tool only with hosts and networks you own or have explicit permission to test. The port scanner is intentionally limited to approved ports, but authorization is still required before scanning. Do not use the application for unauthorized scanning or monitoring.

## License

No license file is currently included in this repository. Add a license if you intend to define permitted reuse and distribution terms.
