# NetSage AI — Diagnosis Prompt Template

Analyze the following network troubleshooting case and return a JSON diagnosis.

## Case Information
- **Case ID**: {{case_id}}
- **Category**: {{category}}
- **Severity**: {{severity}}

## Symptom
{{symptom}}

## Network Topology
{{topology}}

## Show Command Evidence
```
{{show_output}}
```

## Python Rule Engine Findings
{{python_findings}}

## Required JSON Response Schema
Return ONLY valid JSON in this exact format:

```json
{
  "root_cause": "Brief description of the root cause",
  "confidence": 0.91,
  "osi_layer": "Layer 2 / Layer 3 / Layer 4 / Layer 7",
  "severity": "High / Medium / Low / Critical",
  "evidence": [
    "Specific line from show output that proves the diagnosis",
    "Another piece of evidence"
  ],
  "python_findings": [
    "Finding from Python rule engine"
  ],
  "next_command": "show ip route",
  "fix_steps": [
    "Step 1: specific CLI command or action",
    "Step 2: verification step"
  ],
  "reasoning_summary": "One paragraph explaining the logical chain from symptoms to root cause using the evidence."
}
```

Important:
- confidence must be a float between 0.0 and 1.0
- evidence must quote actual lines from the show output above
- fix_steps must be specific Cisco IOS commands or actions
- Return ONLY the JSON object — no markdown, no preamble
