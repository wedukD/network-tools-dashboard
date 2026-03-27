"""
app.py
------
Network Tools Dashboard – main Streamlit application.

Pages
-----
  Home | Subnet Calculator | IP Address Planner | VLAN Designer | Network Monitoring
"""

import io
import json
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.auth import (
    delete_calculation,
    get_user_calculations,
    login_user,
    register_user,
    save_calculation,
)
from utils.monitoring import get_simulated_devices, get_traffic_history
from utils.network_tools import calculate_subnet, design_vlan, plan_subnets

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG  (must be first Streamlit call)
# ═══════════════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Network Tools Dashboard",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════════════════════
#  GLOBAL CSS
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(
    """
    <style>
    /* ── App background ── */
    .stApp { background-color: #0f1117; }

    /* ── Metric cards ── */
    .card {
        background: linear-gradient(135deg, #1e2130, #252a3a);
        border: 1px solid #2e3450;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 10px;
    }
    .card-label {
        font-size: 0.75rem;
        color: #8b95b0;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 4px;
    }
    .card-value {
        font-size: 1.25rem;
        font-weight: 700;
        color: #e8eaf6;
    }

    /* ── Section headings ── */
    .section-title {
        font-size: 1.5rem;
        font-weight: 700;
        color: #7986cb;
        margin-bottom: 4px;
    }
    .section-sub {
        color: #8b95b0;
        font-size: 0.9rem;
        margin-bottom: 20px;
    }

    /* ── Code blocks ── */
    pre {
        background: #1a1e2e !important;
        border: 1px solid #2e3450;
        border-radius: 8px;
        padding: 14px !important;
        font-size: 0.82rem;
        color: #a8ff78 !important;
    }

    /* ── Status badges ── */
    .badge-up   { color: #69f0ae; font-weight: 700; }
    .badge-down { color: #ff5252; font-weight: 700; }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: #13161f;
        border-right: 1px solid #1e2130;
    }

    /* ── Buttons ── */
    .stButton > button {
        border-radius: 6px;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ═══════════════════════════════════════════════════════════════════════════════
#  SESSION STATE INITIALISATION
# ═══════════════════════════════════════════════════════════════════════════════

for _k, _v in {
    "user_id":          None,
    "username":         None,
    "auth_tab":         "Login",
    "auto_refresh":     False,
    "refresh_counter":  0,
}.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

# ═══════════════════════════════════════════════════════════════════════════════
#  HELPER UTILITIES
# ═══════════════════════════════════════════════════════════════════════════════

def _card(label: str, value: str) -> str:
    """Return HTML for a metric card."""
    return (
        f'<div class="card">'
        f'<div class="card-label">{label}</div>'
        f'<div class="card-value">{value}</div>'
        f"</div>"
    )


def _df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def _dict_to_df(d: dict) -> pd.DataFrame:
    return pd.DataFrame(list(d.items()), columns=["Field", "Value"])


def _is_logged_in() -> bool:
    return st.session_state["user_id"] is not None

# ═══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 🌐 Network Tools")
    st.markdown("**Dashboard**")
    st.divider()

    page = st.radio(
        "Navigation",
        [
            "🏠 Home",
            "🔢 Subnet Calculator",
            "📋 IP Address Planner",
            "🔧 VLAN Designer",
            "📡 Network Monitoring",
        ],
        label_visibility="collapsed",
    )

    st.divider()

    if _is_logged_in():
        st.success(f"👤 {st.session_state['username']}")
        if st.button("🚪 Logout", use_container_width=True, key="btn_logout"):
            st.session_state["user_id"] = None
            st.session_state["username"] = None
            st.rerun()
    else:
        st.info("🔒 Login to save results")

    st.divider()
    st.caption("v1.0 · Python + MySQL · Streamlit Cloud")

# ═══════════════════════════════════════════════════════════════════════════════
#  AUTH PANEL  (shown when not logged in)
# ═══════════════════════════════════════════════════════════════════════════════

def _render_auth_panel():
    st.markdown('<p class="section-title">👤 Account</p>', unsafe_allow_html=True)
    tab_login, tab_register = st.tabs(["Login", "Register"])

    # ── LOGIN ──────────────────────────────────────────────────────────────────
    with tab_login:
        with st.form("form_login", clear_on_submit=False):
            uname = st.text_input("Username", placeholder="your_username")
            pwd   = st.text_input("Password", type="password")
            submitted = st.form_submit_button("🔑 Login", use_container_width=True)

        if submitted:
            if uname and pwd:
                result = login_user(uname, pwd)
                if result["success"]:
                    st.session_state["user_id"]  = result["user_id"]
                    st.session_state["username"] = result["username"]
                    st.success(f"Welcome back, **{result['username']}**!")
                    time.sleep(0.8)
                    st.rerun()
                else:
                    st.error(result["error"])
            else:
                st.warning("Please enter username and password.")

    # ── REGISTER ───────────────────────────────────────────────────────────────
    with tab_register:
        with st.form("form_register", clear_on_submit=True):
            reg_user  = st.text_input("Username",       placeholder="choose_a_username")
            reg_email = st.text_input("Email",          placeholder="you@example.com")
            reg_pwd   = st.text_input("Password",       type="password", placeholder="min 6 chars")
            reg_pwd2  = st.text_input("Confirm Password", type="password")
            reg_sub   = st.form_submit_button("✅ Create Account", use_container_width=True)

        if reg_sub:
            if reg_pwd != reg_pwd2:
                st.error("Passwords do not match.")
            elif reg_user and reg_email and reg_pwd:
                result = register_user(reg_user, reg_email, reg_pwd)
                if result["success"]:
                    st.success("Account created! You can now log in.")
                else:
                    st.error(result["error"])
            else:
                st.warning("All fields are required.")


# ═══════════════════════════════════════════════════════════════════════════════
#  SAVED CALCULATIONS PANEL
# ═══════════════════════════════════════════════════════════════════════════════

def _render_saved_calculations():
    if not _is_logged_in():
        return

    with st.expander("📂 Your Saved Calculations", expanded=False):
        calcs = get_user_calculations(st.session_state["user_id"])
        if not calcs:
            st.info("No saved calculations yet. Use any tool and click 'Save to My Account'.")
            return

        for calc in calcs:
            col_info, col_del = st.columns([8, 1])
            with col_info:
                st.markdown(
                    f"**{calc['tool_name']}** · "
                    f"`{calc['created_at'].strftime('%Y-%m-%d %H:%M') if hasattr(calc['created_at'], 'strftime') else calc['created_at']}`"
                )
                with st.expander(f"View details – {calc['id']}", expanded=False):
                    st.json({"input": calc["input_json"], "result": calc["result_json"]})
            with col_del:
                if st.button("🗑️", key=f"del_{calc['id']}", help="Delete this record"):
                    res = delete_calculation(calc["id"], st.session_state["user_id"])
                    if res["success"]:
                        st.success("Deleted.")
                        st.rerun()
                    else:
                        st.error(res["error"])


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE: HOME
# ═══════════════════════════════════════════════════════════════════════════════

def page_home():
    st.markdown('<p class="section-title">🌐 Network Tools Dashboard</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-sub">Professional-grade network planning tools for engineers, students, and consultants.</p>',
        unsafe_allow_html=True,
    )

    if not _is_logged_in():
        _render_auth_panel()
        st.divider()

    _render_saved_calculations()

    st.divider()
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(_card("🔢 Subnet Calculator", "CIDR breakdowns instantly"), unsafe_allow_html=True)
    with col2:
        st.markdown(_card("📋 IP Address Planner", "VLSM for multiple depts"), unsafe_allow_html=True)
    with col3:
        st.markdown(_card("🔧 VLAN Designer", "Cisco config snippets"), unsafe_allow_html=True)
    with col4:
        st.markdown(_card("📡 Network Monitoring", "Simulated live stats"), unsafe_allow_html=True)

    st.divider()
    st.markdown("### 📖 How to Use")
    st.markdown(
        """
        1. **Register / Login** using the form above (or the Login tab) to save your work.
        2. Pick a tool from the **sidebar navigation**.
        3. Enter your inputs and click **Calculate / Generate**.
        4. Optionally **Save to My Account** or **Export CSV**.
        5. Access all saved results in the **Your Saved Calculations** expander on this page.
        """
    )
    st.info("🔗 Live demo · Deployed on Streamlit Cloud · Source on GitHub")


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE: SUBNET CALCULATOR
# ═══════════════════════════════════════════════════════════════════════════════

def page_subnet_calculator():
    st.markdown('<p class="section-title">🔢 Subnet Calculator</p>', unsafe_allow_html=True)
    st.markdown('<p class="section-sub">Enter an IP address and CIDR prefix to get complete subnet details.</p>', unsafe_allow_html=True)

    if not _is_logged_in():
        with st.expander("🔒 Login to save results", expanded=False):
            _render_auth_panel()

    with st.form("form_subnet"):
        col_ip, col_cidr = st.columns([3, 1])
        with col_ip:
            ip_input = st.text_input("IP Address", value="192.168.1.0", placeholder="e.g. 10.0.0.0")
        with col_cidr:
            cidr_input = st.number_input("CIDR Prefix", min_value=0, max_value=32, value=24, step=1)
        calc_btn = st.form_submit_button("⚡ Calculate Subnet", use_container_width=True)

    if calc_btn:
        try:
            result = calculate_subnet(ip_input.strip(), int(cidr_input))
            st.session_state["subnet_result"] = result
            st.session_state["subnet_input"]  = {"ip": ip_input.strip(), "cidr": int(cidr_input)}
        except ValueError as e:
            st.error(f"❌ {e}")
            st.session_state.pop("subnet_result", None)

    if "subnet_result" in st.session_state:
        r = st.session_state["subnet_result"]
        st.success("✅ Subnet calculated successfully!")
        st.divider()

        # Row 1
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(_card("Network Address", r["network_address"]), unsafe_allow_html=True)
            st.markdown(_card("Subnet Mask", r["subnet_mask"]), unsafe_allow_html=True)
        with c2:
            st.markdown(_card("Broadcast Address", r["broadcast"]), unsafe_allow_html=True)
            st.markdown(_card("Wildcard Mask", r["wildcard_mask"]), unsafe_allow_html=True)
        with c3:
            st.markdown(_card("CIDR Notation", r["cidr_notation"]), unsafe_allow_html=True)
            st.markdown(_card("IP Class", r["ip_class"]), unsafe_allow_html=True)

        # Row 2
        c4, c5, c6 = st.columns(3)
        with c4:
            st.markdown(_card("Usable Range Start", r["usable_range_start"]), unsafe_allow_html=True)
        with c5:
            st.markdown(_card("Usable Range End", r["usable_range_end"]), unsafe_allow_html=True)
        with c6:
            st.markdown(_card("Private Address?", "✅ Yes" if r["is_private"] else "❌ No"), unsafe_allow_html=True)

        # Row 3 – host counts
        c7, c8 = st.columns(2)
        with c7:
            st.markdown(_card("Total Addresses", f"{r['total_hosts']:,}"), unsafe_allow_html=True)
        with c8:
            st.markdown(_card("Usable Host Addresses", f"{r['usable_hosts']:,}"), unsafe_allow_html=True)

        st.divider()
        btn_col1, btn_col2 = st.columns(2)

        with btn_col1:
            df_result = _dict_to_df({k: str(v) for k, v in r.items()})
            st.download_button(
                "📥 Export CSV",
                data=_df_to_csv_bytes(df_result),
                file_name=f"subnet_{r['network_address']}.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_subnet",
            )
        with btn_col2:
            if _is_logged_in():
                if st.button("💾 Save to My Account", use_container_width=True, key="save_subnet"):
                    res = save_calculation(
                        st.session_state["user_id"],
                        "Subnet Calculator",
                        st.session_state["subnet_input"],
                        r,
                    )
                    if res["success"]:
                        st.success("Saved!")
                    else:
                        st.error(res["error"])
            else:
                st.info("Login to save results.")


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE: IP ADDRESS PLANNER (VLSM)
# ═══════════════════════════════════════════════════════════════════════════════

def page_ip_planner():
    st.markdown('<p class="section-title">📋 IP Address Planner (VLSM)</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-sub">Allocate subnets for multiple departments from a single address block.</p>',
        unsafe_allow_html=True,
    )

    if not _is_logged_in():
        with st.expander("🔒 Login to save results", expanded=False):
            _render_auth_panel()

    with st.form("form_vlsm"):
        col_b1, col_b2 = st.columns([3, 1])
        with col_b1:
            base_ip = st.text_input("Base Network IP", value="192.168.10.0", placeholder="e.g. 10.0.0.0")
        with col_b2:
            base_cidr = st.number_input("Base CIDR", min_value=8, max_value=30, value=24, step=1)

        st.markdown("#### Departments (up to 5)")
        depts = []
        for i in range(5):
            dc1, dc2 = st.columns([3, 1])
            with dc1:
                dname = st.text_input(f"Dept {i+1} Name", key=f"dname_{i}", placeholder=f"e.g. Sales" if i == 0 else "")
            with dc2:
                dhosts = st.number_input(f"Hosts Needed", min_value=1, max_value=4096, value=1, key=f"dhosts_{i}", step=1)
            if dname.strip():
                depts.append({"name": dname.strip(), "hosts_needed": int(dhosts)})

        plan_btn = st.form_submit_button("🗺️ Plan Subnets (VLSM)", use_container_width=True)

    if plan_btn:
        if not depts:
            st.warning("Enter at least one department name.")
        else:
            try:
                results = plan_subnets(base_ip.strip(), int(base_cidr), depts)
                st.session_state["vlsm_results"] = results
                st.session_state["vlsm_input"]   = {
                    "base_ip": base_ip.strip(),
                    "base_cidr": int(base_cidr),
                    "departments": depts,
                }
                st.success("✅ VLSM plan generated!")
            except ValueError as e:
                st.error(f"❌ {e}")
                st.session_state.pop("vlsm_results", None)

    if "vlsm_results" in st.session_state:
        df = pd.DataFrame(st.session_state["vlsm_results"])
        display_cols = [
            "name", "hosts_needed", "assigned_subnet",
            "subnet_mask", "usable_hosts", "range_start", "range_end", "status",
        ]
        existing_cols = [c for c in display_cols if c in df.columns]
        st.dataframe(df[existing_cols], use_container_width=True)

        # Config text
        config_lines = ["! VLSM Subnet Allocation\n"]
        for row in st.session_state["vlsm_results"]:
            if row["status"] == "✅ Assigned":
                config_lines.append(
                    f"! {row['name']}: {row['assigned_subnet']}  "
                    f"(mask {row['subnet_mask']}, hosts {row['usable_hosts']})"
                )
        st.code("\n".join(config_lines), language="text")

        st.divider()
        btn1, btn2 = st.columns(2)
        with btn1:
            st.download_button(
                "📥 Export CSV",
                data=_df_to_csv_bytes(df[existing_cols]),
                file_name="vlsm_plan.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_vlsm",
            )
        with btn2:
            if _is_logged_in():
                if st.button("💾 Save to My Account", use_container_width=True, key="save_vlsm"):
                    res = save_calculation(
                        st.session_state["user_id"],
                        "IP Address Planner",
                        st.session_state["vlsm_input"],
                        {"subnets": st.session_state["vlsm_results"]},
                    )
                    if res["success"]:
                        st.success("Saved!")
                    else:
                        st.error(res["error"])
            else:
                st.info("Login to save results.")


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE: VLAN DESIGNER
# ═══════════════════════════════════════════════════════════════════════════════

def page_vlan_designer():
    st.markdown('<p class="section-title">🔧 VLAN Designer</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-sub">Generate Cisco IOS-style VLAN configuration snippets.</p>',
        unsafe_allow_html=True,
    )

    if not _is_logged_in():
        with st.expander("🔒 Login to save results", expanded=False):
            _render_auth_panel()

    with st.form("form_vlan"):
        c1, c2 = st.columns(2)
        with c1:
            vlan_id   = st.number_input("VLAN ID", min_value=2, max_value=4094, value=10, step=1)
            vlan_name = st.text_input("VLAN Name", value="Management", placeholder="e.g. Sales-VLAN")
        with c2:
            port_count = st.number_input("Number of Access Ports", min_value=1, max_value=48, value=12, step=1)
            description = st.text_input("Description", value="Management network VLAN", placeholder="Optional")

        gen_btn = st.form_submit_button("⚙️ Generate VLAN Config", use_container_width=True)

    if gen_btn:
        try:
            result = design_vlan(int(vlan_id), vlan_name, description, int(port_count))
            st.session_state["vlan_result"] = result
            st.session_state["vlan_input"]  = {
                "vlan_id": int(vlan_id),
                "name": vlan_name,
                "description": description,
                "port_count": int(port_count),
            }
        except ValueError as e:
            st.error(f"❌ {e}")
            st.session_state.pop("vlan_result", None)

    if "vlan_result" in st.session_state:
        r = st.session_state["vlan_result"]
        st.success("✅ VLAN configuration generated!")
        st.divider()

        cv1, cv2, cv3 = st.columns(3)
        with cv1:
            st.markdown(_card("VLAN ID", str(r["vlan_id"])), unsafe_allow_html=True)
        with cv2:
            st.markdown(_card("VLAN Name", r["name"]), unsafe_allow_html=True)
        with cv3:
            st.markdown(_card("Access Ports", str(r["port_count"])), unsafe_allow_html=True)

        st.markdown(f"**Summary:** {r['summary']}")
        st.markdown("#### Cisco IOS Configuration")
        st.code(r["cisco_config"], language="cisco")

        st.divider()
        b1, b2 = st.columns(2)
        with b1:
            df_vlan = _dict_to_df({k: str(v) for k, v in r.items() if k != "cisco_config"})
            st.download_button(
                "📥 Export CSV",
                data=_df_to_csv_bytes(df_vlan),
                file_name=f"vlan_{r['vlan_id']}_config.csv",
                mime="text/csv",
                use_container_width=True,
                key="dl_vlan",
            )
        with b2:
            if _is_logged_in():
                if st.button("💾 Save to My Account", use_container_width=True, key="save_vlan"):
                    res = save_calculation(
                        st.session_state["user_id"],
                        "VLAN Designer",
                        st.session_state["vlan_input"],
                        {k: str(v) for k, v in r.items()},
                    )
                    if res["success"]:
                        st.success("Saved!")
                    else:
                        st.error(res["error"])
            else:
                st.info("Login to save results.")


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE: NETWORK MONITORING
# ═══════════════════════════════════════════════════════════════════════════════

def page_monitoring():
    st.markdown('<p class="section-title">📡 Network Monitoring Dashboard</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-sub">Simulated live device stats. Data refreshes on each interaction or with auto-refresh.</p>',
        unsafe_allow_html=True,
    )

    # Controls
    ctrl1, ctrl2, ctrl3 = st.columns([2, 2, 4])
    with ctrl1:
        if st.button("🔄 Refresh Stats", use_container_width=True, key="btn_refresh_mon"):
            st.session_state["refresh_counter"] += 1
    with ctrl2:
        auto = st.toggle("⏱ Auto-Refresh (5s)", value=st.session_state["auto_refresh"], key="tog_auto")
        st.session_state["auto_refresh"] = auto

    # Fetch data (re-fetches every render if auto-refresh)
    devices_df  = get_simulated_devices()
    traffic_df  = get_traffic_history()

    # ── Summary KPIs ─────────────────────────────────────────────────────────
    total    = len(devices_df)
    up_count = (devices_df["Status"] == "Up").sum()
    down_cnt = total - up_count
    avg_cpu  = devices_df[devices_df["Status"] == "Up"]["CPU_%"].mean()
    avg_bw   = devices_df[devices_df["Status"] == "Up"]["Bandwidth_Mbps"].mean()

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(_card("Total Devices", str(total)), unsafe_allow_html=True)
    with k2:
        st.markdown(_card("🟢 Online", str(up_count)), unsafe_allow_html=True)
    with k3:
        st.markdown(_card("🔴 Offline", str(down_cnt)), unsafe_allow_html=True)
    with k4:
        st.markdown(
            _card("Avg CPU (online)", f"{avg_cpu:.1f}%" if not pd.isna(avg_cpu) else "N/A"),
            unsafe_allow_html=True,
        )

    st.divider()

    # ── Device Table (styled) ─────────────────────────────────────────────────
    st.markdown("#### Device Status")

    def _color_status(val):
        if val == "Up":
            return "color: #69f0ae; font-weight: bold"
        return "color: #ff5252; font-weight: bold"

    def _color_cpu(val):
        try:
            v = float(val)
            if v > 80:
                return "color: #ff5252"
            if v > 60:
                return "color: #ffd740"
            return "color: #69f0ae"
        except Exception:
            return ""

    styled = (
        devices_df.style
        .applymap(_color_status, subset=["Status"])
        .applymap(_color_cpu,    subset=["CPU_%", "Memory_%"])
    )
    st.dataframe(styled, use_container_width=True, height=300)

    # ── Gauges ───────────────────────────────────────────────────────────────
    st.markdown("#### Live Averages")
    g1, g2, g3 = st.columns(3)

    def _gauge(title, value, max_val, unit, color):
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=value,
            title={"text": title, "font": {"color": "#e8eaf6"}},
            number={"suffix": unit, "font": {"color": "#e8eaf6"}},
            gauge={
                "axis":  {"range": [0, max_val], "tickcolor": "#8b95b0"},
                "bar":   {"color": color},
                "bgcolor": "#1e2130",
                "steps": [
                    {"range": [0,          max_val * 0.6], "color": "#1a1e2e"},
                    {"range": [max_val * 0.6, max_val * 0.8], "color": "#252a3a"},
                    {"range": [max_val * 0.8, max_val],    "color": "#2e3450"},
                ],
                "threshold": {
                    "line":  {"color": "#ff5252", "width": 3},
                    "thickness": 0.75,
                    "value": max_val * 0.85,
                },
            },
        ))
        fig.update_layout(
            paper_bgcolor="#0f1117",
            font_color="#e8eaf6",
            height=220,
            margin=dict(l=20, r=20, t=40, b=10),
        )
        return fig

    up_df = devices_df[devices_df["Status"] == "Up"]
    avg_mem = up_df["Memory_%"].mean()   if len(up_df) else 0
    avg_bw2 = up_df["Bandwidth_Mbps"].mean() if len(up_df) else 0

    with g1:
        st.plotly_chart(
            _gauge("Avg CPU", round(avg_cpu if not pd.isna(avg_cpu) else 0, 1), 100, "%", "#7986cb"),
            use_container_width=True, key="gauge_cpu",
        )
    with g2:
        st.plotly_chart(
            _gauge("Avg Memory", round(avg_mem if not pd.isna(avg_mem) else 0, 1), 100, "%", "#26c6da"),
            use_container_width=True, key="gauge_mem",
        )
    with g3:
        st.plotly_chart(
            _gauge("Avg Bandwidth", round(avg_bw2 if not pd.isna(avg_bw2) else 0, 1), 1000, " Mbps", "#66bb6a"),
            use_container_width=True, key="gauge_bw",
        )

    # ── Traffic Line Chart ───────────────────────────────────────────────────
    st.markdown("#### Traffic History (Last 45 Minutes)")
    fig_traffic = px.line(
        traffic_df,
        x="Timestamp",
        y=["Inbound_Mbps", "Outbound_Mbps"],
        markers=True,
        color_discrete_map={"Inbound_Mbps": "#7986cb", "Outbound_Mbps": "#66bb6a"},
        labels={"value": "Mbps", "variable": "Direction"},
        template="plotly_dark",
    )
    fig_traffic.update_layout(
        paper_bgcolor="#0f1117",
        plot_bgcolor="#13161f",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=320,
        margin=dict(l=10, r=10, t=30, b=10),
    )
    st.plotly_chart(fig_traffic, use_container_width=True, key="chart_traffic")

    # ── Export / Save ────────────────────────────────────────────────────────
    st.divider()
    ms1, ms2 = st.columns(2)
    with ms1:
        st.download_button(
            "📥 Export Device CSV",
            data=_df_to_csv_bytes(devices_df),
            file_name="network_snapshot.csv",
            mime="text/csv",
            use_container_width=True,
            key="dl_mon",
        )
    with ms2:
        if _is_logged_in():
            if st.button("💾 Save Snapshot", use_container_width=True, key="save_mon"):
                snapshot = devices_df.to_dict(orient="records")
                res = save_calculation(
                    st.session_state["user_id"],
                    "Network Monitoring",
                    {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S")},
                    {"devices": snapshot},
                )
                if res["success"]:
                    st.success("Snapshot saved!")
                else:
                    st.error(res["error"])
        else:
            st.info("Login to save snapshots.")

    # ── Auto-refresh logic ────────────────────────────────────────────────────
    if st.session_state["auto_refresh"]:
        time.sleep(5)
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
#  ROUTER
# ═══════════════════════════════════════════════════════════════════════════════

if   page == "🏠 Home":
    page_home()
elif page == "🔢 Subnet Calculator":
    page_subnet_calculator()
elif page == "📋 IP Address Planner":
    page_ip_planner()
elif page == "🔧 VLAN Designer":
    page_vlan_designer()
elif page == "📡 Network Monitoring":
    page_monitoring()
