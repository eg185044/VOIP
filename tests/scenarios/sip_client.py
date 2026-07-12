"""Minimal SIP UAC used to drive the Trust Mesh demo and validation suite.

Sends a bare INVITE (optionally with an X-STIR-Attestation header, to
exercise the Risk Engine) at a target host:port and prints the final
response status. Stdlib only, no dependencies, so it runs in any bare
python:3-slim container alongside the rest of the demo.
"""

import argparse
import random
import socket
import sys
import time
import uuid


def build_invite(
    target_host: str,
    target_port: int,
    from_user: str,
    to_user: str,
    local_port: int,
    call_id: str,
    attestation: str | None,
    branch: str,
) -> bytes:
    lines = [
        f"INVITE sip:{to_user}@{target_host}:{target_port} SIP/2.0",
        f"Via: SIP/2.0/UDP 0.0.0.0:{local_port};branch={branch}",
        "Max-Forwards: 70",
        f"From: <sip:{from_user}@trust-mesh-demo>;tag={uuid.uuid4().hex[:8]}",
        f"To: <sip:{to_user}@{target_host}:{target_port}>",
        f"Call-ID: {call_id}",
        "CSeq: 1 INVITE",
        f"Contact: <sip:{from_user}@0.0.0.0:{local_port}>",
    ]
    if attestation:
        lines.append(f"X-STIR-Attestation: {attestation}")
    sdp = (
        "v=0\r\n"
        "o=- 0 0 IN IP4 0.0.0.0\r\n"
        "s=-\r\n"
        "c=IN IP4 0.0.0.0\r\n"
        "t=0 0\r\n"
        "m=audio 40000 RTP/AVP 0\r\n"
        "a=rtpmap:0 PCMU/8000\r\n"
    )
    lines.append("Content-Type: application/sdp")
    lines.append(f"Content-Length: {len(sdp)}")
    lines.append("")
    lines.append(sdp)
    return ("\r\n".join(lines)).encode()


def send_invite(
    target: str,
    from_user: str,
    to_user: str,
    attestation: str | None,
    timeout: float,
) -> tuple[str, float]:
    host, _, port_s = target.partition(":")
    port = int(port_s or "5060")
    local_port = random.randint(20000, 60000)
    call_id = uuid.uuid4().hex
    branch = "z9hG4bK" + uuid.uuid4().hex[:16]

    msg = build_invite(host, port, from_user, to_user, local_port, call_id, attestation, branch)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", local_port))
    sock.settimeout(timeout)

    start = time.time()
    sock.sendto(msg, (host, port))

    last_status = "NO_RESPONSE"
    try:
        while True:
            data, _ = sock.recvfrom(65535)
            first_line = data.decode(errors="replace").split("\r\n", 1)[0]
            last_status = first_line
            if " 100 " not in first_line and " 180 " not in first_line and " 183 " not in first_line:
                break
    except socket.timeout:
        pass
    finally:
        sock.close()

    elapsed = time.time() - start
    return last_status, elapsed


def main() -> int:
    p = argparse.ArgumentParser(description="Trust Mesh demo SIP test client")
    p.add_argument("--target", required=True, help="host:port of the ingress or a leg")
    p.add_argument("--from-user", default="+15551234567")
    p.add_argument("--to-user", default="+15557654321")
    p.add_argument("--attestation", default=None, choices=["A", "B", "C", None])
    p.add_argument("--timeout", type=float, default=3.0)
    p.add_argument("--count", type=int, default=1, help="number of INVITEs to send")
    p.add_argument("--interval", type=float, default=0.0, help="seconds between INVITEs")
    args = p.parse_args()

    exit_code = 0
    for i in range(args.count):
        status, elapsed = send_invite(
            args.target, args.from_user, args.to_user, args.attestation, args.timeout
        )
        print(f"[{i + 1}/{args.count}] {status.strip()}  ({elapsed:.2f}s)")
        if "200" not in status and args.count == 1:
            exit_code = 1
        if args.interval:
            time.sleep(args.interval)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
