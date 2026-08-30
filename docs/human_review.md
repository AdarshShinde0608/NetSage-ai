# NetSage AI — Human Review Layer (Section 10)

## 1. Safety Gate Requirement
Human review is a mandatory control gate. The human network administrator is the sole authority over whether an AI diagnosis and proposed fix are accepted, edited, or rejected.

---

## 2. Review Decisions

| Decision | When Applied | System Action |
|---|---|---|
| **ACCEPT** | Reviewer confirms AI diagnosis and Python findings are accurate. | Proceeds to simulator fix application & verification. |
| **EDIT** | Reviewer overrides or refines the root cause diagnosis. | Records original AI diagnosis, corrected diagnosis, and correction rationale in the Responsible-AI audit log. |
| **REJECT** | Reviewer determines diagnosis is invalid or evidence is insufficient. | Halts fix execution; prompts administrator for additional show commands. |

---

## 3. Human Review Contract (Section 10.1)
```json
{
  "case_id": "NET014",
  "decision": "EDITED",
  "original_diagnosis": "ACL blocking traffic",
  "final_diagnosis": "Interface on wrong subnet",
  "correction_reason": "show ip interface brief showed Gig0/1 configured on 192.168.30.2 instead of 192.168.20.0/24 subnet.",
  "reviewer": "Network Administrator",
  "timestamp": "2026-08-30T10:00:00Z"
}
```
