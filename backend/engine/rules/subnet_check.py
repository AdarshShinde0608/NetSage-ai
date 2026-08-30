"""
Rule: SUBNET_MASK
Validates whether an IP address has the expected subnet mask.
"""
import json
import sys
import ipaddress
import re


def check_subnet(ip: str, mask: str, expected_mask: str) -> dict:
    """
    Args:
        ip: e.g. "192.168.10.20"
        mask: actual mask e.g. "255.255.0.0"
        expected_mask: expected e.g. "255.255.255.0"
    Returns:
        Standardized rule finding dict matching NetSage contract
    """
    try:
        actual_prefix = ipaddress.IPv4Network(f"0.0.0.0/{mask}", strict=False).prefixlen
        expected_prefix = ipaddress.IPv4Network(f"0.0.0.0/{expected_mask}", strict=False).prefixlen
    except ValueError as e:
        return {
            "rule_id": "SUBNET_MASK",
            "rule": "SUBNET_MASK",
            "category": "IP",
            "status": "ERROR",
            "severity": "MEDIUM",
            "confidence": 0.5,
            "evidence": [f"Invalid mask format: {e}"],
            "recommendation": "Check IP and subnet mask formatting.",
            "finding": f"Invalid mask format: {e}",
            "details": {},
        }

    if actual_prefix != expected_prefix:
        ev = f"Host {ip} configured with /{actual_prefix} ({mask}) instead of /{expected_prefix} ({expected_mask})"
        return {
            "rule_id": "WRONG_SUBNET_MASK",
            "rule": "SUBNET_MASK",
            "category": "IP",
            "status": "FAIL",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": [ev],
            "recommendation": f"Reconfigure subnet mask on {ip} to {expected_mask} (/{expected_prefix}).",
            "finding": (
                f"Incorrect subnet mask on {ip}: "
                f"configured /{actual_prefix} ({mask}), "
                f"expected /{expected_prefix} ({expected_mask})"
            ),
            "details": {
                "ip": ip,
                "actual_mask": mask,
                "actual_prefix": actual_prefix,
                "expected_mask": expected_mask,
                "expected_prefix": expected_prefix,
            },
        }

    return {
        "rule_id": "SUBNET_MASK",
        "rule": "SUBNET_MASK",
        "category": "IP",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": [f"Subnet mask /{actual_prefix} matches expected /{expected_prefix} for {ip}"],
        "recommendation": "Subnet configuration is valid.",
        "finding": f"Subnet mask /{actual_prefix} is correct for {ip}.",
        "details": {},
    }


def parse_subnet_from_show(show_text: str) -> dict:
    """
    Try to extract IP/mask from show output.
    Looks for patterns like 'PC Config: IP=x.x.x.x Mask=y.y.y.y'
    """
    result = {}
    for line in show_text.splitlines():
        ip_match = re.search(r"IP[=:\s]+([\d.]+)", line)
        mask_match = re.search(r"Mask[=:\s]+([\d.]+)", line)
        if ip_match:
            result["ip"] = ip_match.group(1)
        if mask_match:
            result["mask"] = mask_match.group(1)
    return result


if __name__ == "__main__":
    data = json.load(sys.stdin)
    ip = data.get("ip", "")
    mask = data.get("mask", "")
    expected = data.get("expected_mask", "255.255.255.0")
    if not ip and "show_output" in data:
        parsed = parse_subnet_from_show(data["show_output"])
        ip = parsed.get("ip", "")
        mask = parsed.get("mask", mask)
    result = check_subnet(ip, mask, expected)
    print(json.dumps(result, indent=2))
