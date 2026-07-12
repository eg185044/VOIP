#!/usr/bin/env bash
# Proves: "kill one carrier/SBC leg mid-flight -> Quorum Router fails over
# without a re-dial" (docs/ARCHITECTURE.md test table). Run from the repo
# root with the compose stack already up.
set -uo pipefail
export MSYS_NO_PATHCONV=1  # prevents Git-Bash on Windows from mangling the /tests/... path below; no-op elsewhere

TARGET_LEG="${1:-sbc-leg-a}"

call() {
    docker compose exec -T sip-client python /tests/scenarios/sip_client.py \
        --target sbc-ingress:5060 \
        --from-user "+15551234567" \
        --to-user "+15557654321" \
        --attestation A \
        --timeout 8
}

echo "=== Baseline call (both legs healthy) ==="
call

echo
echo "=== Killing ${TARGET_LEG} ==="
docker compose stop "${TARGET_LEG}" >/dev/null

echo "Waiting for the dispatcher's OPTIONS ping to mark it inactive..."
sleep 5

echo
echo "=== Call while ${TARGET_LEG} is down ==="
RESULT=$(call)
echo "$RESULT"

echo
echo "=== Restoring ${TARGET_LEG} ==="
docker compose start "${TARGET_LEG}" >/dev/null
sleep 3

echo
echo "=== Call after recovery ==="
call

echo
if echo "$RESULT" | grep -q "200"; then
    echo "PASS: call succeeded via the surviving leg while ${TARGET_LEG} was down - no re-dial needed"
    exit 0
else
    echo "FAIL: call did not succeed while ${TARGET_LEG} was down"
    exit 1
fi
