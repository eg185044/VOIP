"""Minimal SIP UAS standing in for a carrier/PSTN termination point.

Not a real telephony stack - just enough SIP (INVITE -> 100/180/200 with a
throwaway SDP body, OPTIONS -> 200, BYE -> 200) to let the Trust Mesh demo
exercise a full call leg end-to-end and to answer the dispatcher module's
OPTIONS health pings from the SBC legs. Stdlib only, no dependencies.
"""

import os
import re
import socket
import sys
import time

NAME = os.environ.get("CARRIER_NAME", "mock-carrier")
LISTEN_PORT = int(os.environ.get("LISTEN_PORT", "5080"))
RTP_PORT = int(os.environ.get("RTP_PORT", "40000"))
FAIL_MODE = os.environ.get("FAIL_MODE", "")  # "drop" = never respond, used by chaos tests


def parse_headers(lines: list[str]) -> dict[str, str]:
    headers: dict[str, str] = {}
    for line in lines:
        if ":" not in line:
            continue
        name, _, value = line.partition(":")
        headers[name.strip()] = value.strip()
    return headers


def local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def build_response(status_line: str, req_lines: list[str], headers: dict[str, str],
                    my_ip: str, with_to_tag: bool, body: str = "") -> bytes:
    via_lines = [l for l in req_lines if l.lower().startswith("via:")]
    to_header = headers.get("To", "")
    if with_to_tag and "tag=" not in to_header:
        to_header = f"{to_header};tag=carrier-{int(time.time() * 1000) % 100000}"

    resp = [status_line]
    resp.extend(via_lines)
    resp.append(f"From: {headers.get('From', '')}")
    resp.append(f"To: {to_header}")
    resp.append(f"Call-ID: {headers.get('Call-ID', '')}")
    resp.append(f"CSeq: {headers.get('CSeq', '')}")
    resp.append(f"Contact: <sip:{NAME}@{my_ip}:{LISTEN_PORT}>")
    if body:
        resp.append("Content-Type: application/sdp")
        resp.append(f"Content-Length: {len(body)}")
    else:
        resp.append("Content-Length: 0")
    resp.append("")
    resp.append(body)
    return ("\r\n".join(resp)).encode()


def build_sdp(my_ip: str) -> str:
    return (
        "v=0\r\n"
        f"o=- 0 0 IN IP4 {my_ip}\r\n"
        "s=-\r\n"
        f"c=IN IP4 {my_ip}\r\n"
        "t=0 0\r\n"
        f"m=audio {RTP_PORT} RTP/AVP 0\r\n"
        "a=rtpmap:0 PCMU/8000\r\n"
        "a=sendrecv\r\n"
    )


def main() -> None:
    my_ip = local_ip()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", LISTEN_PORT))
    print(f"[{NAME}] listening on udp {my_ip}:{LISTEN_PORT} (fail_mode={FAIL_MODE!r})", flush=True)

    while True:
        data, addr = sock.recvfrom(65535)
        try:
            text = data.decode(errors="replace")
        except Exception:
            continue

        lines = text.split("\r\n")
        if not lines or not lines[0]:
            continue
        first_line = lines[0]
        headers = parse_headers(lines[1:])

        if FAIL_MODE == "drop":
            print(f"[{NAME}] FAIL_MODE=drop, ignoring {first_line}", flush=True)
            continue

        if first_line.startswith("INVITE"):
            print(f"[{NAME}] INVITE call-id={headers.get('Call-ID')}", flush=True)
            sock.sendto(build_response("SIP/2.0 100 Trying", lines, headers, my_ip, False), addr)
            sock.sendto(build_response("SIP/2.0 180 Ringing", lines, headers, my_ip, True), addr)
            time.sleep(0.05)
            sock.sendto(
                build_response("SIP/2.0 200 OK", lines, headers, my_ip, True, build_sdp(my_ip)),
                addr,
            )
        elif first_line.startswith("OPTIONS"):
            sock.sendto(build_response("SIP/2.0 200 OK", lines, headers, my_ip, False), addr)
        elif first_line.startswith("BYE"):
            print(f"[{NAME}] BYE call-id={headers.get('Call-ID')}", flush=True)
            sock.sendto(build_response("SIP/2.0 200 OK", lines, headers, my_ip, False), addr)
        elif first_line.startswith("ACK"):
            pass
        else:
            sock.sendto(build_response("SIP/2.0 200 OK", lines, headers, my_ip, False), addr)


if __name__ == "__main__":
    sys.exit(main())
