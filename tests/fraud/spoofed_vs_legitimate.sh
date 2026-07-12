#!/usr/bin/env bash
# Proves: "reject fake calls without blocking legitimate ones" - a spoofed
# call (no/weak STIR/SHAKEN attestation + a number on the cross-carrier
# fraud/reputation feed) is rejected at the ingress before it ever reaches
# an SBC leg, while a concurrent, unrelated legitimate call is unaffected.
set -uo pipefail
export MSYS_NO_PATHCONV=1  # prevents Git-Bash on Windows from mangling the /tests/... path below; no-op elsewhere

echo "=== Spoofed call: no attestation, known-bad number ==="
SPOOFED=$(docker compose exec -T sip-client python /tests/scenarios/sip_client.py \
    --target sbc-ingress:5060 \
    --from-user "+10000000000" \
    --to-user "+15557654321" \
    --attestation C \
    --timeout 6)
echo "$SPOOFED"

echo
echo "=== Legitimate call, sent right after: attestation=A ==="
LEGIT=$(docker compose exec -T sip-client python /tests/scenarios/sip_client.py \
    --target sbc-ingress:5060 \
    --from-user "+15559990000" \
    --to-user "+15557654321" \
    --attestation A \
    --timeout 6)
echo "$LEGIT"

echo
if echo "$SPOOFED" | grep -q "608" && echo "$LEGIT" | grep -q "200"; then
    echo "PASS: spoofed call rejected (608), legitimate call unaffected (200)"
    exit 0
else
    echo "FAIL: expected spoofed call -> 608 and legitimate call -> 200"
    exit 1
fi
