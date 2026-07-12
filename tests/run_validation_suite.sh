#!/usr/bin/env bash
# Runs every test in the docs/ARCHITECTURE.md "Testing this design" table
# against the docker-compose demo and prints a pass/fail summary. Run from
# the repo root with the stack already up: `docker compose up -d --build`.
set -uo pipefail
export MSYS_NO_PATHCONV=1  # prevents Git-Bash on Windows from mangling /tests/... paths passed to docker; no-op elsewhere

cd "$(dirname "$0")/.."

declare -A RESULTS
run() {
    local name="$1"
    shift
    echo
    echo "############################################################"
    echo "# $name"
    echo "############################################################"
    if "$@"; then
        RESULTS["$name"]="PASS"
    else
        RESULTS["$name"]="FAIL"
    fi
}

run "Happy path"                 bash tests/scenarios/happy_path.sh
run "Spoofed vs legitimate call"  bash tests/fraud/spoofed_vs_legitimate.sh
run "Compromised account burst"  docker compose exec -T sip-client python /tests/fraud/compromised_account.py
run "Kill one SBC leg mid-flight" bash tests/chaos/kill_leg.sh sbc-leg-a
run "Synthetic DDoS flood"        bash tests/chaos/ddos_flood.sh 60

echo
echo "============================================================"
echo "SUMMARY"
echo "============================================================"
overall=0
for name in "Happy path" "Spoofed vs legitimate call" "Compromised account burst" \
            "Kill one SBC leg mid-flight" "Synthetic DDoS flood"; do
    status="${RESULTS[$name]}"
    printf '%-35s %s\n' "$name" "$status"
    [ "$status" = "PASS" ] || overall=1
done
exit $overall
