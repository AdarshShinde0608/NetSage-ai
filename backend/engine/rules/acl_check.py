"""
Rule: ACL_CHECK
Analyzes ACL configurations for common misconfigurations.
"""
import json
import sys
import re


def parse_acl(show_text: str) -> list[dict]:
    """
    Parse 'show access-lists' output into structured ACL entries.
    """
    entries = []
    current_acl = None

    for line in show_text.strip().splitlines():
        line = line.strip()

        # Detect ACL name/number
        acl_match = re.match(r"(Extended|Standard) IP access list (\S+)", line)
        if acl_match:
            current_acl = acl_match.group(2)
            continue

        # Detect ACL entry
        entry_match = re.match(r"(\d+)\s+(permit|deny)\s+(.+)", line)
        if entry_match and current_acl:
            seq = int(entry_match.group(1))
            action = entry_match.group(2).lower()
            rest = entry_match.group(3)

            # Detect protocol and ports
            proto_match = re.match(r"(ip|tcp|udp|icmp)\s+(.+)", rest)
            proto = proto_match.group(1) if proto_match else "ip"
            detail = proto_match.group(2) if proto_match else rest

            # Check for 'eq' port
            port_match = re.search(r"eq\s+(\S+)", detail)
            port = port_match.group(1) if port_match else None

            entries.append({
                "acl": current_acl,
                "sequence": seq,
                "action": action,
                "protocol": proto,
                "detail": detail.strip(),
                "port": port,
            })

    return entries


def check_acl(show_output: str, context: dict = None) -> list[dict]:
    """
    Args:
        show_output: 'show access-lists' output
        context: optional dict with "blocked_port", "required_protocol", etc.
    Returns:
        List of findings
    """
    results = []
    entries = parse_acl(show_output)

    if not entries:
        results.append({
            "rule": "ACL_CHECK",
            "status": "INFO",
            "severity": "LOW",
            "finding": "No ACL entries found in show output.",
            "details": {},
        })
        return results

    # --- Check 1: Deny before permit (shadowed rules) ---
    seen_deny_all = False
    shadowed = []
    for e in entries:
        if seen_deny_all:
            shadowed.append(e["sequence"])
        if e["action"] == "deny" and ("any any" in e["detail"] or e["protocol"] == "ip"):
            seen_deny_all = True

    if shadowed:
        results.append({
            "rule": "ACL_SHADOWED_RULES",
            "status": "FAIL",
            "severity": "HIGH",
            "finding": f"Rules after implicit/explicit deny-all are unreachable (shadowed): seq {shadowed}",
            "details": {"shadowed_sequences": shadowed},
        })

    # --- Check 2: ICMP blocked ---
    icmp_blocked = [e for e in entries if e["action"] == "deny" and e["protocol"] == "icmp"]
    if icmp_blocked:
        results.append({
            "rule": "ACL_ICMP_BLOCKED",
            "status": "FAIL",
            "severity": "MEDIUM",
            "finding": "ACL contains DENY ICMP rule - ping will not work.",
            "details": {"rules": icmp_blocked},
        })

    # --- Check 3: Context-specific port blocked ---
    if context and "blocked_port" in context:
        port = str(context["blocked_port"])
        blocking_rules = [
            e for e in entries
            if e["action"] == "deny" and e.get("port") == port
        ]
        if blocking_rules:
            results.append({
                "rule": "ACL_PORT_BLOCKED",
                "status": "FAIL",
                "severity": "HIGH",
                "finding": f"ACL explicitly denies port {port} traffic.",
                "details": {"blocking_rules": blocking_rules},
            })

    if not results:
        results.append({
            "rule": "ACL_CHECK",
            "status": "PASS",
            "severity": "NONE",
            "finding": "No obvious ACL misconfiguration detected.",
            "details": {"entry_count": len(entries)},
        })

    return results


if __name__ == "__main__":
    data = json.load(sys.stdin)
    show = data.get("show_output", "")
    ctx = data.get("context", {})
    results = check_acl(show, ctx)
    print(json.dumps(results, indent=2))
