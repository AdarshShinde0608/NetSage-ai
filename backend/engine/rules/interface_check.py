"""
Rule: INTERFACE_CHECK
Parses 'show ip interface brief' output to detect administratively down
or line-protocol-down interfaces.
"""
import json
import sys
import re


def check_interfaces(show_output: str, critical_interfaces: list[str] = None) -> dict:
    """
    Args:
        show_output: text from 'show ip interface brief'
        critical_interfaces: optional list of interface names that must be UP
    Returns:
        Standardized rule finding dict matching NetSage contract
    """
    down_interfaces = []
    parsed = []

    for line in show_output.strip().splitlines():
        line = line.strip()
        # Skip header lines
        if not line or line.lower().startswith("interface") or line.startswith("---") or line.startswith("==="):
            continue

        parts = line.split()
        if len(parts) < 5:
            continue

        iface = parts[0]
        ip = parts[1] if len(parts) > 1 else "unassigned"
        status = parts[4] if len(parts) > 4 else ""
        protocol = parts[5] if len(parts) > 5 else ""

        entry = {
            "interface": iface,
            "ip": ip,
            "status": status,
            "protocol": protocol,
        }
        parsed.append(entry)

        is_admin_down = "administratively" in line.lower()
        is_down = status.lower() == "down" or protocol.lower() == "down"

        if is_admin_down or is_down:
            reason = "administratively down" if is_admin_down else "line protocol down"
            down_interfaces.append({"interface": iface, "reason": reason, "ip": ip})

    # Check critical interfaces specifically
    if critical_interfaces:
        for crit in critical_interfaces:
            found = any(p["interface"] == crit for p in parsed)
            if not found:
                down_interfaces.append({
                    "interface": crit,
                    "reason": "not found in show output",
                    "ip": "unknown",
                })

    if down_interfaces:
        findings = [f"{d['interface']} is {d['reason']}" for d in down_interfaces]
        evidence = [f"{d['interface']} ({d['ip']}): {d['reason']}" for d in down_interfaces]
        admin_shut = any("administratively" in d['reason'] for d in down_interfaces)
        rec = "Issue 'no shutdown' under the interface configuration." if admin_shut else "Check physical cabling, duplex/speed, and remote interface state."
        
        return {
            "rule_id": "INTERFACE_DOWN",
            "rule": "INTERFACE_CHECK",
            "category": "Interface",
            "status": "FAIL",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": evidence,
            "recommendation": rec,
            "finding": f"Down interface(s) detected: {', '.join(findings)}",
            "details": {
                "down_interfaces": down_interfaces,
                "all_interfaces": parsed,
            },
        }

    return {
        "rule_id": "INTERFACE_CHECK",
        "rule": "INTERFACE_CHECK",
        "category": "Interface",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": ["All parsed interfaces are operational (Status: up, Protocol: up)"],
        "recommendation": "Interface states are normal.",
        "finding": "All interfaces are up.",
        "details": {"all_interfaces": parsed},
    }


if __name__ == "__main__":
    data = json.load(sys.stdin)
    show = data.get("show_output", "")
    critical = data.get("critical_interfaces", [])
    result = check_interfaces(show, critical)
    print(json.dumps(result, indent=2))
