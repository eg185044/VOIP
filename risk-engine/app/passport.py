"""Verifiable Call Passport: a short-lived signed token that travels with the
call across SBC hops (see docs/ARCHITECTURE.md).

Demo signs with a shared HS256 secret for simplicity. Production should issue
these off SPIFFE/SPIRE workload identity (mTLS-based, per ARCHITECTURE.md's
"Network isolation on OpenShift" section) instead of a shared secret, so a
compromised SBC leg can't forge passports for the others.
"""

import time

import jwt

from .config import PASSPORT_SIGNING_SECRET, PASSPORT_TTL_SECONDS, WORKLOAD_ID


def issue(call_id: str, risk_score: float, provider_leg: str) -> str:
    now = int(time.time())
    payload = {
        "call_id": call_id,
        "workload_id": WORKLOAD_ID,
        "provider_leg": provider_leg,
        "risk_score": risk_score,
        "issued_at": now,
        "exp": now + PASSPORT_TTL_SECONDS,
    }
    return jwt.encode(payload, PASSPORT_SIGNING_SECRET, algorithm="HS256")


def verify(token: str) -> dict | None:
    try:
        return jwt.decode(token, PASSPORT_SIGNING_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
