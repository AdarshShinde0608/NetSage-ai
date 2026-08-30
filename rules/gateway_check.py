"""
Rule: GATEWAY_CHECK
Detects when a configured default gateway is outside the host's subnet.
"""
import json
import sys
import ipaddress
import re


def check_gateway(host_ip: str, subnet_mask: str, gateway: str) -> dict:
    """
    Args:
        host_ip: e.g. "192.168.10.20"
        subnet_mask: e.g. "255.255.255.0"
        gateway: e.g. "192.168.20.1"
    Returns:
        Standardized rule finding dict matching NetSage contract
    """
    try:
        network = ipaddress.IPv4Network(f"{host_ip}/{subnet_mask}", strict=False)
        gw_addr = ipaddress.IPv4Address(gateway)
    except ValueError as e:
        return {
            "rule_id": "GATEWAY_CHECK",
            "rule": "GATEWAY_CHECK",
            "category": "Gateway",
            "status": "ERROR",
            "severity": "MEDIUM",
            "confidence": 0.5,
            "evidence": [f"Invalid IP/mask/gateway format: {e}"],
            "recommendation": "Verify host IP, mask, and gateway syntax.",
            "finding": f"Invalid IP/mask/gateway format: {e}",
            "details": {},
        }

    if gw_addr not in network:
        ev = f"Configured default gateway {gateway} is not within host local subnet {network}"
        return {
            "rule_id": "GATEWAY_MISMATCH",
            "rule": "GATEWAY_CHECK",
            "category": "Gateway",
            "status": "FAIL",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": [ev],
            "recommendation": f"Set default gateway on host {host_ip} to a valid IP within subnet {network}.",
            "finding": (
                f"Gateway {gateway} is outside host subnet {network}. "
                f"Host {host_ip}/{subnet_mask} cannot reach gateway."
            ),
            "details": {
                "host_ip": host_ip,
                "subnet_mask": subnet_mask,
                "host_network": str(network),
                "configured_gateway": gateway,
                "gateway_in_subnet": False,
            },
        }

    return {
        "rule_id": "GATEWAY_CHECK",
        "rule": "GATEWAY_CHECK",
        "category": "Gateway",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": [f"Default gateway {gateway} is directly reachable within subnet {network}"],
        "recommendation": "Default gateway configuration is valid.",
        "finding": f"Gateway {gateway} is correctly within host subnet {network}.",
        "details": {
            "host_network": str(network),
            "configured_gateway": gateway,
            "gateway_in_subnet": True,
        },
    }


def parse_gateway_from_show(show_text: str) -> dict:
    """Extract IP, mask, and gateway from show output."""
    result = {}
    for line in show_text.splitlines():
        ip_m = re.search(r"IP[=:\s]+([\d.]+)", line)
        mask_m = re.search(r"Mask[=:\s]+([\d.]+)", line)
        gw_m = re.search(r"GW[=:\s]+([\d.]+)", line)
        if ip_m:
            result["ip"] = ip_m.group(1)
        if mask_m:
            result["mask"] = mask_m.group(1)
        if gw_m:
            result["gateway"] = gw_m.group(1)
    return result


if __name__ == "__main__":
    data = json.load(sys.stdin)
    host_ip = data.get("host_ip", "")
    mask = data.get("subnet_mask", "255.255.255.0")
    gateway = data.get("gateway", "")
    if not host_ip and "show_output" in data:
        parsed = parse_gateway_from_show(data["show_output"])
        host_ip = parsed.get("ip", "")
        mask = parsed.get("mask", mask)
        gateway = parsed.get("gateway", gateway)
    result = check_gateway(host_ip, mask, gateway)
    print(json.dumps(result, indent=2))
