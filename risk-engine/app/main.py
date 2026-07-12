import json

from fastapi import FastAPI, Request

from . import passport, scoring
from .models import (
    CallScoreRequest,
    CallScoreResponse,
    Decision,
    RevalidateRequest,
    RevalidateResponse,
)

app = FastAPI(title="Trust Mesh Risk Engine", version="0.1.0")


async def _parse_json_body(request: Request) -> dict:
    """Parse the request body as JSON regardless of Content-Type.

    Kamailio's http_client module always sends
    application/x-www-form-urlencoded for http_client_query(), and FastAPI's
    automatic Pydantic body-binding only JSON-decodes when Content-Type is
    application/json - so SBC callers would otherwise get a 422 on a
    perfectly valid JSON body. Parsing manually decouples us from a header
    a well-behaved caller has no easy way to control.
    """
    return json.loads(await request.body())


@app.get("/healthz")
def healthz():
    """Liveness/readiness probe. Also what the Quorum Router polls to decide
    whether this Risk Engine replica counts toward quorum."""
    return {"status": "ok"}


@app.post("/score", response_model=CallScoreResponse)
async def score_call(request: Request) -> CallScoreResponse:
    req = CallScoreRequest.model_validate(await _parse_json_body(request))
    risk_score, reasons = scoring.evaluate(req)
    decision = scoring.decide(risk_score)
    token = passport.issue(req.call_id, risk_score, req.provider_leg)
    return CallScoreResponse(
        call_id=req.call_id,
        risk_score=risk_score,
        decision=decision,
        reasons=reasons,
        passport=token,
        provider_leg=req.provider_leg,
    )


@app.post("/revalidate", response_model=RevalidateResponse)
async def revalidate(request: Request) -> RevalidateResponse:
    """Called mid-call by a downstream SBC hop to re-check a passport issued
    earlier in the call. If a fraud feed flags the number after setup, this
    lets a downstream hop mute/downgrade without dropping calls that remain
    trustworthy (see ARCHITECTURE.md: "Verifiable Call Passport")."""
    req = RevalidateRequest.model_validate(await _parse_json_body(request))
    claims = passport.verify(req.passport)
    if claims is None or claims.get("call_id") != req.call_id:
        return RevalidateResponse(
            call_id=req.call_id,
            still_trusted=False,
            risk_score=1.0,
            decision=Decision.REJECT,
            reasons=["passport_invalid_or_expired"],
        )

    risk_score = claims["risk_score"]
    decision = scoring.decide(risk_score)
    return RevalidateResponse(
        call_id=req.call_id,
        still_trusted=decision != Decision.REJECT,
        risk_score=risk_score,
        decision=decision,
        reasons=[] if decision == Decision.ALLOW else ["risk_score_from_passport"],
    )
