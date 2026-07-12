"""Proves: "behavioral score flags a compromised account before a human
notices" (docs/ARCHITECTURE.md test table).

Every call in this burst uses a clean STIR/SHAKEN attestation and a number
that isn't on any reputation feed - individually, each one looks fine. The
Risk Engine's behavioral signal is what has to catch the anomaly: a sudden
burst of call volume from one account. Hits the Risk Engine directly
(bypassing SIP) since that isolates the exact component responsible and
avoids the SIP-level nuance of a "challenge" decision not changing the
top-level response code. Stdlib only - runs inside the sip-client container.
"""

import json
import sys
import urllib.request
import uuid

RISK_ENGINE_URL = "http://risk-engine:8080/score"
# Unique per run: the Risk Engine's behavior store is in-memory and keyed by
# account_id, so a fixed id would accumulate call history across repeated
# test runs and start "hot" instead of demonstrating the escalation.
ACCOUNT_ID = f"compromised-acct-demo-{uuid.uuid4().hex[:8]}"
BURST_SIZE = 15


def score_call(to_number: str) -> dict:
    payload = {
        "call_id": uuid.uuid4().hex,
        "from": "+15559998888",
        "to": to_number,
        "account_id": ACCOUNT_ID,
        "source_ip": "10.0.0.99",
        "provider_leg": "leg-a",
        "attestation": "A",
    }
    req = urllib.request.Request(
        RISK_ENGINE_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read())


def main() -> int:
    print(f"=== Compromised account burst: {BURST_SIZE} calls from account={ACCOUNT_ID} ===")
    decisions = []
    for i in range(BURST_SIZE):
        result = score_call(to_number=f"+1555000{i:04d}")
        decisions.append(result["decision"])
        print(
            f"[{i + 1}/{BURST_SIZE}] risk_score={result['risk_score']:.3f} "
            f"decision={result['decision']:<10} reasons={result['reasons']}"
        )

    first_half_allowed = decisions[:3].count("allow") == 3
    escalated = decisions[-1] != "allow"

    print()
    if first_half_allowed and escalated:
        print("PASS: early calls allowed, burst escalated risk before a human would notice")
        return 0
    print("FAIL: expected early calls allowed and the burst to escalate away from 'allow'")
    return 1


if __name__ == "__main__":
    sys.exit(main())
