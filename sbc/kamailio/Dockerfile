FROM debian:bookworm-slim

RUN apt-get update -qq && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
        kamailio \
        kamailio-extra-modules \
        kamailio-utils-modules \
        kamailio-json-modules \
        kamailio-secsipid-modules \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Config and dispatcher list are copied in at build time via the LEG build
# arg so ingress, leg-a, and leg-b all share this one image.
ARG LEG=leg-a
COPY ${LEG}/kamailio.cfg /etc/kamailio/kamailio.cfg
COPY ${LEG}/dispatcher.list /etc/kamailio/dispatcher.list

EXPOSE 5060/udp 5060/tcp

CMD ["kamailio", "-DD", "-E", "-f", "/etc/kamailio/kamailio.cfg"]
