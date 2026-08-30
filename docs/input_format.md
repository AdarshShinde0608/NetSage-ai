# NetSage AI — Input & Evidence Specification (Section 5 & 6)

## Supported Input Fields
| Field | Type | Required | Description / Example |
|---|---|---|---|
| `case_id` | String | Yes | Unique identifier (e.g. `NET010`) |
| `category` | String | Yes | Routing, VLAN, IP, Gateway, Interface, DHCP, DNS, ACL, NAT, Wireless |
| `device` | String | Recommended | Primary device being inspected (e.g. `R1`, `SW1`) |
| `symptom` | String | Yes | Observed connectivity symptom (e.g. `PC1 cannot reach Server1`) |
| `topology` | String | Yes | Device path (e.g. `PC1 -> SW1 -> R1 -> R2 -> Server1`) |
| `show_command` | String | Yes | Cisco CLI command executed (e.g. `show ip route`) |
| `show_output` | String | Yes | Raw text copied from Cisco Packet Tracer CLI terminal |

---

## Supported Cisco Show Commands & Normalization
NetSage parses and normalizes the following Cisco IOS command outputs:
1. `show ip interface brief` — Interface status, administrative shutdown, line protocol state.
2. `show ip route` — Routing table entries, directly connected networks, static/OSPF/RIP routes, default route.
3. `show vlan brief` — Active VLAN IDs, names, port associations.
4. `show interfaces trunk` — Trunk port status, encapsulation (802.1Q), native VLAN, allowed VLANs.
5. `show access-lists` — Standard and Extended ACL rules and line numbers.
6. `show running-config` — General configuration, helper-addresses, NAT statements, DNS configuration.
7. `show ip dhcp pool` — DHCP network pool, default-router, lease, excluded addresses.
8. `show ip nat translations` — Inside source and outside source translation table.

---

## Example Normalized Evidence Object
```json
{
  "device": "R1",
  "command": "show ip interface brief",
  "command_type": "show ip interface brief",
  "parsed": {
    "interfaces": [
      {
        "name": "GigabitEthernet0/0",
        "ip": "192.168.1.1",
        "status": "administratively down",
        "protocol": "down"
      },
      {
        "name": "GigabitEthernet0/1",
        "ip": "10.0.0.1",
        "status": "up",
        "protocol": "up"
      }
    ]
  }
}
```
