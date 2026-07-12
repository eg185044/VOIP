"""Fuses STIR/SHAKEN, behavioral, and reputation signals into one risk score
and maps that score to a routing decision.

This is the heart of "reject fake calls without blocking legitimate ones":
instead of a single hard gate, low-risk calls pass untouched, mid-risk calls
get a cheap out-of-band/voice-liveness challenge instead of an outright
block, and only high-risk calls are downgraded. Legitimate traffic around a
bad call is never collaterally dropped.
"""

from . import behavior, reputation, stir_shaken
from .config import ALLOW_BELOW, REJECT_AT_OR_ABOVE
from .models import CallScoreRequest, Decision

# Signal weights - STIR/SHAKEN, behavioral anomaly, cross-carrier reputation.
# Reputation is authoritative (a hard hit dominates) so it is applied as a
# floor rather than a weighted blend.
_WEIGHT_STIR_SHAKEN = 0.5
_WEIGHT_BEHAVIOR = 0.5


def evaluate(req: CallScoreRequest) -> tuple[float, list[str]]:
    reasons: list[str] = []

    stir_risk, stir_reason = stir_shaken.score(req.attestation)
    if stir_reason:
        reasons.append(stir_reason)

    behavior_risk, behavior_reason = behavior.store.record_and_score(
        req.account_id, req.to_number
    )
    if behavior_reason:
        reasons.append(behavior_reason)

    reputation_risk, reputation_reason = reputation.score(req.from_number)
    if reputation_reason:
        reasons.append(reputation_reason)

    blended = _WEIGHT_STIR_SHAKEN * stir_risk + _WEIGHT_BEHAVIOR * behavior_risk
    combined = max(blended, reputation_risk)

    if req.is_high_value:
        # High-value requests (money/credentials/physical actions) never
        # resolve to a silent ALLOW no matter how clean the signals look -
        # floor them at CHALLENGE so the Out-of-band Confirm step in
        # ARCHITECTURE.md always runs. If underlying risk is already high,
        # that takes precedence and pushes straight to REJECT.
        combined = max(combined, ALLOW_BELOW)
        reasons.append("high_value_request_requires_out_of_band_confirm")

    return round(min(combined, 1.0), 4), reasons


def decide(risk_score: float) -> Decision:
    if risk_score >= REJECT_AT_OR_ABOVE:
        return Decision.REJECT
    if risk_score >= ALLOW_BELOW:
        return Decision.CHALLENGE
    return Decision.ALLOW
