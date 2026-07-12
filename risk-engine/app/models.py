from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Attestation(str, Enum):
    """STIR/SHAKEN attestation level. See RFC 8588 / ATIS-1000074."""

    A = "A"  # full attestation: verified subscriber, verified number
    B = "B"  # partial attestation: verified subscriber, unverified number
    C = "C"  # gateway attestation: no verification of origin
    NONE = "none"  # no STIR/SHAKEN identity header present at all


class Decision(str, Enum):
    ALLOW = "allow"
    CHALLENGE = "challenge"  # voice-liveness / out-of-band confirm required
    REJECT = "reject"  # downgrade to recorded/verified line, do not connect


class CallScoreRequest(BaseModel):
    call_id: str
    from_number: str = Field(..., alias="from")
    to_number: str = Field(..., alias="to")
    account_id: str
    source_ip: str
    provider_leg: str  # e.g. "leg-a", "leg-b" - which SBC/carrier path this arrived on
    attestation: Attestation = Attestation.NONE
    is_high_value: bool = False  # money/credential/physical-action request

    model_config = {"populate_by_name": True}


class CallScoreResponse(BaseModel):
    call_id: str
    risk_score: float
    decision: Decision
    reasons: list[str]
    passport: str  # signed, short-lived Verifiable Call Passport (JWT)
    provider_leg: str


class RevalidateRequest(BaseModel):
    call_id: str
    passport: str


class RevalidateResponse(BaseModel):
    call_id: str
    still_trusted: bool
    risk_score: float
    decision: Decision
    reasons: list[str]
