"""
Evidence Processing Layer — NetSage AI
Input validator, command detector, evidence parser, and normalizer (Section 6).
"""
import re
import json
from typing import Dict, Any, List, Tuple


def detect_command_type(command: str, output: str) -> str:
    combined = f"{command} {output}".lower()
    if "show ip int" in combined or "show ip interface brief" in combined or "administratively down" in combined:
        return "show ip interface brief"
    if "show ip route" in combined or "gateway of last resort" in combined:
        return "show ip route"
    if "show vlan" in combined or "vlan brief" in combined:
        return "show vlan brief"
    if "show int" in combined and "trunk" in combined or "vlans allowed on trunk" in combined:
        return "show interfaces trunk"
    if "show access-list" in combined or "access-list" in combined:
        return "show access-lists"
    if "show ip dhcp" in combined or "dhcp pool" in combined:
        return "show ip dhcp pool"
    if "show ip nat" in combined or "nat translations" in combined:
        return "show ip nat translations"
    if "show run" in combined or "running-config" in combined:
        return "show running-config"
    return "show generic"


def parse_ip_int_brief(output: str) -> List[Dict[str, Any]]:
    interfaces = []
    for line in output.strip().splitlines():
        line = line.strip()
        if not line or line.lower().startswith("interface") or line.startswith("---"):
            continue
        parts = line.split()
        if len(parts) >= 5:
            is_admin_down = "administratively" in line.lower()
            status = "administratively down" if is_admin_down else (parts[4] if len(parts) > 4 else "unknown")
            protocol = parts[5] if len(parts) > 5 else (parts[-1] if len(parts) > 4 else "unknown")
            interfaces.append({
                "name": parts[0],
                "ip": parts[1] if len(parts) > 1 else "unassigned",
                "status": status,
                "protocol": protocol,
            })
    return interfaces


def parse_ip_route(output: str) -> List[Dict[str, Any]]:
    routes = []
    for line in output.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("Codes:") or line.startswith("Gateway"):
            continue
        match = re.search(r"^([CSORBDIELA*]+)\s+([\d.]+/\d+|[\d.]+)\s+(?:\[\d+/\d+\]\s+)?(?:via\s+([\d.]+)|is\s+directly\s+connected,\s*([\w/]+))?", line)
        if match:
            code = match.group(1).strip()
            network = match.group(2).strip()
            via = match.group(3) or match.group(4) or "directly connected"
            routes.append({
                "type": code,
                "network": network if "/" in network else f"{network}/32",
                "via": via,
            })
    return routes


def parse_vlan_brief(output: str) -> List[Dict[str, Any]]:
    vlans = []
    for line in output.strip().splitlines():
        line = line.strip()
        if not line or line.lower().startswith("vlan") or "----" in line:
            continue
        parts = line.split()
        if parts and parts[0].isdigit():
            vlans.append({
                "vlan_id": int(parts[0]),
                "name": parts[1] if len(parts) > 1 else "",
                "status": parts[2] if len(parts) > 2 else "active",
                "ports": [p.rstrip(",") for p in parts[3:]] if len(parts) > 3 else [],
            })
    return vlans


def parse_interfaces_trunk(output: str) -> List[Dict[str, Any]]:
    trunks = []
    for line in output.strip().splitlines():
        line = line.strip()
        if not line or line.lower().startswith("port") or line.startswith("---"):
            continue
        parts = line.split()
        if parts and ("gi" in parts[0].lower() or "fa" in parts[0].lower() or "eth" in parts[0].lower()):
            trunks.append({
                "port": parts[0],
                "mode": parts[1] if len(parts) > 1 else "trunk",
                "encapsulation": parts[2] if len(parts) > 2 else "802.1q",
                "status": parts[3] if len(parts) > 3 else "trunking",
                "native_vlan": parts[4] if len(parts) > 4 and parts[4].isdigit() else 1,
            })
    return trunks


def parse_access_lists(output: str) -> List[Dict[str, Any]]:
    acls = []
    current_acl = None
    for line in output.strip().splitlines():
        line = line.strip()
        if "access list" in line.lower() or "access-list" in line.lower():
            current_acl = {"name": line, "rules": []}
            acls.append(current_acl)
        elif current_acl and line:
            current_acl["rules"].append(line)
    return acls


def normalize_evidence(device: str, command: str, raw_output: str) -> Dict[str, Any]:
    """
    Validates, detects command type, parses and normalizes raw evidence
    into structured evidence object conforming to Section 6.1.
    """
    cmd_type = detect_command_type(command, raw_output)
    parsed: Dict[str, Any] = {}

    if cmd_type == "show ip interface brief":
        parsed["interfaces"] = parse_ip_int_brief(raw_output)
    elif cmd_type == "show ip route":
        parsed["routes"] = parse_ip_route(raw_output)
    elif cmd_type == "show vlan brief":
        parsed["vlans"] = parse_vlan_brief(raw_output)
    elif cmd_type == "show interfaces trunk":
        parsed["trunks"] = parse_interfaces_trunk(raw_output)
    elif cmd_type == "show access-lists":
        parsed["access_lists"] = parse_access_lists(raw_output)
    else:
        # Generic lines
        parsed["raw_lines"] = [line.strip() for line in raw_output.splitlines() if line.strip()]

    return {
        "device": device or "R1",
        "command": command or cmd_type,
        "command_type": cmd_type,
        "parsed": parsed,
        "raw_output": raw_output,
    }
