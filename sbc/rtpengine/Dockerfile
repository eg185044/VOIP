FROM debian:bookworm-slim

RUN apt-get update -qq && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
        rtpengine-daemon \
    && rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 2223/udp 30000-30100/udp

# No kernel table is configured, so rtpengine runs its userspace-only media
# relay path - fine for a demo; a production deploy would add the kernel
# module for the fast in-kernel forwarding path instead.
CMD ["/entrypoint.sh"]
