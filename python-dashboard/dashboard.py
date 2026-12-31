
import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="NexServe | Monitoring",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

SERVER_URL = "https://nexserve-server.onrender.com"

# =====================================================
# CUSTOM DESIGN
# =====================================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background: #0b1120;
        color: #e2e8f0;
    }

    [data-testid="stSidebar"] {
        background: #111b2e;
        border-right: 1px solid #24334d;
    }

    [data-testid="stSidebar"] * {
        color: #dbeafe;
    }

    .main-title {
        font-size: 32px;
        font-weight: 800;
        color: #f1f5f9;
        margin-bottom: 2px;
    }

    .subtitle {
        color: #94a3b8;
        font-size: 14px;
        margin-bottom: 20px;
    }

    .section-title {
        font-size: 21px;
        font-weight: 700;
        color: #e2e8f0;
        margin-top: 12px;
        margin-bottom: 14px;
    }

    .metric-card {
        background: linear-gradient(145deg, #17243a, #111c30);
        border: 1px solid #263b59;
        border-radius: 13px;
        padding: 19px;
        min-height: 115px;
        margin-bottom: 12px;
    }

    .metric-label {
        color: #94a3b8;
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.7px;
    }

    .metric-value {
        color: #f8fafc;
        font-size: 27px;
        font-weight: 800;
        margin-top: 10px;
    }

    .metric-icon {
        font-size: 20px;
        float: right;
    }

    .status-online {
        background: #123b32;
        color: #4ade80;
        border: 1px solid #166534;
        padding: 8px 13px;
        border-radius: 20px;
        display: inline-block;
        font-size: 13px;
        font-weight: 600;
    }

    .status-offline {
        background: #451a24;
        color: #fca5a5;
        border: 1px solid #991b1b;
        padding: 8px 13px;
        border-radius: 20px;
        display: inline-block;
        font-size: 13px;
        font-weight: 600;
    }

    div[data-testid="stMetric"] {
        background: #142138;
        border: 1px solid #263b59;
        padding: 14px;
        border-radius: 12px;
    }

    div[data-testid="stMetricLabel"] {
        color: #94a3b8;
    }

    div[data-testid="stMetricValue"] {
        color: #f8fafc;
    }

    div[data-testid="stProgress"] > div {
        background-color: #24334d;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #263b59;
        border-radius: 10px;
        overflow: hidden;
    }

    div[data-testid="stTabs"] button {
        color: #94a3b8;
    }

    .footer {
        text-align: center;
        color: #64748b;
        font-size: 12px;
        padding: 25px 0 10px 0;
    }

    .small-note {
        color: #94a3b8;
        font-size: 12px;
    }

    hr {
        border-color: #263b59;
    }
</style>
""", unsafe_allow_html=True)

# =====================================================
# API FUNCTIONS
# =====================================================

def fetch_api(endpoint):
    try:
        response = requests.get(
            f"{SERVER_URL}{endpoint}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()

    except (requests.exceptions.RequestException, ValueError):
        return None


def to_number(value):
    try:
        if isinstance(value, str):
            value = (
                value.replace(" MB", "")
                .replace(" ms", "")
                .replace("%", "")
            )
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def make_dataframe(data):
    if not data:
        return pd.DataFrame()

    df = pd.DataFrame(data)

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(
            df["timestamp"],
            errors="coerce"
        )
        df = df.dropna(subset=["timestamp"])
        df = df.sort_values("timestamp")

    return df


def metric_card(label, value, icon):
    st.markdown(f"""
        <div class="metric-card">
            <span class="metric-icon">{icon}</span>
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
    """, unsafe_allow_html=True)


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:
    st.markdown("## 🌐 NexServe")
    st.caption("SERVER MONITORING PLATFORM")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Overview",
            "System Monitoring",
            "Request Analytics",
            "Load Testing",
            "Error Monitoring",
            "Server Information"
        ],
        label_visibility="visible"
    )

    st.divider()

    st.markdown("### Connection")
    st.caption("Target: https://nexserve-server.onrender.com/")

    st.markdown("""
        <div class="small-note">
            Node.js + Express.js<br>
            Python + Streamlit
        </div>
    """, unsafe_allow_html=True)

    st.divider()
    st.caption("NexServe v1.0")

# =====================================================
# AUTOMATIC REFRESH
# =====================================================

st_autorefresh(
    interval=5000,
    key="nexserve_refresh"
)

# =====================================================
# FETCH SERVER DATA
# =====================================================

performance = fetch_api("/api/performance")
cpu_data = fetch_api("/api/cpu-history")
memory_data = fetch_api("/api/memory-history")
request_data = fetch_api("/api/request-history")
load_data = fetch_api("/api/load-history")
error_data = fetch_api("/api/error-history")
server_info = fetch_api("/api/server-info")

# =====================================================
# HEADER
# =====================================================

st.markdown(
    '<div class="main-title">NexServe</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Real-time HTTP Server Performance '
    'and Monitoring Platform</div>',
    unsafe_allow_html=True
)

last_updated = datetime.now().astimezone().strftime(
    "%d %b %Y | %I:%M:%S %p"
)

st.caption(f"🕒 Last updated: {last_updated}")

# =====================================================
# CONNECTION CHECK
# =====================================================

if performance is None:
    st.markdown(
        '<div class="status-offline">● SERVER OFFLINE</div>',
        unsafe_allow_html=True
    )

    st.error("Unable to connect to NexServe.")

    st.markdown("Start your backend server:")
    st.code("node server.js", language="powershell")

    st.stop()

st.markdown(
    '<div class="status-online">● SERVER ONLINE</div>',
    unsafe_allow_html=True
)

# =====================================================
# COMMON DATA
# =====================================================

total_requests = performance.get("totalRequests", 0)
successful_requests = performance.get("successfulRequests", 0)
failed_requests = performance.get("failedRequests", 0)
average_response = performance.get("averageResponseTime", "0 ms")
cpu_usage = performance.get("cpuUsage", "0%")
rps = to_number(performance.get("requestsPerSecond", 0))
total_errors = performance.get("totalErrors", 0)

completed = performance.get(
    "completedRequests",
    successful_requests + failed_requests
)

success_rate = (
    successful_requests / completed * 100
    if completed > 0 else 0
)

failure_rate = (
    failed_requests / completed * 100
    if completed > 0 else 0
)

memory = performance.get("memoryUsage", {})

rss = to_number(memory.get("rss", 0))
heap_used = to_number(memory.get("heapUsed", 0))
heap_total = to_number(memory.get("heapTotal", 0))

# Calculate heap memory percentage
heap_percentage = (
    (heap_used / heap_total) * 100
    if heap_total > 0 else 0
)

# =====================================================
# PAGE 1: OVERVIEW
# =====================================================

if page == "Overview":

    st.markdown(
        '<div class="section-title">📊 Performance Overview</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card("Total Requests", total_requests, "🌐")

    with c2:
        metric_card("Successful Requests", successful_requests, "✅")

    with c3:
        metric_card("Failed Requests", failed_requests, "❌")

    c4, c5, c6 = st.columns(3)

    with c4:
        metric_card("Average Response", average_response, "⚡")

    with c5:
        metric_card("CPU Usage", cpu_usage, "⚙️")

    with c6:
        metric_card("Requests / Second", f"{rps:.2f}", "📈")

    st.divider()

    st.markdown(
        '<div class="section-title">Request Reliability</div>',
        unsafe_allow_html=True
    )

    a, b = st.columns(2)

    a.metric("Success Rate", f"{success_rate:.2f}%")
    b.metric("Failure Rate", f"{failure_rate:.2f}%")

    st.progress(
        min(max(success_rate / 100, 0), 1),
        text=f"Successful requests: {success_rate:.2f}%"
    )

    st.divider()

    st.markdown(
        '<div class="section-title">System Resources</div>',
        unsafe_allow_html=True
    )

    m1, m2, m3 = st.columns(3)

    m1.metric("RSS Memory", f"{rss:.2f} MB")
    m2.metric("Heap Used", f"{heap_used:.2f} MB")
    m3.metric("Heap Total", f"{heap_total:.2f} MB")


    st.progress(
        min(max(heap_percentage / 100, 0), 1),
        text=f"Heap usage: {heap_percentage:.2f}%"
    )

    st.divider()

    st.markdown(
        '<div class="section-title">HTTP Method Summary</div>',
        unsafe_allow_html=True
    )

    methods = performance.get("methodStatistics", {})

    method_df = pd.DataFrame({
        "Method": ["GET", "POST", "PUT", "DELETE"],
        "Requests": [
            methods.get("GET", 0),
            methods.get("POST", 0),
            methods.get("PUT", 0),
            methods.get("DELETE", 0)
        ]
    })

    st.bar_chart(
        method_df.set_index("Method"),
        color="#38bdf8"
    )

# =====================================================
# PAGE 2: SYSTEM MONITORING
# =====================================================

elif page == "System Monitoring":

    st.markdown(
        '<div class="section-title">⚙️ System Monitoring</div>',
        unsafe_allow_html=True
    )

    st.subheader("Live CPU Usage")

    st.metric("Current CPU Usage", cpu_usage)

    if cpu_data and cpu_data.get("success"):

        cpu_df = make_dataframe(
            cpu_data.get("history", [])
        )

        if not cpu_df.empty and "cpuUsage" in cpu_df.columns:

            cpu_df["cpuUsage"] = pd.to_numeric(
                cpu_df["cpuUsage"],
                errors="coerce"
            )

            cpu_df = cpu_df.dropna(subset=["cpuUsage"])

            if not cpu_df.empty:

                a, b, c = st.columns(3)

                a.metric(
                    "Current",
                    f"{cpu_df['cpuUsage'].iloc[-1]:.2f}%"
                )

                b.metric(
                    "Average",
                    f"{cpu_df['cpuUsage'].mean():.2f}%"
                )

                c.metric(
                    "Maximum",
                    f"{cpu_df['cpuUsage'].max():.2f}%"
                )

                st.line_chart(
                    cpu_df.set_index("timestamp")["cpuUsage"],
                    color="#38bdf8",
                    x_label="Time",
                    y_label="CPU Usage (%)"
                )

        else:
            st.info("No CPU history available.")

    else:
        st.warning("Unable to retrieve CPU history.")

    st.divider()

    st.subheader("Live Memory Usage")

    m1, m2, m3 = st.columns(3)

    m1.metric("RSS", f"{rss:.2f} MB")
    m2.metric("Heap Used", f"{heap_used:.2f} MB")
    m3.metric("Heap Total", f"{heap_total:.2f} MB")

    st.progress(
        min(max(heap_percentage / 100, 0), 1),
        text=f"Heap usage: {heap_percentage:.2f}%"
    )

    st.divider()

    st.subheader("Memory History")

    if memory_data and memory_data.get("success"):

        memory_df = make_dataframe(
            memory_data.get("history", [])
        )

        columns = [
            col for col in ["rss", "heapUsed", "heapTotal"]
            if col in memory_df.columns
        ]

        if not memory_df.empty and columns:

            for col in columns:
                memory_df[col] = pd.to_numeric(
                    memory_df[col],
                    errors="coerce"
                )

            st.line_chart(
                memory_df.set_index("timestamp")[columns],
                x_label="Time",
                y_label="Memory (MB)"
            )

        else:
            st.info("No memory history available.")

    else:
        st.warning("Unable to retrieve memory history.")

# =====================================================
# PAGE 3: REQUEST ANALYTICS
# =====================================================

elif page == "Request Analytics":

    st.markdown(
        '<div class="section-title">🌐 Request Analytics</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3)

    a.metric("Total Requests", total_requests)
    b.metric("Successful", successful_requests)
    c.metric("Failed", failed_requests)

    st.divider()

    st.subheader("HTTP Method Statistics")

    methods = performance.get("methodStatistics", {})

    cols = st.columns(4)

    for col, method in zip(
        cols, ["GET", "POST", "PUT", "DELETE"]
    ):
        col.metric(
            f"{method} Requests",
            methods.get(method, 0)
        )

    method_df = pd.DataFrame({
        "Method": ["GET", "POST", "PUT", "DELETE"],
        "Requests": [
            methods.get("GET", 0),
            methods.get("POST", 0),
            methods.get("PUT", 0),
            methods.get("DELETE", 0)
        ]
    })

    st.bar_chart(
        method_df.set_index("Method"),
        color="#22d3ee"
    )

    st.divider()

    st.subheader("Request History")

    if request_data and request_data.get("success"):

        request_df = make_dataframe(
            request_data.get("history", [])
        )

        if not request_df.empty:

            display_columns = [
                col for col in [
                    "timestamp",
                    "method",
                    "url",
                    "statusCode",
                    "responseTime",
                    "result"
                ]
                if col in request_df.columns
            ]

            st.dataframe(
                request_df[display_columns].sort_values(
                    "timestamp",
                    ascending=False
                ),
                width="stretch",
                hide_index=True
            )

            if "responseTime" in request_df.columns:

                request_df["responseTime"] = pd.to_numeric(
                    request_df["responseTime"],
                    errors="coerce"
                )

                st.subheader("Response Time Analysis")

                chart_df = request_df.dropna(
                    subset=["responseTime"]
                )

                if not chart_df.empty:

                    st.line_chart(
                        chart_df.set_index("timestamp")[
                            "responseTime"
                        ],
                        color="#38bdf8",
                        x_label="Time",
                        y_label="Response Time (ms)"
                    )

        else:
            st.info("No request records available.")

    else:
        st.warning("Unable to retrieve request history.")

# =====================================================
# PAGE 4: LOAD TESTING
# =====================================================

elif page == "Load Testing":

    st.markdown(
        '<div class="section-title">🧪 Load Testing Analytics</div>',
        unsafe_allow_html=True
    )

    if load_data and load_data.get("success"):

        results = load_data.get("results", [])

        st.metric(
            "Total Load Tests",
            load_data.get("totalTests", len(results))
        )

        if results:

            load_df = pd.DataFrame(results)

            st.subheader("Load Test Records")

            st.dataframe(
                load_df,
                width="stretch",
                hide_index=True
            )

            numeric_columns = [
                "totalRequests",
                "averageResponseTime",
                "requestsPerSecond",
                "successPercentage",
                "failurePercentage"
            ]

            for col in numeric_columns:
                if col in load_df.columns:
                    load_df[col] = pd.to_numeric(
                        load_df[col],
                        errors="coerce"
                    )

            if "totalRequests" in load_df.columns:

                load_df = load_df.dropna(
                    subset=["totalRequests"]
                )

                load_df = load_df.sort_values("totalRequests")

                if "averageResponseTime" in load_df.columns:

                    st.subheader("Average Response Time")

                    st.line_chart(
                        load_df.set_index("totalRequests")[
                            "averageResponseTime"
                        ],
                        color="#fbbf24",
                        x_label="Total Requests",
                        y_label="Response Time (ms)"
                    )

                if "requestsPerSecond" in load_df.columns:

                    st.subheader("Throughput")

                    st.line_chart(
                        load_df.set_index("totalRequests")[
                            "requestsPerSecond"
                        ],
                        color="#22d3ee",
                        x_label="Total Requests",
                        y_label="Requests Per Second"
                    )

                if "successPercentage" in load_df.columns:

                    st.subheader("Success Rate")

                    st.line_chart(
                        load_df.set_index("totalRequests")[
                            "successPercentage"
                        ],
                        color="#4ade80",
                        x_label="Total Requests",
                        y_label="Success Rate (%)"
                    )

        else:
            st.info("No load tests have been recorded yet.")

    else:
        st.warning("Unable to retrieve load-test history.")

# =====================================================
# PAGE 5: ERROR MONITORING
# =====================================================

elif page == "Error Monitoring":

    st.markdown(
        '<div class="section-title">🚨 Error Monitoring</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3)

    a.metric("Total Errors", total_errors)
    b.metric("Failed Requests", failed_requests)
    c.metric("Failure Rate", f"{failure_rate:.2f}%")

    st.divider()

    if error_data and error_data.get("success"):

        errors = error_data.get("history", [])

        if errors:

            error_df = make_dataframe(errors)

            if not error_df.empty:

                st.subheader("Recent Error Records")

                display_columns = [
                    col for col in [
                        "timestamp",
                        "errorId",
                        "requestId",
                        "method",
                        "url",
                        "statusCode",
                        "message"
                    ]
                    if col in error_df.columns
                ]

                st.dataframe(
                    error_df[display_columns].sort_values(
                        "timestamp",
                        ascending=False
                    ),
                    width="stretch",
                    hide_index=True
                )

                if "statusCode" in error_df.columns:

                    st.subheader("Status Code Distribution")

                    status_df = (
                        error_df["statusCode"]
                        .astype(str)
                        .value_counts()
                        .rename_axis("Status Code")
                        .reset_index(name="Count")
                    )

                    st.bar_chart(
                        status_df.set_index("Status Code"),
                        color="#fb7185"
                    )

        else:
            st.success("No recorded errors. NexServe is running without recorded errors.")

    else:
        st.warning("Unable to retrieve error history.")

# =====================================================
# PAGE 6: SERVER INFORMATION
# =====================================================

elif page == "Server Information":

    st.markdown(
        '<div class="section-title">🖥️ Server Information</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3)

    a.metric(
        "Server Name",
        performance.get("server", "NexServe")
    )

    b.metric(
        "Uptime",
        performance.get("uptime", "N/A")
    )

    c.metric(
        "CPU Usage",
        cpu_usage
    )

    st.divider()

    if server_info:

        technology = server_info.get("technology", {})

        st.subheader("Technical Details")

        details = {
            "Environment": server_info.get("environment", "N/A"),
            "Runtime": technology.get("runtime", "N/A"),
            "Framework": technology.get("framework", "N/A"),
            "Node.js Version": server_info.get("nodeVersion", "N/A"),
            "Platform": server_info.get("platform", "N/A"),
            "Architecture": server_info.get("architecture", "N/A"),
            "Process ID": server_info.get("processId", "N/A")
        }

        details_df = pd.DataFrame(
            list(details.items()),
            columns=["Property", "Value"]
        )

        st.dataframe(
            details_df,
            width="stretch",
            hide_index=True
        )

    else:
        st.warning("Server information is unavailable.")

    st.divider()

    st.subheader("Current Performance Summary")

    summary = pd.DataFrame({
        "Metric": [
            "Total Requests",
            "Successful Requests",
            "Failed Requests",
            "Total Errors",
            "Average Response Time",
            "Requests Per Second"
        ],
        "Value": [
            total_requests,
            successful_requests,
            failed_requests,
            total_errors,
            average_response,
            f"{rps:.2f}"
        ]
    })

    st.dataframe(
        summary,
        width="stretch",
        hide_index=True
    )

# =====================================================
# FOOTER
# =====================================================

st.markdown("---")

st.markdown("""
<div class="footer">
    <b>NexServe</b> | HTTP Server Performance Monitoring System<br>
    Developed using Node.js, Express.js, Python and Streamlit<br>
    Automatic refresh interval: 5 seconds
</div>
""", unsafe_allow_html=True)
