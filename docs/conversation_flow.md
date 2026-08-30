# 💬 NetSage AI — Conversational Troubleshooting Flow

## 1. 12-Step Conversational Lifecycle

1. **Step 1: User reports problem in natural language** (e.g. *"PC1 cannot open the server"*).
2. **Step 2: AI classifies symptom and identifies probable fault domains**.
3. **Step 3: AI asks targeted follow-up question** (e.g. *"Can PC1 ping its default gateway?"*).
4. **Step 4: User provides answer / pastes CLI output**.
5. **Step 5: Evidence Parser normalizes the CLI output**.
6. **Step 6: Internal Python Rule Engine executes deterministic validation**.
7. **Step 7: AI checks if more evidence is needed** (if YES -> request next evidence; if NO -> diagnose).
8. **Step 8: AI creates structured, evidence-grounded diagnosis**.
9. **Step 9: Mandatory Human Review Gate** (`ACCEPT`, `EDIT`, or `REJECT`).
10. **Step 10: AI presents approved Cisco Packet Tracer remediation commands**.
11. **Step 11: AI requests post-fix verification output**.
12. **Step 12: Case marked RESOLVED only when verification passes** and logs into audit trail.

---

## 2. Example Troubleshooting Walkthroughs

### Scenario A: Missing Static Route
```
USER: "PC1 can reach gateway 192.168.10.1 but cannot reach Server 192.168.30.10"
NETSAGE: "Let's isolate the routing path. Please open Router R1 and paste the output of `show ip route`."
USER: [Pastes show ip route]
NETSAGE: "I do not see a route for 192.168.30.0/24 in R1's routing table. Internal Python check confirms MISSING_ROUTE."
[HUMAN REVIEW GATE] -> ACCEPT
NETSAGE: "Apply this fix on R1: `configure terminal` -> `ip route 192.168.30.0 255.255.255.0 10.0.0.2` -> `end`"
USER: [Pastes ping output: Success rate is 100 percent (5/5)]
NETSAGE: "🎉 Case Verified & RESOLVED!"
```

### Scenario B: Duplicate IP Address
```
USER: "Two PCs keep disconnecting and the network is unstable."
NETSAGE: "This can happen with duplicate addressing. Please paste the IP configuration (`ipconfig`) of the affected PCs."
USER: "PC1 = 192.168.1.10, PC2 = 192.168.1.10"
NETSAGE: "Internal deterministic checker flags DUPLICATE_IP (192.168.1.10 assigned to both PC1 and PC2)."
[HUMAN REVIEW GATE] -> ACCEPT
NETSAGE: "Change PC2 IP address to 192.168.1.11 in Packet Tracer."
USER: [Submits ping verification]
NETSAGE: "🎉 Case Verified & RESOLVED!"
```
