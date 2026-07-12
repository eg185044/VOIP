"""Fire-and-forget SIP flood: blasts many INVITEs from one source as fast as
possible without waiting for responses, to actually spike pike's per-source
request rate (docker-compose demo's pike threshold: >30 reqs / 2s from one
IP). A serial request/response loop can't do this - it's bottlenecked by
each call's round-trip time, not representative of a real flood. Stdlib
only, reuses sip_client's message builder.
"""

import argparse
import socket
import sys
import uuid

sys.path.insert(0, "/tests/scenarios")
from sip_client import build_invite  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True)
    p.add_argument("--count", type=int, default=200)
    p.add_argument("--from-user", default="+19995550000")
    args = p.parse_args()

    host, _, port_s = args.target.partition(":")
    port = int(port_s or "5060")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", 0))
    local_port = sock.getsockname()[1]

    for _ in range(args.count):
        call_id = uuid.uuid4().hex
        branch = "z9hG4bK" + uuid.uuid4().hex[:16]
        msg = build_invite(
            host, port, args.from_user, "+15557654321", local_port, call_id, None, branch
        )
        sock.sendto(msg, (host, port))

    sock.close()
    print(f"sent {args.count} INVITEs to {args.target} as fast as possible")
    return 0


if __name__ == "__main__":
    sys.exit(main())
