#!/usr/bin/env bash
# Full happy path: a clean, well-attested call should sail through
# ingress -> Risk Engine -> Quorum Router -> an SBC leg -> rtpengine ->
# carrier and come back 200 OK. Run from the repo root with the compose
# stack already up (`docker compose up -d`).
set -euo pipefail
export MSYS_NO_PATHCONV=1  # prevents Git-Bash on Windows from mangling the /tests/... path below; no-op elsewhere

echo "=== Happy path: clean call, attestation=A ==="
docker compose exec -T sip-client python /tests/scenarios/sip_client.py \
    --target sbc-ingress:5060 \
    --from-user "+15551234567" \
    --to-user "+15557654321" \
    --attestation A \
    --timeout 6
