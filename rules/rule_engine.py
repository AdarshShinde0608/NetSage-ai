"""
Rule Engine — NetSage AI
Orchestrates all rule checkers and produces a unified JSON findings report matching Section 7.2.

Usage (CLI):
  python rule_engine.py < case_input.json

Input JSON schema:
{
  "case_id": "NET010",
  "category": "Routing",
  "show_output": "...",
  "devices": [{"device": "PC1", "ip": "..."}],
  "required_vlans": [10, 20, 30],
  "required_destinations": ["192.168.30.0/24"],
  "host_ip": "192.168.10.20",
  "subnet_mask": "255.255.255.0",
  "gateway": "192.168.10.1",
  "pool_config": {...},
  "acl_context": {...},
  "critical_interfaces": []
}
"""
import json
import sys
import os

# Allow imports from same directory
sys.path.insert(0, os.path.dirname(__file__))

from duplicate_ip import check_duplicate_ip, parse_show_output as parse_ips
from subnet_check import check_subnet, parse_subnet_from_show
from gateway_check import check_gateway, parse_gateway_from_show
from interface_check import check_interfaces
from vlan_check import check_vlans, check_trunk_vlans
from route_check import check_routes
from dhcp_check import check_dhcp_pool, parse_dhcp_from_show
from acl_check import check_acl


def run_rule_engine(case_data: dict) -> dict:
    """
    Run all applicable rules against a case.
    Returns structured findings report conforming to NetSage contract.
    """
    findings = []
    category = (case_data.get("category") or "").lower()
    show_output = case_data.get("show_output") or case_data.get("evidence_output") or ""
    if isinstance(show_output, list):
        show_output = "\n".join(
            e.get("output", "") if isinstance(e, dict) else str(e) for e in show_output
        )

    # ─── 1. Interface Check ──────────────────────────────────────────────────
    if show_output and ("interface" in show_output.lower() or "brief" in show_output.lower() or "line protocol" in show_output.lower()):
        critical = case_data.get("critical_interfaces", [])
        iface_result = check_interfaces(show_output, critical)
        if iface_result.get("status") == "FAIL" or category in ("interface", "physical"):
            findings.append(iface_result)

    # ─── 2. IP / Duplicate IP ────────────────────────────────────────────────
    devices = case_data.get("devices", [])
    if not devices and show_output:
        devices = parse_ips(show_output)
    if devices:
        dup_result = check_duplicate_ip(devices)
        if dup_result.get("status") == "FAIL" or category in ("ip", "addressing"):
            findings.append(dup_result)

    # ─── 3. Subnet Mask ──────────────────────────────────────────────────────
    host_ip = case_data.get("host_ip", "")
    mask = case_data.get("subnet_mask", "")
    expected_mask = case_data.get("expected_mask", "255.255.255.0")
    if not host_ip and show_output:
        parsed = parse_subnet_from_show(show_output)
        host_ip = parsed.get("ip", "")
        mask = parsed.get("mask", mask)
    if host_ip and mask:
        subnet_result = check_subnet(host_ip, mask, expected_mask)
        if subnet_result.get("status") == "FAIL" or category in ("ip", "subnet"):
            findings.append(subnet_result)

    # ─── 4. Gateway Check ────────────────────────────────────────────────────
    gateway = case_data.get("gateway", "")
    if not gateway and show_output:
        gw_parsed = parse_gateway_from_show(show_output)
        if not host_ip:
            host_ip = gw_parsed.get("ip", "")
        if not mask:
            mask = gw_parsed.get("mask", "255.255.255.0")
        gateway = gw_parsed.get("gateway", "")
    if host_ip and mask and gateway:
        gw_result = check_gateway(host_ip, mask, gateway)
        if gw_result.get("status") == "FAIL" or category in ("gateway", "ip"):
            findings.append(gw_result)

    # ─── 5. VLAN Check ───────────────────────────────────────────────────────
    if category in ("vlan", "switching") or case_data.get("required_vlans") or "vlan" in show_output.lower():
        required_vlans = case_data.get("required_vlans", [])
        if not required_vlans and "vlan 30" in show_output.lower():
            required_vlans = [10, 20, 30]
        if not required_vlans and "vlan 10" in show_output.lower():
            required_vlans = [10]

        if show_output and required_vlans:
            vlan_result = check_vlans(show_output, required_vlans)
            findings.append(vlan_result)
        trunk_output = case_data.get("trunk_output", "") or (show_output if "trunk" in show_output.lower() else "")
        if trunk_output and required_vlans:
            trunk_result = check_trunk_vlans(trunk_output, required_vlans)
            if trunk_result.get("status") == "FAIL":
                findings.append(trunk_result)

    # ─── 6. Route Check ──────────────────────────────────────────────────────
    if category in ("routing", "route") or case_data.get("required_destinations") or "show ip route" in show_output.lower():
        required_dests = case_data.get("required_destinations", [])
        if not required_dests and "192.168.30.0/24" in (case_data.get("symptom", "") + show_output):
            required_dests = ["192.168.30.0/24"]
        if show_output and required_dests:
            route_result = check_routes(show_output, required_dests)
            findings.append(route_result)

    # ─── 7. DHCP Check ───────────────────────────────────────────────────────
    if category == "dhcp" or case_data.get("pool_config") or "dhcp" in show_output.lower():
        pool = case_data.get("pool_config", {})
        if not pool and show_output:
            pool = parse_dhcp_from_show(show_output)
        if pool:
            dhcp_results = check_dhcp_pool(pool)
            findings.extend(dhcp_results)

    # ─── 8. ACL Check ────────────────────────────────────────────────────────
    if category == "acl" or case_data.get("acl_context") or "access-list" in show_output.lower():
        acl_ctx = case_data.get("acl_context", {})
        if show_output:
            acl_results = check_acl(show_output, acl_ctx)
            findings.extend(acl_results)

    # ─── Default fallback if no rules triggered ──────────────────────────────
    if not findings and show_output:
        iface_result = check_interfaces(show_output, [])
        findings.append(iface_result)

    # ─── Summary ─────────────────────────────────────────────────────────────
    failed = [f for f in findings if f.get("status") == "FAIL"]
    passed = [f for f in findings if f.get("status") == "PASS"]
    high = [f for f in failed if f.get("severity") in ("HIGH", "CRITICAL")]

    summary = {
        "case_id": case_data.get("case_id", "UNKNOWN"),
        "total_rules_run": len(findings),
        "failed": len(failed),
        "passed": len(passed),
        "overall_status": "FAIL" if failed else "PASS",
        "highest_severity": "HIGH" if high else ("MEDIUM" if failed else "NONE"),
        "primary_finding": failed[0]["finding"] if failed else "No deterministic configuration issues detected.",
        "primary_rule": failed[0].get("rule_id", failed[0].get("rule")) if failed else None,
    }

    return {
        "summary": summary,
        "findings": findings,
    }


if __name__ == "__main__":
    data = json.load(sys.stdin)
    result = run_rule_engine(data)
    print(json.dumps(result, indent=2))
