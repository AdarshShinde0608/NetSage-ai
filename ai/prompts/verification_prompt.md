# Post-Fix Verification Prompt

Analyze the post-fix verification CLI output (e.g. `ping`, `show ip route`, `show ip interface brief`, `traceroute`) against the original symptom and applied fix.

## Output Schema:
```json
{
  "status": "PASS",
  "summary": "Ping from PC1 to Server 192.168.30.10 succeeded with 100% success rate (5/5).",
  "is_resolved": true,
  "verification_details": [
    "ICMP Echo Reply received from 192.168.30.10",
    "Route table contains active next-hop route"
  ]
}
```
