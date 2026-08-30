# 📋 NetSage AI — Evidence & Command Mapping

## Cisco Show Commands & Diagnostic Utility

| Diagnostic Domain | Primary Show Command | Target Device | Parser Output | Deterministic Check |
|---|---|---|---|---|
| **Routing** | `show ip route` | Gateway Router | Route table list (S, C, O, D) | `route_check.py` |
| **Interface / Physical** | `show ip interface brief` | Router / Switch | Interface IP, Status, Protocol | `interface_check.py` |
| **VLAN & Trunking** | `show vlan brief`, `show interfaces trunk` | Switch | VLAN IDs, Assigned Ports, Trunk status | `vlan_check.py` |
| **IP / Addressing** | `ipconfig /all`, `show run` | Host / Router | IP, Subnet Mask, Default Gateway | `duplicate_ip.py`, `subnet_check.py` |
| **Default Gateway** | `ipconfig`, `show ip route` | Host / Router | Subnet boundaries, Gateway IP | `gateway_check.py` |
| **ACL / Security** | `show access-lists` | Router / Firewall | ACL rules, sequence, permit/deny | `acl_check.py` |
| **DHCP** | `show ip dhcp binding`, `show ip dhcp pool` | DHCP Server Router | Pool scope, excluded IPs, lease state | `dhcp_check.py` |
| **Verification** | `ping <target>`, `traceroute <target>` | Client Host | Packet loss rate, RTT, ICMP replies | `verification_service.py` |
