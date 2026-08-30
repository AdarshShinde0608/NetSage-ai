"""
Rule: ROUTE_CHECK
Parses 'show ip route' to detect missing routes to required destinations.
"""
import json
import sys
import ipaddress
import re


def parse_routing_table(show_text: str) -> list[dict]:
    """
    Parse 'show ip route' output into a list of route entries.
    Returns [{"type": "C/S/O/R", "network": "x.x.x.x/n", "via": str}]
    """
    routes = []
    route_pattern = re.compile(
        r"^([CSORBDIELA*][\s*]*)\s+([\d.]+/\d+|[\d.]+)\s+.*?(?:via\s+([\d.]+))?",
        re.IGNORECASE,
    )

    for line in show_text.strip().splitlines():
        line = line.strip()
        match = route_pattern.match(line)
        if match:
            code = match.group(1).strip().lstrip("*").strip()
            network = match.group(2).strip()
            via = match.group(3) or "directly connected"
            if "/" not in network:
                network = network + "/32"
            routes.append({
                "type": code,
                "network": network,
                "via": via,
            })

    return routes


def check_routes(show_output: str, required_destinations: list[str]) -> dict:
    """
    Args:
        show_output: text from 'show ip route'
        required_destinations: list of networks that must have routes e.g. ["192.168.30.0/24"]
    Returns:
        Standardized rule finding dict matching NetSage contract
    """
    routes = parse_routing_table(show_output)
    existing_networks = set()
    for r in routes:
        try:
            net = ipaddress.IPv4Network(r["network"], strict=False)
            existing_networks.add(net)
        except ValueError:
            pass

    missing_routes = []
    for dest in required_destinations:
        try:
            dest_net = ipaddress.IPv4Network(dest, strict=False)
            covered = any(
                dest_net.subnet_of(existing) or dest_net == existing
                for existing in existing_networks
            )
            if not covered:
                missing_routes.append(str(dest_net))
        except ValueError:
            missing_routes.append(dest)

    if missing_routes:
        ev = [f"{m} not present in routing table" for m in missing_routes]
        return {
            "rule_id": "MISSING_ROUTE",
            "rule": "ROUTE_CHECK",
            "category": "Routing",
            "status": "FAIL",
            "severity": "HIGH",
            "confidence": 1.0,
            "evidence": ev,
            "recommendation": f"Add static route or verify dynamic routing protocol for destination(s) {', '.join(missing_routes)}.",
            "finding": f"No route to destination(s): {', '.join(missing_routes)}",
            "details": {
                "required_destinations": required_destinations,
                "missing_routes": missing_routes,
                "existing_routes": [r["network"] for r in routes],
            },
        }

    return {
        "rule_id": "ROUTE_CHECK",
        "rule": "ROUTE_CHECK",
        "category": "Routing",
        "status": "PASS",
        "severity": "NONE",
        "confidence": 1.0,
        "evidence": [f"Routes exist covering all required destinations: {required_destinations}"],
        "recommendation": "Routing table contains required prefixes.",
        "finding": f"All required destinations ({required_destinations}) have routes.",
        "details": {
            "existing_routes": [r["network"] for r in routes],
        },
    }


if __name__ == "__main__":
    data = json.load(sys.stdin)
    show = data.get("show_output", "")
    destinations = data.get("required_destinations", [])
    result = check_routes(show, destinations)
    print(json.dumps(result, indent=2))
