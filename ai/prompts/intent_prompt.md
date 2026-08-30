# Intent & Symptom Classification Prompt

Analyze the user's natural language network problem complaint and map it into candidate network fault domains.

## Expected Output Fields:
- `symptom_summary`: Concise 1-sentence summary of the reported symptom.
- `candidate_domains`: List of potential fault domains (e.g. `["Routing", "VLAN/Trunking", "Gateway", "IP Addressing", "Interface", "DHCP", "DNS", "ACL/Security", "NAT/PAT", "Wireless"]`).
- `initial_assessment`: Initial analysis of what layer or boundary might be failing.
- `recommended_first_step`: The single most informative check (e.g. "Ping local default gateway", "Check physical link status").
