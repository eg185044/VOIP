#!/usr/bin/env bash
# Proves: "synthetic DDoS against the ingress -> other traffic's success
# rate holds" (docs/ARCHITECTURE.md test table). The flood and the
# legitimate check come from two different containers (two different
# source IPs) so this demonstrates what pike actually protects: the
# ingress's capacity and the *other* callers, not the offending IP's own
# follow-up traffic (which pike continues to correctly throttle).
set -uo pipefail
export MSYS_NO_PATHCONV=1  # prevents Git-Bash on Windows from mangling the /tests/... path below; no-op elsewhere

FLOOD_COUNT="${1:-200}"

echo "=== Baseline: legitimate call before the flood ==="
docker compose exec -T sip-client python /tests/scenarios/sip_client.py \
    --target sbc-ingress:5060 --from-user "+15551234567" --to-user "+15557654321" \
    --attestation A --timeout 6

echo
echo "=== Flooding ingress with ${FLOOD_COUNT} fire-and-forget INVITEs, then re-checking the SAME source ==="
# Both the flood and the same-source follow-up run inside one ephemeral
# container, so they share one source IP - proving pike bans *that* IP
# while leaving everyone else alone.
FLOOD_SOURCE_CHECK=$(docker compose run --rm -T sip-client sh -c "
    python /tests/chaos/flood_sender.py --target sbc-ingress:5060 --count ${FLOOD_COUNT} --from-user '+19995550000' &&
    python /tests/scenarios/sip_client.py --target sbc-ingress:5060 --from-user '+19995550000' --to-user '+15557654321' --timeout 3
" 2>&1) || true
echo "$FLOOD_SOURCE_CHECK"

echo
echo "=== Legitimate call from a different source, right after the flood ==="
LEGIT=$(docker compose exec -T sip-client python /tests/scenarios/sip_client.py \
    --target sbc-ingress:5060 --from-user "+15551234567" --to-user "+15557654321" \
    --attestation A --timeout 6)
echo "$LEGIT"

echo
if echo "$FLOOD_SOURCE_CHECK" | grep -q "NO_RESPONSE" && echo "$LEGIT" | grep -q "200"; then
    echo "PASS: flooding source got throttled (NO_RESPONSE), unrelated caller's traffic succeeded"
    exit 0
else
    echo "FAIL: expected the flooding source to be throttled and the other caller unaffected"
    exit 1
fi
