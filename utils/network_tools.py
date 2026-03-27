"""
utils/network_tools.py
----------------------
Pure Python network calculation functions.
Uses the built-in `ipaddress` module – no extra install needed.

Functions
---------
calculate_subnet   – basic subnet info from IP + CIDR
plan_subnets       – VLSM allocation for multiple departments
design_vlan        – VLAN config snippet generator
"""

import ipaddress
from typing import Any


# ─────────────────────────────────────────────
#  Subnet Calculator
# ─────────────────────────────────────────────

def calculate_subnet(ip_str: str, cidr: int) -> dict:
    """
    Calculate subnet details for a given IP address and CIDR prefix.

    Parameters
    ----------
    ip_str : str
        Any host or network address, e.g. "192.168.1.0" or "10.0.5.23"
    cidr : int
        Prefix length 0–32 (IPv4)

    Returns
    -------
    dict with keys:
        network_address, broadcast, usable_range_start, usable_range_end,
        total_hosts, usable_hosts, subnet_mask, wildcard_mask,
        cidr_notation, ip_class, is_private

    Raises
    ------
    ValueError if IP or CIDR is invalid (caught by callers).
    """
    if not (0 <= cidr <= 32):
        raise ValueError(f"CIDR must be 0–32, got {cidr}.")

    try:
        # strict=False: accept host bits set (e.g. 192.168.1.23/24 → 192.168.1.0/24)
        network = ipaddress.IPv4Network(f"{ip_str}/{cidr}", strict=False)
    except ValueError as e:
        raise ValueError(f"Invalid IP address '{ip_str}': {e}") from e

    hosts = list(network.hosts())
    usable_hosts = len(hosts)
    total_hosts = network.num_addresses

    usable_start = str(hosts[0])  if hosts else str(network.network_address)
    usable_end   = str(hosts[-1]) if hosts else str(network.network_address)

    # Determine IP class (classful, informational only)
    first_octet = int(str(network.network_address).split(".")[0])
    if first_octet < 128:
        ip_class = "A"
    elif first_octet < 192:
        ip_class = "B"
    elif first_octet < 224:
        ip_class = "C"
    elif first_octet < 240:
        ip_class = "D (Multicast)"
    else:
        ip_class = "E (Reserved)"

    return {
        "network_address":    str(network.network_address),
        "broadcast":          str(network.broadcast_address),
        "usable_range_start": usable_start,
        "usable_range_end":   usable_end,
        "total_hosts":        total_hosts,
        "usable_hosts":       usable_hosts,
        "subnet_mask":        str(network.netmask),
        "wildcard_mask":      str(network.hostmask),
        "cidr_notation":      str(network),
        "ip_class":           ip_class,
        "is_private":         network.is_private,
    }


# ─────────────────────────────────────────────
#  VLSM IP Address Planner
# ─────────────────────────────────────────────

def plan_subnets(base_ip: str, base_cidr: int, departments: list) -> list:
    """
    Allocate subnets using Variable Length Subnet Masking (VLSM).

    Departments are sorted largest-first so that the biggest blocks are
    allocated from the start of the address space.  Each department gets
    the smallest subnet that satisfies its hosts_needed count.

    Parameters
    ----------
    base_ip : str
        Starting network address, e.g. "192.168.10.0"
    base_cidr : int
        Prefix of the supernet, e.g. 24
    departments : list[dict]
        Each dict must have "name" (str) and "hosts_needed" (int).
        Example: [{"name": "Sales", "hosts_needed": 50}]

    Returns
    -------
    list[dict] – one entry per department:
        name, hosts_needed, assigned_subnet (CIDR str),
        subnet_mask, usable_hosts, range_start, range_end,
        network_address, broadcast, status

    Raises ValueError on invalid inputs.
    """
    if not departments:
        raise ValueError("At least one department is required.")

    try:
        base_net = ipaddress.IPv4Network(f"{base_ip}/{base_cidr}", strict=False)
    except ValueError as e:
        raise ValueError(f"Invalid base network: {e}") from e

    # Validate department entries
    for d in departments:
        if not d.get("name", "").strip():
            raise ValueError("Every department must have a name.")
        if not isinstance(d.get("hosts_needed"), int) or d["hosts_needed"] < 1:
            raise ValueError(f"hosts_needed must be a positive integer (dept: {d.get('name')}).")

    # Sort largest → smallest so big blocks are carved out first
    sorted_depts = sorted(departments, key=lambda x: x["hosts_needed"], reverse=True)

    results: list[dict[str, Any]] = []
    current_network = base_net

    for dept in sorted_depts:
        hosts_needed = dept["hosts_needed"]

        # Find the smallest prefix that provides enough host addresses
        # usable hosts = 2^(32-prefix) - 2  (subtract network + broadcast)
        required_prefix = 32
        for prefix in range(32, -1, -1):
            if (2 ** (32 - prefix) - 2) >= hosts_needed:
                required_prefix = prefix
            else:
                break

        # Ensure the chosen prefix is not smaller than the base prefix
        if required_prefix < base_cidr:
            results.append({
                "name":             dept["name"],
                "hosts_needed":     hosts_needed,
                "assigned_subnet":  "N/A",
                "subnet_mask":      "N/A",
                "usable_hosts":     0,
                "range_start":      "N/A",
                "range_end":        "N/A",
                "network_address":  "N/A",
                "broadcast":        "N/A",
                "status":           "❌ Exceeds base network size",
            })
            continue

        # Walk forward to find the next aligned subnet of the required size
        assigned = None
        candidate_addr = int(current_network.network_address)

        for _ in range(65536):  # safety cap
            try:
                candidate = ipaddress.IPv4Network(
                    f"{ipaddress.IPv4Address(candidate_addr)}/{required_prefix}",
                    strict=True,
                )
            except ValueError:
                # Not on a boundary – align to next block
                block_size = 2 ** (32 - required_prefix)
                candidate_addr = (candidate_addr // block_size + 1) * block_size
                continue

            # Must be within the base supernet
            if not base_net.supernet_of(candidate):
                break

            assigned = candidate
            break

        if assigned is None:
            results.append({
                "name":             dept["name"],
                "hosts_needed":     hosts_needed,
                "assigned_subnet":  "N/A",
                "subnet_mask":      "N/A",
                "usable_hosts":     0,
                "range_start":      "N/A",
                "range_end":        "N/A",
                "network_address":  "N/A",
                "broadcast":        "N/A",
                "status":           "❌ No space left in base network",
            })
            continue

        hosts_list = list(assigned.hosts())
        results.append({
            "name":             dept["name"],
            "hosts_needed":     hosts_needed,
            "assigned_subnet":  str(assigned),
            "subnet_mask":      str(assigned.netmask),
            "usable_hosts":     len(hosts_list),
            "range_start":      str(hosts_list[0])  if hosts_list else str(assigned.network_address),
            "range_end":        str(hosts_list[-1]) if hosts_list else str(assigned.broadcast_address),
            "network_address":  str(assigned.network_address),
            "broadcast":        str(assigned.broadcast_address),
            "status":           "✅ Assigned",
        })

        # Advance pointer to right after this subnet
        next_addr = int(assigned.broadcast_address) + 1
        if next_addr > int(base_net.broadcast_address):
            break
        current_network = ipaddress.IPv4Network(
            f"{ipaddress.IPv4Address(next_addr)}/{base_cidr}", strict=False
        )

    # Re-sort output to match original department order
    name_order = [d["name"] for d in departments]
    results.sort(key=lambda r: name_order.index(r["name"]) if r["name"] in name_order else 999)
    return results


# ─────────────────────────────────────────────
#  VLAN Designer
# ─────────────────────────────────────────────

def design_vlan(vlan_id: int, name: str, description: str, port_count: int) -> dict:
    """
    Generate VLAN metadata and a Cisco IOS-style configuration snippet.

    Parameters
    ----------
    vlan_id     : int   – VLAN identifier (1–4094)
    name        : str   – Human-readable VLAN name (alphanumeric + hyphens)
    description : str   – Brief description
    port_count  : int   – Number of access ports to assign (1–48)

    Returns
    -------
    dict with keys:
        vlan_id, name, description, port_count,
        cisco_config (str), summary (str)

    Raises ValueError on invalid inputs.
    """
    # ── Validation ──────────────────────────────────────────────────────────
    if not isinstance(vlan_id, int) or not (1 <= vlan_id <= 4094):
        raise ValueError("VLAN ID must be an integer between 1 and 4094.")
    if vlan_id == 1:
        raise ValueError(
            "VLAN 1 is the default native VLAN and should not be used for user traffic."
        )
    if not name or not name.strip():
        raise ValueError("VLAN name cannot be empty.")
    if len(name.strip()) > 32:
        raise ValueError("VLAN name must be 32 characters or fewer (Cisco IOS limit).")
    if not isinstance(port_count, int) or not (1 <= port_count <= 48):
        raise ValueError("Port count must be between 1 and 48.")

    vlan_name = name.strip().replace(" ", "-")

    # ── Port range string (e.g. FastEthernet0/1 - 0/12) ───────────────────
    # Distribute ports across two 24-port linecards for realism
    if port_count <= 24:
        port_range_str = f"FastEthernet0/1 - 0/{port_count}"
    else:
        first_card  = 24
        second_card = port_count - 24
        port_range_str = f"FastEthernet0/1 - 0/24 , FastEthernet1/1 - 1/{second_card}"

    # ── Cisco IOS config snippet ────────────────────────────────────────────
    cisco_config = f"""\
! ── VLAN Database ───────────────────────────────────────────
vlan {vlan_id}
 name {vlan_name}
!
! ── Assign Access Ports ─────────────────────────────────────
interface range {port_range_str}
 switchport mode access
 switchport access vlan {vlan_id}
 spanning-tree portfast
 no shutdown
!
! ── Optional: SVI (Layer 3 interface) ───────────────────────
interface Vlan{vlan_id}
 description {description.strip() or vlan_name}
 no shutdown
!\
"""

    summary = (
        f"VLAN {vlan_id} ({vlan_name}) configured with {port_count} access port(s). "
        f"Description: {description.strip() or 'N/A'}."
    )

    return {
        "vlan_id":     vlan_id,
        "name":        vlan_name,
        "description": description.strip(),
        "port_count":  port_count,
        "cisco_config": cisco_config,
        "summary":     summary,
    }
