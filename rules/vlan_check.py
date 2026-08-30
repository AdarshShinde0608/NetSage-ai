"""
Rule: VLAN_CHECK
Detects missing VLANs and incorrect access/trunk VLAN configurations.
"""
import json
import sys
import re


def parse_vlan_brief(show_text: str) -> dict:
    """
    Parse 'show vlan brief' output.
    Returns {vlan_id: {"name": str, "status": str, "ports": [str]}}
    """
    vlans = {}
    for line in show_text.strip().splitlines():
        line = line.strip()
        if not line or line.lower().startswith("vlan") or "----" in line:
            continue
        parts = line.split()
        if parts and parts[0].isdigit():
            vlan_id = int(parts[0])
            name = parts[1] if len(parts) > 1 else ""
            status = parts[2] if len(parts) > 2 else "unknown"
            ports = parts[3:] if len(parts) > 3 else []
            ports = [p.rstrip(",") for p in ports]
            vlans[vlan_id] = {"name": name, "status": status, "ports": ports}
    return vlans


def check_vlans(show_output: str, required_vlans: list[int]) -> dict:
    """
    Args:
        show_output: text from 'show vlan brief'
        required_vlans: VLANs that must exist e.g. [10, 20, 30]
    Returns:
        Standardized rule finding dict matching NetSage contract
    """
    existing_vlans = parse_vlan_brief(show_output)
    missing = [v for v in required_vlans if v not in existing_vlans]
    inactive = [
        v for v in required_vlans
        if v in existing_vlans and existing_vlans[v]["status"] != "active"
    ]

    if missing or inactive:
        findings = []
        evidence = []
        if missing:
            findings.append(f"Missing VLANs: {missing}")
            evidence.append(f"VLAN(s) {missing} are absent from the active VLAN database")
        if inactive:
            findings.append(f"Inactive VLANs: {inactive}")
            evidence.append(f"VLAN(s) {inactive} are configured but currently inactive")
            
        severity = "HIGH" if missing else "MEDIUM"
        return {
            "rule_id": "MISSING_VLAN" if missing else "INACTIVE_VLAN",
            "rule": "VLAN_CHECK",
            "category": "VLAN",
            "status": "FAIL",
            "severity": severity,
            "confidence": 1.0,
            "evidence": evidence,
            "recommendation": f"Create and activate VLAN(s) {missing if missing else inactive} on switch.",
            "finding": "; ".join(findings),
            "details": {
                "required_vlans": required_vlans,
                "existing_vlans": list(existing_vlans.keys()),
                "missing_vlans": missing,
                "inactive_vlans": inactive,
            },
        }

    return {
        "rule_id": "VLAN_CHECK",
        "rule": "VLAN_CHECK",
        "category": "VLAN",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": [f"All required VLANs ({required_vlans}) exist and are active in show vlan brief"],
        "recommendation": "VLAN database configuration is valid.",
        "finding": f"All required VLANs ({required_vlans}) exist and are active.",
        "details": {
            "required_vlans": required_vlans,
            "existing_vlans": list(existing_vlans.keys()),
        },
    }


def check_trunk_vlans(show_trunk_output: str, required_vlans: list[int]) -> dict:
    """
    Check if required VLANs are in the trunk allowed list.
    """
    allowed_vlans = set()
    for line in show_trunk_output.splitlines():
        if "vlans allowed" in line.lower() or re.search(r"\d+-\d+|\d+", line):
            for part in re.split(r"[,\s]+", line):
                if "-" in part:
                    try:
                        start, end = part.split("-")
                        allowed_vlans.update(range(int(start), int(end) + 1))
                    except ValueError:
                        pass
                elif part.isdigit():
                    allowed_vlans.add(int(part))

    missing_from_trunk = [v for v in required_vlans if v not in allowed_vlans]

    if missing_from_trunk:
        return {
            "rule_id": "TRUNK_VLAN_NOT_ALLOWED",
            "rule": "VLAN_TRUNK_CHECK",
            "category": "VLAN",
            "status": "FAIL",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": [f"VLAN(s) {missing_from_trunk} are missing from trunk allowed list"],
            "recommendation": f"Add VLAN(s) {missing_from_trunk} to trunk with 'switchport trunk allowed vlan add ...'",
            "finding": f"VLANs {missing_from_trunk} not in trunk allowed list.",
            "details": {
                "required_vlans": required_vlans,
                "missing_from_trunk": missing_from_trunk,
            },
        }

    return {
        "rule_id": "VLAN_TRUNK_CHECK",
        "rule": "VLAN_TRUNK_CHECK",
        "category": "VLAN",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": ["All required VLANs are permitted on trunk interface"],
        "recommendation": "Trunk VLAN allowance is valid.",
        "finding": "All required VLANs present in trunk allowed list.",
        "details": {},
    }


if __name__ == "__main__":
    data = json.load(sys.stdin)
    show = data.get("show_output", "")
    required = data.get("required_vlans", [])
    trunk_show = data.get("trunk_output", "")

    results = []
    results.append(check_vlans(show, required))
    if trunk_show:
        results.append(check_trunk_vlans(trunk_show, required))

    print(json.dumps(results, indent=2))
