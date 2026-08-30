"""
Rule: DUPLICATE_IP
Detects when multiple devices share the same IP address.
Input: List of {"device": str, "ip": str} objects
"""
import json
import sys
from collections import defaultdict


def check_duplicate_ip(devices: list[dict]) -> dict:
    """
    Args:
        devices: [{"device": "PC1", "ip": "192.168.1.10"}, ...]
    Returns:
        Standardized rule finding dict matching NetSage contract
    """
    ip_map = defaultdict(list)
    for entry in devices:
        ip = entry.get("ip", "").strip()
        device = entry.get("device", "unknown").strip()
        if ip and ip.lower() != "unassigned":
            ip_map[ip].append(device)

    duplicates = {ip: devs for ip, devs in ip_map.items() if len(devs) > 1}

    if duplicates:
        details = []
        evidence = []
        for ip, devs in duplicates.items():
            ev_str = f"IP {ip} is configured on multiple devices: {', '.join(devs)}"
            details.append(f"{ip} used by: {', '.join(devs)}")
            evidence.append(ev_str)
        return {
            "rule_id": "DUPLICATE_IP",
            "rule": "DUPLICATE_IP",
            "category": "IP",
            "status": "FAIL",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": evidence,
            "recommendation": "Reassign unique host IP addresses to conflicting devices.",
            "finding": f"Duplicate IP addresses detected: {'; '.join(details)}",
            "details": duplicates,
        }

    return {
        "rule_id": "DUPLICATE_IP",
        "rule": "DUPLICATE_IP",
        "category": "IP",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": ["All assigned host IP addresses are unique across devices"],
        "recommendation": "Maintain unique IP allocations.",
        "finding": "No duplicate IP addresses found.",
        "details": {},
    }


def parse_show_output(show_text: str) -> list[dict]:
    """
    Parse text like 'Device IPs: PC1=192.168.1.10 PC2=192.168.1.10'
    or 'show ip interface brief' style output.
    Returns list of {device, ip} dicts.
    """
    devices = []
    lines = show_text.strip().splitlines()
    for line in lines:
        line = line.strip()
        # Pattern: DeviceName=IP or DeviceName: IP
        if "=" in line:
            parts = line.split()
            for part in parts:
                if "=" in part:
                    name, _, ip = part.partition("=")
                    if name and ip:
                        devices.append({"device": name, "ip": ip})
        elif ":" in line and ("pc" in line.lower() or "device" in line.lower()):
            parts = line.split(":")
            if len(parts) >= 2:
                name = parts[0].strip()
                ip = parts[1].strip().split()[0]
                if ip and "." in ip:
                    devices.append({"device": name, "ip": ip})
        # Pattern: show ip interface brief line
        elif len(line.split()) >= 5:
            parts = line.split()
            if len(parts[0]) > 2 and "." in (parts[1] if len(parts) > 1 else "") and parts[1] != "unassigned":
                devices.append({"device": parts[0], "ip": parts[1]})
    return devices


if __name__ == "__main__":
    data = json.load(sys.stdin)
    devices = data.get("devices", [])
    if not devices and "show_output" in data:
        devices = parse_show_output(data["show_output"])
    result = check_duplicate_ip(devices)
    print(json.dumps(result, indent=2))
