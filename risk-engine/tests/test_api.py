from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_healthz():
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_score_endpoint_returns_passport_and_decision():
    resp = client.post(
        "/score",
        json={
            "call_id": "api-call-1",
            "from": "+15551234567",
            "to": "+15557654321",
            "account_id": "acct-api-1",
            "source_ip": "10.0.0.5",
            "provider_leg": "leg-a",
            "attestation": "A",
            "is_high_value": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "allow"
    assert body["call_id"] == "api-call-1"
    assert isinstance(body["passport"], str) and len(body["passport"]) > 0


def test_revalidate_round_trips_a_passport():
    score_resp = client.post(
        "/score",
        json={
            "call_id": "api-call-2",
            "from": "+15551234567",
            "to": "+15557654321",
            "account_id": "acct-api-2",
            "source_ip": "10.0.0.5",
            "provider_leg": "leg-b",
            "attestation": "A",
        },
    )
    passport_token = score_resp.json()["passport"]

    revalidate_resp = client.post(
        "/revalidate", json={"call_id": "api-call-2", "passport": passport_token}
    )
    assert revalidate_resp.status_code == 200
    body = revalidate_resp.json()
    assert body["still_trusted"] is True
    assert body["decision"] == "allow"


def test_revalidate_rejects_tampered_passport():
    resp = client.post(
        "/revalidate",
        json={"call_id": "api-call-3", "passport": "not-a-real-token"},
    )
    body = resp.json()
    assert body["still_trusted"] is False
    assert body["decision"] == "reject"
