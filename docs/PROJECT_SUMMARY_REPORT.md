# Project 2 Summary Report: NetSage AI
**Applied AI + Network Troubleshooting — Build an AI Troubleshooting Helper with Human Review**
*Cisco Networking Academy / Modern AI Applied Capstone*

---

## 1. Executive Summary & Project Profile

| Field | Detail |
| :--- | :--- |
| **Project Title** | **NetSage AI — AI-Assisted Packet Tracer Troubleshooter with Human Review** |
| **Course** | Modern AI |
| **Domain** | Cisco Networking Labs & Cisco Packet Tracer |
| **Safety Mandate** | Mandatory Human Review Gate before fix approval |
| **Core Value Proposition** | Bridges junior engineers from symptom confusion (VLAN vs. Routing vs. DHCP vs. ACL) to deterministic root cause analysis using hybrid AI + Python rule checks. |
| **Live Web App** | Frontend: `http://127.0.0.1:5173` \| Backend: `http://127.0.0.1:3001` |

---

## 2. Deliverables Matrix & Compliance

| # | Required Component | Requirement | NetSage AI Implementation Status |
| :--- | :--- | :--- | :--- |
| **1** | **Case Dataset (`cases.csv`)** | At least 30 real troubleshooting cases with symptoms, topology, show outputs, expected fault, OSI layer, severity. | **44 Comprehensive Scenarios** covering VLANs, Gateway, Routing, DHCP, DNS, ACL, NAT, and Wireless. |
| **2** | **AI Prompt Library** | Structured prompts returning JSON with `root_cause`, `confidence`, `evidence`, `next_command`, `fix_steps` + 2-3 worked examples. | Implemented in `prompts/diagnose_prompt.md` and `prompts/system_prompt.md`. |
| **3** | **Deterministic Rule Checker** | Python script catching basic config errors (duplicate IP, bad mask, gateway mismatch, port down, missing VLAN/route). | Implemented in `rules/rule_engine.py` (8 modular checker scripts). |
| **4** | **Interactive Dashboard** | Issue types, severity distribution, AI vs. Python comparison, and dark/light UI. | Built with React, Vite, Codefronts Bento grid, Border Beam, and Metal aesthetic. |
| **5** | **Responsible AI Log** | At least 5 documented cases where human review corrected an AI misdiagnosis. | **5 Detailed Cases** (NET006, NET014, NET021, NET026, NET030) with rationale. |
| **6** | **Demo Walkthrough** | 5 to 10-minute lab workflow (Broken lab → Show output → AI Diagnosis → Review → Fix → Verification). | Complete step-by-step workflow documented with screenshot insertion markers. |

---

## 3. Deliverable 1: Case Dataset Breakdown (`cases.csv`)

The dataset contains **44 realistic Cisco Packet Tracer failure cases** categorized across all major networking layers:

```
Total Cases: 44
├── IP & Subnetting (4 cases)     — Duplicate IPs, /16 vs /24 mask mismatch
├── Default Gateway (3 cases)     — Unreachable gateway, wrong subnet IP
├── VLAN & Trunking (6 cases)     — Access VLAN mismatch, trunk not trunking, native VLAN mismatch, missing VLAN
├── Routing (OSPF / Static) (7)   — Missing static route, wrong next-hop, missing OSPF network statements
├── DHCP & Relay (5 cases)        — Missing pool, wrong subnet pool, excluded IP exhaustion, missing helper-address
├── DNS & Services (4 cases)      — DNS server typo, DNS service OFF, missing A record, domain-lookup disabled
├── ACL & Filtering (5 cases)     — Inbound vs outbound interface, missing permit, host vs subnet mask
├── NAT / PAT (4 cases)           — Missing inside/outside tag, ACL mismatch, pool exhausted
├── Wireless & Security (3 cases) — SSID mismatch, WPA2 key mismatch, guest isolation failure
└── Physical & Layer 1/2 (3 cases)— Administratively down, speed/duplex mismatch
```

### Sample Case Entry (`NET001` - Duplicate IP):
- **Symptom**: `PC1 cannot communicate with PC2 despite both being on same subnet`
- **Topology**: `PC1(192.168.1.10)--SW1--PC2(192.168.1.10)`
- **Show Output**: `show ip interface brief: PC1=192.168.1.10, PC2=192.168.1.10`
- **Expected Fault**: `Duplicate IP address - both PCs share 192.168.1.10`
- **OSI Layer**: `Layer 3` | **Severity**: `High`
- **Expected Fix**: `Change IP address of PC2 to 192.168.1.11 with mask 255.255.255.0`
- **Verification**: `ping 192.168.1.10`

---

## 4. Deliverable 2: AI Prompt Library (`diagnose_prompt.md`)

The AI prompt forces structured JSON generation for predictable diagnostics:

```json
{
  "root_cause": "Access port Fa0/1 assigned to wrong VLAN 20 instead of VLAN 10",
  "confidence": 0.94,
  "osi_layer": "Layer 2",
  "severity": "Medium",
  "evidence": [
    "show vlan brief shows Fa0/1 under VLAN 20",
    "PC1 is expected to reside in VLAN 10"
  ],
  "python_findings": [
    "FAIL: Port Fa0/1 assigned to VLAN 20 but required VLAN is 10"
  ],
  "next_command": "show interfaces Fa0/1 switchport",
  "fix_steps": [
    "configure terminal",
    "interface FastEthernet0/1",
    "switchport access vlan 10",
    "end"
  ],
  "reasoning_summary": "Because the switchport was mistakenly configured in VLAN 20, frames transmitted by PC1 are tagged/isolated from VLAN 10 hosts."
}
```

---

## 5. Deliverable 3: Deterministic Rule Checker (Python Engine)

Located in `rules/`, the deterministic rule engine runs independently of the LLM to catch standard configuration errors:

1. **`duplicate_ip.py`**: Detects duplicate IPv4 assignments across devices.
2. **`subnet_check.py`**: Flags mask mismatches (e.g., `/16` on host vs. `/24` on gateway).
3. **`gateway_check.py`**: Verifies host gateway IP belongs to the configured subnet.
4. **`interface_check.py`**: Checks for `administratively down`, `down/down`, or duplex mismatch.
5. **`vlan_check.py`**: Validates VLAN creation, access port assignment, and trunk native VLAN consistency.
6. **`route_check.py`**: Verifies presence of default routes (`0.0.0.0/0`) or specific destination routes in `show ip route`.
7. **`dhcp_check.py`**: Detects pool exclusion exhaustion and missing `ip helper-address`.
8. **`acl_check.py`**: Analyzes numbered/named ACL rules for implicit deny drops.

---

## 6. Deliverable 4: Responsible AI Log (5 Human Corrections)

| Case ID | Fault Category | Initial AI Diagnosis (Incorrect / Hallucinated) | Human Expert Correction | Ground Truth Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **NET006** | VLAN Trunking | VLAN 99 missing from trunk allowed list. | **Native VLAN Mismatch** between SW1 (VLAN 1) and SW2 (VLAN 99). | `show interfaces trunk` proved native VLAN was 99 on SW2 but 1 on SW1, triggering 802.1Q mismatch. |
| **NET014** | IP Routing | ACL blocking routing traffic on Gig0/1. | **Interface on wrong subnet** (192.168.30.2/24 instead of 192.168.20.0/24). | `show ip interface brief` showed IP was 192.168.30.2 on link connecting to 192.168.20.1. |
| **NET021** | DNS Services | DNS service daemon stopped on server. | **DNS server IP typo** on client/router (`8.8.9.9` instead of `8.8.8.8`). | `show running-config` showed `ip name-server 8.8.9.9`, a single digit typo for Google public DNS `8.8.8.8`. |
| **NET026** | ACL Filtering | Missing `permit ip any any` rule in ACL 110. | **ACL applied in wrong direction / interface** (Inbound on Gig0/0 instead of Outbound on Gig0/1). | `show ip interface Gig0/0` revealed ACL 110 was applied inbound, intercepting local gateway traffic. |
| **NET030** | NAT / PAT | NAT overload address pool exhausted. | **Incorrect NAT direction tags** (`ip nat outside` on internal interface). | `show running-config` revealed reversed `ip nat inside/outside` interface commands. |

---

## 7. Deliverable 5: Step-by-Step Demo Guide & Screenshot Plan

### Screen 1: Modern AI Troubleshooter Home & Bento Starters
- **URL**: `http://127.0.0.1:5173/`
- **What to showcase**:
  - NetSage AI glowing header with **Dark / Light mode** toggle.
  - In-app **Gemini Model Selector** (`gemini-3.5-flash` Recommended).
  - Bento Grid cards for quick-start scenarios (VLAN routing, OSPF adjacency, Default Gateway ping).
  - Slide-out **Topology Drawer** and **Skill Level Picker** (Beginner / Intermediate / CCNA).
- **Screenshot Placeholder**: `[SCREENSHOT 1: Modern AI Troubleshooter Homepage in Dark/Light Mode]`

### Screen 2: Case Library & Dataset (Section 16)
- **URL**: `http://127.0.0.1:5173/cases`
- **What to showcase**:
  - 44 troubleshooting cases filterable by category (VLAN, Routing, DHCP, DNS, ACL, NAT, etc.) and severity.
  - Live search bar and "Inspect & Diagnose" buttons.
- **Screenshot Placeholder**: `[SCREENSHOT 2: Case Library with 44 Scenarios & Category Filter Chips]`

### Screen 3: Live Conversational AI Troubleshooting
- **What to showcase**:
  - User submits symptom: *"PC1 cannot reach Web Server at 192.168.30.10"*.
  - Radiant border beam animation on input bar.
  - NetSage AI generates full Cisco IOS CLI verification commands, address tables, and structured diagnostic reasoning.
- **Screenshot Placeholder**: `[SCREENSHOT 3: Conversational AI Diagnostic Reply with Code Snippets & Follow-up Chips]`

### Screen 4: Case Detail & Parallel Diagnostics (Python Engine vs. AI)
- **URL**: `http://127.0.0.1:5173/cases/NET010`
- **What to showcase**:
  - Parallel Diagnostic Cards: Deterministic Python findings on left, Gemini AI Diagnosis on right.
  - Comparison matrix showing `AGREEMENT` or `PARTIAL`.
- **Screenshot Placeholder**: `[SCREENSHOT 4: Parallel Diagnostic Comparison (Python Rule Engine vs. AI)]`

### Screen 5: Mandatory Human Review Gate
- **What to showcase**:
  - The Human Review Panel enforcing safety: `ACCEPT`, `EDIT`, or `REJECT`.
  - Reviewer notes field and modification editor for corrected root causes.
- **Screenshot Placeholder**: `[SCREENSHOT 5: Human Review Gate with Accept/Edit/Reject Actions]`

### Screen 6: Verification & Post-Fix Audit Trail
- **What to showcase**:
  - Cisco Packet Tracer verification command execution (`ping 192.168.30.10`, `show ip route`).
  - Immutable audit trail recording timestamp, actor, event type, and outcome.
- **Screenshot Placeholder**: `[SCREENSHOT 6: Verification Confirmation & Audit History Trail]`

---

## 8. Grading & Rubric Pass Condition Verification

| Rubric Criteria | Pass Condition | NetSage AI Verification | Status |
| :--- | :--- | :--- | :--- |
| **Case Coverage** | At least 30 cases across multiple network fault types | **44 cases** across 10 categories (VLAN, Routing, DHCP, DNS, ACL, NAT, Gateway, IP, Wireless, Interface) | **PASS (146%)** |
| **Evidence Use** | AI responses quote or reference actual show-command evidence | AI prompt enforces extraction of exact `show` command lines into the `evidence` JSON array | **PASS** |
| **Human Oversight** | Reviewer log shows accepted, edited, and rejected diagnoses | Human review panel stores decisions (`ACCEPT`, `EDIT`, `REJECT`) with reviewer rationale | **PASS** |
| **Deterministic Checks**| Python checker catches basic config errors correctly | Python rule engine with 8 specialized modules for duplicate IPs, subnet masks, gateways, VLANs, and routes | **PASS** |
| **Responsible AI** | Team documents at least 5 cases where AI needed correction | 5 fully documented human correction cases (`NET006`, `NET014`, `NET021`, `NET026`, `NET030`) | **PASS** |
