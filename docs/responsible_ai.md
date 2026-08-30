# NetSage AI — Responsible AI & Audit Logging (Section 15)

## 1. Governance & Safety Framework
NetSage AI maintains an auditable, tamper-resistant record of:
1. What evidence was collected from the Cisco simulator.
2. What deterministic rules were evaluated by Python.
3. What AI hypothesis and confidence were produced by Gemini.
4. What the comparison engine determined (`AGREEMENT`, `PARTIAL`, `CONFLICT`).
5. What the human reviewer decided (`ACCEPT`, `EDIT`, `REJECT`).
6. What post-fix verification tests were confirmed in Packet Tracer.

---

## 2. 5 Documented Human Corrections to AI (Benchmark Requirement)

As specified in Section 15 ("Target: at least five documented cases where the human corrected the AI"), NetSage AI tracks and visualizes documented human correction cases:

### Case 1: NET006 — Native VLAN Mismatch
- **Initial AI Diagnosis**: VLAN 99 missing from trunk allowed list.
- **Human Correction**: Native VLAN mismatch between SW1 (VLAN 1) and SW2 (VLAN 99).
- **Rationale**: `show interfaces trunk` proved native VLAN was 99 on SW2 but 1 on SW1, triggering CDP mismatch alerts.

### Case 2: NET014 — Interface on Wrong Subnet
- **Initial AI Diagnosis**: ACL blocking routing traffic on Gig0/1.
- **Human Correction**: Interface Gig0/1 configured on wrong subnet (192.168.30.2/24 instead of 192.168.20.0/24).
- **Rationale**: `show ip interface brief` showed IP was 192.168.30.2 on link connecting to 192.168.20.1.

### Case 3: NET021 — DNS Server IP Typo
- **Initial AI Diagnosis**: DNS service stopped on host.
- **Human Correction**: Incorrect DNS server IP configured on router (8.8.9.9 instead of 8.8.8.8).
- **Rationale**: `show running-config` showed `ip name-server 8.8.9.9`, a typo for Google public DNS 8.8.8.8.

### Case 4: NET026 — ACL Wrong Direction / Interface
- **Initial AI Diagnosis**: Missing permit rule in ACL 110.
- **Human Correction**: ACL 110 applied inbound on wrong interface (Gig0/0 instead of outbound on Gig0/1).
- **Rationale**: `show ip interface Gig0/0` revealed ACL 110 was applied inbound, intercepting local traffic before routing.

### Case 5: NET030 — NAT Direction Mismatch
- **Initial AI Diagnosis**: NAT pool exhausted.
- **Human Correction**: Incorrect NAT direction (`ip nat outside` used instead of `ip nat inside`).
- **Rationale**: `show running-config` revealed `ip nat outside source list 1` instead of `inside source overload`.
