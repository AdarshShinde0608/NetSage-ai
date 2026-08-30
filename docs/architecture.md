# 🏗️ NetSage AI — Revised AI-First Architecture

## 1. Executive Summary
NetSage AI is an evidence-driven conversational troubleshooting assistant for Cisco Packet Tracer lab networks. The assistant is the single user-facing entry point. Users do not need to know which Cisco commands to run or which diagnostic rule to select. NetSage asks targeted questions, requests specific evidence, invokes internal Python validation rules, synthesizes root cause diagnoses, and guides the operator through human review, fix, and verification.

---

## 2. Core Architectural Flow

```
USER
  │ (Natural Language Symptom)
  ▼
NETSAGE AI ASSISTANT (Conversational UI)
  │
  ├─► CONVERSATION MANAGER (Case State Machine)
  │
  ├─► EVIDENCE PLANNER ("What evidence is missing?")
  │       │
  │       ├─► Targeted Follow-up Questions (e.g. Gateway reachable?)
  │       └─► Specific Cisco Show Command Requests (e.g. show ip route)
  │
  ├─► EVIDENCE PARSER (CLI Normalization)
  │
  ├─► INTERNAL PYTHON RULE ENGINE (Deterministic Validators)
  │
  ├─► NETSAGE AI ENGINE (Gemini Schema-Constrained Diagnosis)
  │
  ├─► FINDING COMPARISON (AGREEMENT / PARTIAL / CONFLICT / INSUFFICIENT)
  │
  ├─► MANDATORY HUMAN REVIEW GATE (ACCEPT / EDIT / REJECT)
  │
  ├─► CISCO PACKET TRACER FIX GUIDANCE (Ordered IOS CLI commands)
  │
  ├─► POST-FIX VERIFICATION ENGINE (PASS / FAIL)
  │
  └─► CASE RESOLVED & RESPONSIBLE-AI AUDIT LOG
```

---

## 3. Case State Machine

```
NEW ──► UNDERSTANDING_SYMPTOM ──► COLLECTING_EVIDENCE ◄──► ANALYZING
                                           │
                                           ▼
                                 READY_FOR_HUMAN_REVIEW
                                           │
                        ┌──────────────────┼──────────────────┐
                        ▼                  ▼                  ▼
                    ACCEPTED             EDITED            REJECTED
                        │                  │                  │
                        └────────┬─────────┘                  │
                                 ▼                            ▼
                          FIX_IN_PROGRESS            COLLECTING_EVIDENCE
                                 │
                                 ▼
                             VERIFYING
                                 │
                                 ▼
                             RESOLVED
```

---

## 4. Backend Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/chat/start` | Create a new troubleshooting session |
| `POST` | `/api/chat/message` | Send user message or pasted CLI output |
| `POST` | `/api/evidence` | Ingest and normalize show command evidence |
| `POST` | `/api/analysis/next-question` | Generate the next evidence request |
| `POST` | `/api/analysis/diagnose` | Run AI + Python analysis when evidence is sufficient |
| `GET` | `/api/cases/{id}` | Retrieve case state and evidence |
| `POST` | `/api/cases/{id}/review` | Accept, edit, or reject recommendation |
| `POST` | `/api/cases/{id}/verification` | Submit post-fix verification evidence |
| `GET` | `/api/dashboard/summary` | Return dashboard metrics and audit summary |
