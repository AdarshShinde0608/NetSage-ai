# NetSage AI — 5 to 10 Minute Demo Script & Presentation Guide

This guide outlines a step-by-step presentation script to demonstrate NetSage AI for lab evaluation or video recording.

---

## 🎬 Demo Video Timeline (5–10 Minutes)

### Phase 1: System Overview & Architecture (1–2 mins)
- **Goal**: Explain the core problem NetSage AI solves.
- **Key Talking Points**:
  1. Junior network engineers struggle to connect symptoms to root causes.
  2. NetSage AI combines deterministic **Python Rule Engine checks** with **Google Gemini AI diagnosis**.
  3. Enforces the **Responsible AI Safety Rule**: A human reviewer MUST review every diagnosis before any fix is applied.

---

### Phase 2: Live `.pkt` File Upload & Auto-Diagnosis (2–3 mins)
- **Action**: Open [http://localhost:5173/pkt-upload](http://localhost:5173/pkt-upload).
- **Steps**:
  1. Select or drag-and-drop a broken Packet Tracer file (e.g. `scenario.pkt`).
  2. Click **"🔍 Analyze .pkt File"**.
  3. Show the extracted topology, reconstructed `show ip interface brief` / `show ip route` command output, Python rule engine findings, and Gemini AI diagnosis.

---

### Phase 3: Human Review & Responsible AI Log (2 mins)
- **Action**: Open [http://localhost:5173/review](http://localhost:5173/review).
- **Steps**:
  1. Demonstrate reviewing a diagnosis with **ACCEPT**, **EDIT**, or **REJECT**.
  2. Show how human corrections generate an audit trail.
  3. Open [http://localhost:5173/responsible-ai](http://localhost:5173/responsible-ai) to show the 5 documented cases where the AI answer was corrected by a human.

---

### Phase 4: Auto-Remediation & Verification (2 mins)
- **Action**: Click **"⚡ Apply Fix & Download Fixed .pkt"** on the `.pkt` Handler page.
- **Steps**:
  1. Show the patched `*_fixed.pkt` file automatically downloading.
  2. Record the post-fix verification result (Ping result, Route present, Network Status = `RESOLVED`).

---

### Phase 5: Dashboard Analytics & AI Assistant (1 min)
- **Action**: Open [http://localhost:5173/](http://localhost:5173/) and [http://localhost:5173/assistant](http://localhost:5173/assistant).
- **Steps**:
  1. Show issue breakdown charts, severity breakdown, and AI vs Human agreement rates on the dashboard.
  2. Ask the AI Assistant a question to demonstrate dark-mode CLI code box rendering and copy buttons.
