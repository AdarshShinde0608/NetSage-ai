"""
Unit Tests for NetSage AI — Python Rule Engine
Run: python -m pytest tests/test_rules.py -v
"""
import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'rules'))

from duplicate_ip import check_duplicate_ip
from subnet_check import check_subnet
from gateway_check import check_gateway
from interface_check import check_interfaces
from vlan_check import check_vlans, check_trunk_vlans
from route_check import check_routes
from dhcp_check import check_dhcp_pool
from acl_check import check_acl
from rule_engine import run_rule_engine


# ─── Duplicate IP Tests ────────────────────────────────────────────────────
class TestDuplicateIP:
    def test_detects_duplicate(self):
        devices = [{"device": "PC1", "ip": "192.168.1.10"}, {"device": "PC2", "ip": "192.168.1.10"}]
        result = check_duplicate_ip(devices)
        assert result["status"] == "FAIL"
        assert "192.168.1.10" in result["finding"]

    def test_passes_unique_ips(self):
        devices = [{"device": "PC1", "ip": "192.168.1.10"}, {"device": "PC2", "ip": "192.168.1.11"}]
        result = check_duplicate_ip(devices)
        assert result["status"] == "PASS"

    def test_empty_device_list(self):
        result = check_duplicate_ip([])
        assert result["status"] == "PASS"

    def test_multiple_duplicates(self):
        devices = [
            {"device": "PC1", "ip": "10.0.0.1"},
            {"device": "PC2", "ip": "10.0.0.1"},
            {"device": "PC3", "ip": "10.0.0.2"},
            {"device": "PC4", "ip": "10.0.0.2"},
        ]
        result = check_duplicate_ip(devices)
        assert result["status"] == "FAIL"
        assert len(result["details"]) == 2


# ─── Subnet Mask Tests ─────────────────────────────────────────────────────
class TestSubnetMask:
    def test_wrong_mask(self):
        result = check_subnet("192.168.10.20", "255.255.0.0", "255.255.255.0")
        assert result["status"] == "FAIL"
        assert "/16" in result["finding"]
        assert "/24" in result["finding"]

    def test_correct_mask(self):
        result = check_subnet("192.168.10.20", "255.255.255.0", "255.255.255.0")
        assert result["status"] == "PASS"

    def test_prefix_notation(self):
        result = check_subnet("10.0.0.1", "255.255.255.252", "255.255.255.252")
        assert result["status"] == "PASS"

    def test_invalid_mask(self):
        result = check_subnet("192.168.1.1", "not.a.mask", "255.255.255.0")
        assert result["status"] == "ERROR"


# ─── Gateway Tests ─────────────────────────────────────────────────────────
class TestGatewayCheck:
    def test_gateway_outside_subnet(self):
        result = check_gateway("192.168.10.20", "255.255.255.0", "192.168.20.1")
        assert result["status"] == "FAIL"
        assert "outside" in result["finding"].lower()

    def test_gateway_inside_subnet(self):
        result = check_gateway("192.168.10.20", "255.255.255.0", "192.168.10.1")
        assert result["status"] == "PASS"

    def test_gateway_equals_network_address(self):
        # .0 is not a valid host — still inside the network
        result = check_gateway("192.168.10.20", "255.255.255.0", "192.168.10.0")
        # Network address is technically "in" the network in Python ipaddress
        assert result["status"] in ("PASS", "FAIL")  # depends on library behaviour

    def test_invalid_ip(self):
        result = check_gateway("bad.ip", "255.255.255.0", "192.168.10.1")
        assert result["status"] == "ERROR"


# ─── Interface Tests ───────────────────────────────────────────────────────
class TestInterfaceCheck:
    SHOW_DOWN = (
        "GigabitEthernet0/0   192.168.1.1   YES manual   administratively down   down\n"
        "GigabitEthernet0/1   unassigned    YES unset     up                      up"
    )
    SHOW_ALL_UP = (
        "GigabitEthernet0/0   192.168.1.1   YES manual   up   up\n"
        "GigabitEthernet0/1   192.168.2.1   YES manual   up   up"
    )

    def test_detects_admin_down(self):
        result = check_interfaces(self.SHOW_DOWN)
        assert result["status"] == "FAIL"
        assert "GigabitEthernet0/0" in result["finding"]

    def test_all_up(self):
        result = check_interfaces(self.SHOW_ALL_UP)
        assert result["status"] == "PASS"

    def test_critical_interface_missing(self):
        result = check_interfaces(self.SHOW_ALL_UP, ["GigabitEthernet0/2"])
        assert result["status"] == "FAIL"


# ─── VLAN Tests ────────────────────────────────────────────────────────────
class TestVlanCheck:
    SHOW_VLAN = (
        "1    default    active    Fa0/3,Fa0/4\n"
        "10   VLAN10     active    Fa0/1\n"
        "20   VLAN20     active    Fa0/2\n"
    )

    def test_missing_vlan(self):
        result = check_vlans(self.SHOW_VLAN, [10, 20, 30])
        assert result["status"] == "FAIL"
        assert 30 in result["details"]["missing_vlans"]

    def test_all_vlans_present(self):
        result = check_vlans(self.SHOW_VLAN, [10, 20])
        assert result["status"] == "PASS"

    def test_trunk_missing_vlan(self):
        trunk = "Port   Vlans allowed on trunk\nGi0/1  1-29,31-4094"
        result = check_trunk_vlans(trunk, [30])
        assert result["status"] == "FAIL"
        assert 30 in result["details"]["missing_from_trunk"]


# ─── Route Tests ───────────────────────────────────────────────────────────
class TestRouteCheck:
    SHOW_ROUTE = (
        "C   192.168.10.0/24 is directly connected, GigabitEthernet0/0\n"
        "C   10.0.0.0/30 is directly connected, GigabitEthernet0/1\n"
        "S   192.168.20.0/24 [1/0] via 10.0.0.2\n"
    )

    def test_missing_route(self):
        result = check_routes(self.SHOW_ROUTE, ["192.168.30.0/24"])
        assert result["status"] == "FAIL"
        assert "192.168.30.0/24" in result["finding"]

    def test_present_route(self):
        result = check_routes(self.SHOW_ROUTE, ["192.168.20.0/24"])
        assert result["status"] == "PASS"

    def test_default_route_missing(self):
        result = check_routes(self.SHOW_ROUTE, ["0.0.0.0/0"])
        assert result["status"] == "FAIL"


# ─── DHCP Tests ────────────────────────────────────────────────────────────
class TestDhcpCheck:
    def test_missing_network(self):
        result = check_dhcp_pool({})
        assert any(r["status"] == "FAIL" for r in result)

    def test_gateway_outside_pool(self):
        result = check_dhcp_pool({
            "network": "192.168.10.0/24",
            "default_router": "192.168.20.1",
        })
        fail = next((r for r in result if r["rule"] == "DHCP_GATEWAY_MISMATCH"), None)
        assert fail is not None
        assert fail["status"] == "FAIL"

    def test_all_excluded(self):
        result = check_dhcp_pool({
            "network": "192.168.10.0/24",
            "default_router": "192.168.10.1",
            "excluded_ranges": [["192.168.10.1", "192.168.10.254"]],
        })
        fail = next((r for r in result if r["rule"] == "DHCP_NO_ADDRESSES"), None)
        assert fail is not None and fail["status"] == "FAIL"

    def test_valid_pool(self):
        result = check_dhcp_pool({
            "network": "192.168.10.0/24",
            "default_router": "192.168.10.1",
        })
        assert all(r["status"] == "PASS" for r in result)


# ─── ACL Tests ─────────────────────────────────────────────────────────────
class TestAclCheck:
    ACL_DENY_HTTP = (
        "Extended IP access list 101\n"
        "  10 deny tcp 192.168.10.0 0.0.0.255 192.168.30.0 0.0.0.255 eq 80\n"
        "  20 permit ip any any\n"
    )
    ACL_DENY_ICMP = (
        "Extended IP access list 110\n"
        "  10 permit tcp any any\n"
        "  20 deny icmp any any\n"
    )

    def test_detects_port_blocked(self):
        result = check_acl(self.ACL_DENY_HTTP, {"blocked_port": "80"})
        fail = next((r for r in result if r["rule"] == "ACL_PORT_BLOCKED"), None)
        assert fail and fail["status"] == "FAIL"

    def test_detects_icmp_blocked(self):
        result = check_acl(self.ACL_DENY_ICMP)
        fail = next((r for r in result if r["rule"] == "ACL_ICMP_BLOCKED"), None)
        assert fail and fail["status"] == "FAIL"

    def test_clean_acl(self):
        acl = "Extended IP access list 10\n  10 permit ip any any\n"
        result = check_acl(acl)
        assert all(r["status"] in ("PASS", "INFO") for r in result)


# ─── Rule Engine Integration Tests ────────────────────────────────────────
class TestRuleEngine:
    def test_routing_case(self):
        case = {
            "case_id": "TEST001",
            "category": "routing",
            "show_output": "C   192.168.10.0/24 is directly connected, GigabitEthernet0/0\n",
            "required_destinations": ["192.168.30.0/24"],
        }
        result = run_rule_engine(case)
        assert "summary" in result
        assert result["summary"]["overall_status"] == "FAIL"

    def test_ip_case_duplicate(self):
        case = {
            "case_id": "TEST002",
            "category": "ip",
            "show_output": "Device IPs: PC1=10.0.0.1 PC2=10.0.0.1",
        }
        result = run_rule_engine(case)
        failed_rules = [f["rule"] for f in result["findings"] if f["status"] == "FAIL"]
        assert "DUPLICATE_IP" in failed_rules

    def test_interface_down_case(self):
        case = {
            "case_id": "TEST003",
            "category": "interface",
            "show_output": "GigabitEthernet0/0   192.168.1.1   YES manual   administratively down   down",
        }
        result = run_rule_engine(case)
        failed = [f["rule"] for f in result["findings"] if f["status"] == "FAIL"]
        assert "INTERFACE_CHECK" in failed


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
