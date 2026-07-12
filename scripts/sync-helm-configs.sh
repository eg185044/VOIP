#!/usr/bin/env bash
# The Helm chart deploys the exact same Kamailio configs used and verified
# by the docker-compose demo (sbc/kamailio/*). Helm's .Files.Get can only
# read files inside the chart directory, so this script copies them in
# before `helm lint`/`helm template`/`helm package`. Run this after editing
# any sbc/kamailio/*/kamailio.cfg or dispatcher.list.
set -euo pipefail
cd "$(dirname "$0")/.."

for leg in ingress leg-a leg-b; do
    dest="deploy/helm/trust-mesh/files/${leg}"
    mkdir -p "$dest"
    cp "sbc/kamailio/${leg}/kamailio.cfg" "$dest/kamailio.cfg"
    cp "sbc/kamailio/${leg}/dispatcher.list" "$dest/dispatcher.list"
done

echo "Synced sbc/kamailio/{ingress,leg-a,leg-b} into deploy/helm/trust-mesh/files/"
