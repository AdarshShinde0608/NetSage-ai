# NetSage AI — Python Deterministic Rule Engine (Section 7)

## 1. Purpose & Independence
The Python rule engine runs independently of the LLM. Its purpose is to provide deterministic validation of explicit Cisco configuration rules so that NetSage maintains a verifiable, explainable baseline.

---

## 2. Required Rule Modules

| Rule ID | Module | Category | Purpose & Trigger Condition |
|---|---|---|---|
| `DUPLICATE_IP` | `duplicate_ip.py` | IP | Identifies duplicate host IP assignments across devices. |
| `WRONG_SUBNET_MASK` | `subnet_check.py` | IP | Validates configured host/interface mask against expected subnet. |
| `GATEWAY_MISMATCH` | `gateway_check.py` | Gateway | Verifies default gateway is mathematically within local host subnet. |
| `INTERFACE_DOWN` | `interface_check.py` | Interface | Detects administratively down or line protocol down interfaces. |
| `MISSING_VLAN` | `vlan_check.py` | VLAN | Flags access ports assigned to VLANs absent from `show vlan brief`. |
| `TRUNK_VLAN_NOT_ALLOWED` | `vlan_check.py` | VLAN | Flags required VLANs filtered out by trunk allowed lists. |
| `MISSING_ROUTE` | `route_check.py` | Routing | Detects unrouted destination subnets in routing table. |
| `DHCP_CHECK` | `dhcp_check.py` | DHCP | Detects missing DHCP pools, misconfigured networks, or empty scopes. |
| `ACL_CHECK` | `acl_check.py` | ACL | Identifies unintended deny rules blocking critical ports/ICMP. |

---

## 3. Standard Rule Output Contract (Section 7.2)
```json
{
  "rule_id": "MISSING_ROUTE",
  "category": "Routing",
  "status": "FAIL",
  "severity": "HIGH",
  "confidence": 1.0,
  "evidence": [
    "192.168.30.0/24 not present in routing table"
  ],
  "recommendation": "Review routing configuration and add static route or dynamic routing network statement."
}
```
