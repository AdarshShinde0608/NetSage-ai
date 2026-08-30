# Next Question & Evidence Planning Prompt

Based on the known symptom, collected evidence so far, and current candidate hypotheses, determine what single high-value evidence or clarification is needed next to separate hypotheses.

## Guidelines:
1. **Prefer High-Value Tests**:
   - If gateway reachability is unknown → Ask if host can ping its default gateway.
   - If gateway is reachable but remote subnet fails → Ask for router routing table (`show ip route`) or interface ACLs.
   - If interface link is suspected down → Ask for `show ip interface brief`.
   - If IP conflict suspected → Ask for IP configuration of affected endpoints.
   - If VLAN isolation suspected → Ask for `show vlan brief` or `show interfaces trunk`.
2. **Do Not Overwhelm**: Request only ONE piece of evidence or command output at a time.
3. If sufficient evidence has already been collected to definitively isolate the root cause, flag `has_sufficient_evidence: true` and leave `next_question` empty.

## JSON Schema Requirement:
```json
{
  "has_sufficient_evidence": false,
  "rationale": "Gateway connectivity works, need to inspect routing table on R1.",
  "target_device": "R1",
  "suggested_command": "show ip route",
  "question_text": "Please open Router R1 and paste the output of `show ip route`."
}
```
