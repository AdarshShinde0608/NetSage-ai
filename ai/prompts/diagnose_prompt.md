# AI Diagnosis Prompt

Produce an evidence-grounded, schema-constrained root cause diagnosis based on collected CLI outputs, topology notes, and symptom description.

## Strict Requirements:
1. **Evidence Grounding**: Cite specific lines or missing items from the provided CLI outputs.
2. **Confidence**: Provide a numeric confidence score between 0.00 and 1.00.
3. **OSI Layer**: Classify into "Layer 1", "Layer 2", "Layer 3", "Layer 4", or "Layer 7".
4. **Severity**: "Critical", "High", "Medium", or "Low".
5. **Fix Guidance**: Provide ordered, human-executable Cisco IOS CLI configuration commands.

## Schema:
```json
{
  "case_id": "NET-001",
  "status": "READY_FOR_HUMAN_REVIEW",
  "root_cause": "Missing static route to remote network 192.168.30.0/24 on Router R1",
  "confidence": 0.94,
  "osi_layer": "Layer 3",
  "severity": "High",
  "evidence": [
    "show ip route output on R1 contains no entry for 192.168.30.0/24",
    "Ping from PC1 to local gateway 192.168.10.1 succeeds"
  ],
  "python_findings": [
    "MISSING_ROUTE"
  ],
  "next_command": "show ip route",
  "fix_steps": [
    "Enter configuration mode on R1: `configure terminal`",
    "Add static route: `ip route 192.168.30.0 255.255.255.0 10.0.0.2`",
    "Save configuration: `end` and `write memory`",
    "Run verification ping from PC1 to 192.168.30.10"
  ],
  "needs_more_information": false
}
```
