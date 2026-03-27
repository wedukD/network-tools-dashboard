"""
utils/monitoring.py
-------------------
Generates simulated (fake) network device stats and traffic history.
No real network calls are made – data is randomised each refresh
to mimic a live monitoring dashboard for demo purposes.
"""

import random
import pandas as pd
from datetime import datetime, timedelta


# ─────────────────────────────────────────────
#  Simulated Device Table
# ─────────────────────────────────────────────

_DEVICES = [
    {"Device": "Core-Switch-01",   "IP": "10.0.0.1",   "Role": "Core Switch"},
    {"Device": "Core-Switch-02",   "IP": "10.0.0.2",   "Role": "Core Switch"},
    {"Device": "Distribution-SW1", "IP": "10.0.1.1",   "Role": "Distribution"},
    {"Device": "Distribution-SW2", "IP": "10.0.1.2",   "Role": "Distribution"},
    {"Device": "Access-SW-Floor1", "IP": "10.0.2.1",   "Role": "Access Switch"},
    {"Device": "Firewall-FW01",    "IP": "192.168.0.1","Role": "Firewall"},
    {"Device": "Router-WAN-01",    "IP": "172.16.0.1", "Role": "WAN Router"},
    {"Device": "AP-Controller",    "IP": "10.0.3.1",   "Role": "Wireless Controller"},
]


def get_simulated_devices() -> pd.DataFrame:
    """
    Return a DataFrame of 8 network devices with randomised live stats.

    Columns
    -------
    Device, IP, Role, Status, CPU_%, Memory_%, Bandwidth_Mbps, Uptime
    """
    rows = []
    for dev in _DEVICES:
        # Weight towards Up (85 % chance)
        status = "Up" if random.random() < 0.85 else "Down"

        if status == "Up":
            cpu   = round(random.uniform(5.0,  95.0), 1)
            mem   = round(random.uniform(20.0, 90.0), 1)
            bw    = round(random.uniform(1.0, 1000.0), 1)
            days  = random.randint(1, 365)
            hours = random.randint(0, 23)
            uptime = f"{days}d {hours}h"
        else:
            cpu    = 0.0
            mem    = 0.0
            bw     = 0.0
            uptime = "N/A"

        rows.append({
            "Device":          dev["Device"],
            "IP":              dev["IP"],
            "Role":            dev["Role"],
            "Status":          status,
            "CPU_%":           cpu,
            "Memory_%":        mem,
            "Bandwidth_Mbps":  bw,
            "Uptime":          uptime,
        })

    return pd.DataFrame(rows)


# ─────────────────────────────────────────────
#  Traffic History (for Plotly line chart)
# ─────────────────────────────────────────────

def get_traffic_history() -> pd.DataFrame:
    """
    Return a DataFrame of 10 time-series data points for a traffic chart.

    Columns
    -------
    Timestamp, Inbound_Mbps, Outbound_Mbps, Utilisation_%
    """
    now = datetime.now()
    rows = []

    inbound  = random.uniform(100, 400)
    outbound = random.uniform(80,  350)

    for i in range(10):
        ts = now - timedelta(minutes=(9 - i) * 5)  # 5-min intervals, oldest first

        # Random walk to simulate realistic traffic
        inbound  = max(10, inbound  + random.uniform(-40, 40))
        outbound = max(10, outbound + random.uniform(-30, 30))
        util     = round(min(100, (inbound + outbound) / 20), 1)

        rows.append({
            "Timestamp":       ts.strftime("%H:%M"),
            "Inbound_Mbps":    round(inbound,  1),
            "Outbound_Mbps":   round(outbound, 1),
            "Utilisation_%":   util,
        })

    return pd.DataFrame(rows)
