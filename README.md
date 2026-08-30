# 🌐 NetSage AI

> **Evidence-Driven Conversational Network Troubleshooting Assistant for Cisco Packet Tracer**
>
> An AI-first assistant where the human operator interacts exclusively through a conversational interface. NetSage dynamically determines missing evidence, asks targeted questions, requests specific Cisco show commands, invokes internal Python deterministic validators, synthesizes grounded root-cause diagnoses, enforces a mandatory human review gate, and guides Packet Tracer fix application and verification.

---

## 🏗️ Revised AI-First Architecture

```
USER (Natural Language Symptom)
  │
  ▼
NETSAGE AI ASSISTANT (Conversational UI)
  │
  ├─► CONVERSATION MANAGER (Case State Machine)
  ├─► EVIDENCE PLANNER ("What evidence is missing next?")
  ├─► EVIDENCE PARSER (CLI Normalization & Structuring)
  ├─► INTERNAL PYTHON RULE ENGINE (Deterministic Validators)
  ├─► NETSAGE AI ENGINE (Gemini Schema-Constrained Diagnosis)
  ├─► FINDING COMPARISON (AGREEMENT / PARTIAL / CONFLICT / INSUFFICIENT)
  ├─► MANDATORY HUMAN REVIEW GATE (ACCEPT / EDIT / REJECT)
  ├─► PACKET TRACER FIX GUIDANCE (Ordered IOS remediation commands)
  ├─► POST-FIX VERIFICATION (Live PASS / FAIL checking)
  └─► CASE RESOLUTION & RESPONSIBLE-AI AUDIT LOG
```

---

## ⚙️ Tech Stack

| Layer | Technology | Role |
|---|---|---|
| **Conversational Assistant** | Google Gemini (Flash / Pro) & React | Natural language interaction, prompt chaining, step-by-step guidance |
| **Internal Validators** | Python 3.10+ (ipaddress, regex) | Deterministic background verification of routes, VLANs, ACLs, interfaces, IP math |
| **Backend API** | Python & FastAPI | Session state machine, evidence ingestion, diagnostic consensus, verification |
| **Frontend UI** | React 18 (Vite) & Chart.js | Interactive troubleshooting chat, inline review gate, fix widgets, analytics |
| **Database & Audit** | SQLite | Case states, conversation messages, evidence records, human decisions, audit log |
| **Dataset & Labs** | 42 CCNA Cases & Packet Tracer Labs | Comprehensive CCNA network fault scenarios across 10 categories |

---

## 🚀 Quick Start

### 1. Configure Environment
```bash
cp .env.example .env
# Set GEMINI_API_KEY (optional, fallback synthesis is automatically supported)
```

### 2. Backend Server (FastAPI)
```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --reload --port 3001
# API docs available at: http://localhost:3001/docs
```

### 3. Frontend UI (React + Vite)
```bash
cd dashboard
npm install
npm run dev
# Open UI at: http://localhost:5173
```

### 4. Run Automated Test Suite
```bash
python -m pytest tests/ -v
# 36 automated unit & integration tests passing
```

---

## 🛡️ Responsible AI Governance

- **No Silent Auto-Execution**: NetSage never modifies router/switch configs automatically.
- **Mandatory Human Review Gate**: Every diagnosis must be explicitly ACCEPTED, EDITED, or REJECTED by the administrator.
- **Evidence Citation Requirement**: Diagnoses cite exact show command lines to prevent hallucinations.
- **Pre-Seeded Human Corrections**: 5 documented benchmark cases where human operators caught subtleties to override AI.
- **Post-Fix Verification**: Cases only transition to RESOLVED after verification ping or show command evidence confirms network recovery.
