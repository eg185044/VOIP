#!/bin/sh
# rtpengine needs a concrete local IP for its --interface (used to build the
# SDP it hands back), which we only know once the container is actually
# running - resolve it here rather than hardcoding it in the image.
set -e
LOCAL_IP="$(hostname -i | awk '{print $1}')"
exec rtpengine \
    --interface="${LOCAL_IP}" \
    --listen-ng=0.0.0.0:2223 \
    --port-min=30000 \
    --port-max=30100 \
    --log-stderr \
    --foreground
