"""
API Integration Tests — NetSage AI (AI-First Conversational Architecture)
"""
import pytest
from fastapi.testclient import TestClient
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.main import app
from backend.database.database import init_db, seed_cases_from_csv, seed_responsible_ai_corrections

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    init_db()
    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "cases.csv")
    seed_cases_from_csv(csv_path)
    seed_responsible_ai_corrections()


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "AI-First" in data["architecture"]


def test_chat_start_and_message_flow():
    # 1. Start Session
    start_resp = client.post("/api/chat/start", json={
        "symptom": "PC1 cannot reach Server 192.168.30.10",
        "topology": "PC1 -> SW1 -> R1 -> R2 -> Server1"
    })
    assert start_resp.status_code == 200
    session = start_resp.json()
    case_id = session["case_id"]
    assert case_id is not None
    assert session["status"] == "UNDERSTANDING_SYMPTOM"

    # 2. User sends answer about gateway ping
    msg_resp = client.post("/api/chat/message", json={
        "case_id": case_id,
        "message": "Yes, gateway ping works."
    })
    assert msg_resp.status_code == 200
    data = msg_resp.json()
    assert data["status"] in ("COLLECTING_EVIDENCE", "READY_FOR_HUMAN_REVIEW")

    # 3. User pastes CLI output for show ip route
    route_cli = """
Codes: C - connected, S - static, R - RIP
Gateway of last resort is not set

C    192.168.10.0/24 is directly connected, GigabitEthernet0/0
C    10.0.0.0/30 is directly connected, GigabitEthernet0/1
"""
    cli_resp = client.post("/api/chat/message", json={
        "case_id": case_id,
        "message": route_cli,
        "command": "show ip route",
        "device": "R1"
    })
    assert cli_resp.status_code == 200
    diag_data = cli_resp.json()
    assert diag_data["status"] == "READY_FOR_HUMAN_REVIEW"
    assert "diagnosis" in diag_data

    # 4. Human Review Gate (ACCEPT)
    review_resp = client.post(f"/api/cases/{case_id}/review", json={
        "decision": "ACCEPTED",
        "reviewer": "Adarsh"
    })
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "FIX_IN_PROGRESS"

    # 5. Post-Fix Verification (PASS)
    verify_resp = client.post(f"/api/cases/{case_id}/verification", json={
        "command": "ping 192.168.30.10",
        "output": "Sending 5, 100-byte ICMP Echos to 192.168.30.10, timeout is 2 seconds:\n!!!!!\nSuccess rate is 100 percent (5/5)"
    })
    assert verify_resp.status_code == 200
    assert verify_resp.json()["result"] == "PASS"
    assert verify_resp.json()["status"] == "RESOLVED"


def test_dashboard_summary():
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total_cases"] >= 30
    assert "agreement_rate" in data
    assert data["ai_corrections_count"] >= 5


def test_evidence_normalization():
    payload = {
        "device": "R1",
        "command": "show ip interface brief",
        "output": "GigabitEthernet0/0 192.168.1.1 YES manual up up\nGigabitEthernet0/1 10.0.0.1 YES manual administratively down down"
    }
    response = client.post("/api/evidence/normalize", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["command_type"] == "show ip interface brief"
    assert len(data["parsed"]["interfaces"]) == 2
