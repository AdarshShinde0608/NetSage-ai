# NetSage AI — AI Diagnosis Engine Design (Section 8)

## 1. Grounding Principles
The NetSage AI diagnosis engine is designed around three strict rules:
1. **Strict Evidence Citation**: The model must quote observable lines from the Cisco show output to justify its hypothesis.
2. **Schema Conformity**: Responses are strictly constrained to JSON adhering to `ai/schemas/diagnosis_schema.json`.
3. **Conservative Uncertainty Handling (Section 8.3)**:
   - When evidence is sufficient: Model outputs high confidence (0.85–0.98), root cause, citations, and exact Cisco IOS fix commands.
   - When evidence is insufficient/ambiguous: Model explicitly states uncertainty, sets confidence <= 0.60, and prescribes the `next_command` required to confirm the hypothesis.

---

## 2. AI Input & Output Contracts

### AI Input Contract (Section 8.1)
```json
{
  "case_id": "NET010",
  "device": "R1",
  "symptom": "PC cannot reach server 192.168.30.0/24",
  "topology": "PC1 -> SW1 -> R1 -> R2 -> Server1",
  "show_output": "show ip route:\nC 192.168.10.0/24 is directly connected\nC 10.0.0.0/30 is directly connected",
  "python_findings": [
    {
      "rule_id": "MISSING_ROUTE",
      "status": "FAIL",
      "severity": "HIGH"
    }
  ]
}
```

### AI Output Contract (Section 8.2)
```json
{
  "root_cause": "Missing static route to 192.168.30.0/24 on R1",
  "confidence": 0.94,
  "osi_layer": "Layer 3",
  "severity": "High",
  "evidence": [
    "show ip route lacks any route entry for destination network 192.168.30.0/24",
    "Only connected subnets 192.168.10.0/24 and 10.0.0.0/30 exist"
  ],
  "next_command": "show ip route",
  "fix_steps": [
    "ip route 192.168.30.0 255.255.255.0 10.0.0.2",
    "show ip route",
    "ping 192.168.30.10"
  ],
  "reasoning_summary": "R1 does not have a route to forward packets destined for 192.168.30.0/24, causing packets to be dropped at Layer 3. Adding the static route via R2 (10.0.0.2) restores reachability."
}
```
