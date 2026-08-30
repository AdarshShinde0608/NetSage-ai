"""
Rule: DHCP_CHECK
Detects common DHCP misconfiguration issues.
"""
import json
import sys
import ipaddress
import re


def check_dhcp_pool(pool_config: dict) -> list[dict]:
    """
    Args:
        pool_config: {
            "network": "192.168.10.0/24",
            "default_router": "192.168.10.1",
            "dns_server": "8.8.8.8",
            "excluded": ["192.168.10.1", "192.168.10.10"],  # or ranges
            "excluded_ranges": [["192.168.10.1", "192.168.10.254"]],
        }
    Returns:
        List of rule finding dicts
    """
    results = []

    network_str = pool_config.get("network", "")
    router = pool_config.get("default_router", "")
    excluded = pool_config.get("excluded", [])
    excluded_ranges = pool_config.get("excluded_ranges", [])

    # --- Check 1: Network must be defined ---
    if not network_str:
        results.append({
            "rule": "DHCP_POOL_MISSING",
            "status": "FAIL",
            "severity": "HIGH",
            "finding": "DHCP pool network not configured.",
            "details": {},
        })
        return results

    try:
        network = ipaddress.IPv4Network(network_str, strict=False)
    except ValueError as e:
        results.append({
            "rule": "DHCP_POOL_NETWORK",
            "status": "ERROR",
            "severity": "HIGH",
            "finding": f"Invalid DHCP network: {e}",
            "details": {},
        })
        return results

    # --- Check 2: Default router must be in pool network ---
    if router:
        try:
            gw = ipaddress.IPv4Address(router)
            if gw not in network:
                results.append({
                    "rule": "DHCP_GATEWAY_MISMATCH",
                    "status": "FAIL",
                    "severity": "HIGH",
                    "finding": (
                        f"DHCP default-router {router} is not in pool network {network}. "
                        f"Clients will receive unreachable gateway."
                    ),
                    "details": {
                        "pool_network": str(network),
                        "configured_router": router,
                    },
                })
            else:
                results.append({
                    "rule": "DHCP_GATEWAY_MISMATCH",
                    "status": "PASS",
                    "severity": "NONE",
                    "finding": f"Default router {router} is valid for pool {network}.",
                    "details": {},
                })
        except ValueError:
            pass

    # --- Check 3: Check if all addresses excluded (nothing left to assign) ---
    total_hosts = list(network.hosts())
    excluded_ips = set()
    for ip in excluded:
        try:
            excluded_ips.add(ipaddress.IPv4Address(ip))
        except ValueError:
            pass
    for rng in excluded_ranges:
        if len(rng) == 2:
            try:
                start = ipaddress.IPv4Address(rng[0])
                end = ipaddress.IPv4Address(rng[1])
                curr = start
                while curr <= end:
                    excluded_ips.add(curr)
                    curr = ipaddress.IPv4Address(int(curr) + 1)
            except ValueError:
                pass

    available = [h for h in total_hosts if h not in excluded_ips]
    if len(available) == 0:
        results.append({
            "rule": "DHCP_NO_ADDRESSES",
            "status": "FAIL",
            "severity": "HIGH",
            "finding": (
                f"All addresses in pool {network} are excluded. "
                f"No IPs available for DHCP assignment."
            ),
            "details": {
                "total_hosts": len(total_hosts),
                "excluded_count": len(excluded_ips),
                "available": 0,
            },
        })
    elif len(available) < 5:
        results.append({
            "rule": "DHCP_LOW_ADDRESSES",
            "status": "WARN",
            "severity": "MEDIUM",
            "finding": f"Only {len(available)} IP(s) available in DHCP pool.",
            "details": {"available_count": len(available)},
        })

    if not results:
        results.append({
            "rule": "DHCP_CHECK",
            "status": "PASS",
            "severity": "NONE",
            "finding": f"DHCP pool {network} appears correctly configured.",
            "details": {},
        })

    return results


def parse_dhcp_from_show(show_text: str) -> dict:
    """Parse 'show ip dhcp pool' and 'show ip dhcp excluded-address' output."""
    config = {}
    for line in show_text.splitlines():
        net_m = re.search(r"Network[:\s]+([\d.]+)[/\s]+([\d.]+)", line)
        gw_m = re.search(r"[Dd]efault[-\s][Rr]outer[:\s]+([\d.]+)", line)
        excl_m = re.search(r"([\d.]+)\s+-\s+([\d.]+)", line)
        if net_m:
            config["network"] = f"{net_m.group(1)}/{net_m.group(2)}"
        if gw_m:
            config["default_router"] = gw_m.group(1)
        if excl_m:
            ranges = config.get("excluded_ranges", [])
            ranges.append([excl_m.group(1), excl_m.group(2)])
            config["excluded_ranges"] = ranges
    return config


if __name__ == "__main__":
    data = json.load(sys.stdin)
    pool = data.get("pool_config", {})
    if not pool and "show_output" in data:
        pool = parse_dhcp_from_show(data["show_output"])
    results = check_dhcp_pool(pool)
    print(json.dumps(results, indent=2))
