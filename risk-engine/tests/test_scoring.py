from app.models import Attestation, CallScoreRequest, Decision
from app import scoring


def make_request(**overrides) -> CallScoreRequest:
    defaults = dict(
        call_id="call-1",
        **{"from": "+15551234567", "to": "+15557654321"},
        account_id="acct-1",
        source_ip="10.0.0.1",
        provider_leg="leg-a",
        attestation=Attestation.A,
        is_high_value=False,
    )
    defaults.update(overrides)
    return CallScoreRequest(**defaults)


def test_clean_call_with_full_attestation_is_allowed():
    req = make_request()
    risk_score, reasons = scoring.evaluate(req)
    assert scoring.decide(risk_score) == Decision.ALLOW
    assert risk_score < 0.30


def test_no_attestation_pushes_toward_challenge_or_reject():
    req = make_request(attestation=Attestation.NONE)
    risk_score, reasons = scoring.evaluate(req)
    assert scoring.decide(risk_score) != Decision.ALLOW
    assert any("stir_shaken_attestation" in r for r in reasons)


def test_known_bad_number_is_rejected_regardless_of_attestation():
    req = make_request(**{"from": "+10000000000"}, attestation=Attestation.A)
    risk_score, reasons = scoring.evaluate(req)
    assert scoring.decide(risk_score) == Decision.REJECT
    assert any("fraud/reputation feed" in r for r in reasons)


def test_call_velocity_burst_flags_compromised_account():
    # First several calls in the window are fine on their own...
    for i in range(3):
        req = make_request(call_id=f"call-{i}", **{"to": f"+1555000000{i}"})
        scoring.evaluate(req)

    # ...but a sudden burst well past the threshold should raise risk high
    # enough to no longer be a silent ALLOW, catching a compromised account
    # even though every individual call has a clean attestation.
    last_score = None
    for i in range(3, 15):
        req = make_request(call_id=f"call-{i}", **{"to": f"+1555000{i:04d}"})
        risk_score, reasons = scoring.evaluate(req)
        last_score = risk_score
    assert last_score > 0.30


def test_high_value_request_never_gets_silent_allow():
    req = make_request(attestation=Attestation.B, is_high_value=True)
    risk_score, reasons = scoring.evaluate(req)
    assert scoring.decide(risk_score) == Decision.CHALLENGE
    assert "high_value_request_requires_out_of_band_confirm" in reasons


def test_high_value_request_with_high_risk_still_rejects():
    req = make_request(
        **{"from": "+10000000000"}, attestation=Attestation.A, is_high_value=True
    )
    risk_score, reasons = scoring.evaluate(req)
    assert scoring.decide(risk_score) == Decision.REJECT


def test_legitimate_traffic_unaffected_by_a_concurrent_bad_call():
    bad_req = make_request(call_id="bad-call", **{"from": "+10000000000"})
    scoring.evaluate(bad_req)

    good_req = make_request(call_id="good-call", account_id="acct-2")
    risk_score, _ = scoring.evaluate(good_req)
    assert scoring.decide(risk_score) == Decision.ALLOW
