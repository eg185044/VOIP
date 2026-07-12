# Trust Mesh — Architecture

## The problem this design targets

There is no single official ranking, but two problems dominate VoIP risk today:

1. **Loss of trust** — a technically valid call (correct SIP, valid TLS, encrypted SRTP, perfect audio) can still be a fake caller, a cloned voice, or a compromised account. STIR/SHAKEN authenticates the *number*, not the *human*.
2. **Availability under attack** — DDoS, carrier outages, or cluster failures can take down the SBC, DNS, or SIP trunk and stop all communication.

Traditional architectures solve these with two independent systems: a fraud/identity stack and a high-availability/DDoS-mitigation stack. **Trust Mesh merges them into one decision loop**, because the two failures are more dangerous together than apart — an attacker who can force a call onto a weaker, less-monitored path can also make a spoofed call harder to catch, and an attacker who has a trusted-looking number is far more damaging if they can also guarantee the call goes through.

## Golden rule (updated for 2026)

```
SIP starts the call.
RTP carries the voice.
The SBC protects the border.
The Trust Mesh proves the call deserves to be believed — and keeps it alive while doing so.
```

## Full call path

```
Caller
  │
  ▼
Trust Mesh Ingress (stateless control plane)
  │
  ├── Risk Engine ──────────────────────────────┐
  │     • STIR/SHAKEN attestation lookup         │
  │     • SIP account / behavioral anomaly score │
  │     • Voice-liveness challenge (high-risk     │
  │       calls only — unpredictable spoken/DTMF  │
  │       prompt that a replay/clone can't answer) │
  │     • Cross-carrier fraud/reputation feed      │
  │                                               │
  └── Quorum Router ──────────────────────────────┘
        • Health-checks all SBC legs across
          ≥2 SIP-trunk providers and ≥2
          OpenShift clusters/zones
        • Picks the leg(s) that are BOTH
          reachable and above the current
          risk threshold
        • Sub-second failover: standby legs
          are already warm, not cold-started
  │
  ▼
SBC Pod (per leg, identical shape)
  ├── eth0  = management (OVN-Kubernetes)
  ├── net1  = SIP signaling (Multus)
  ├── net2  = RTP media (Multus)
  └── net3  = carrier-facing, SR-IOV (low latency)
  │
  ▼
Carrier (SIP trunk provider) → PSTN / other network → Callee
```

## Verifiable Call Passport

Every call gets a short-lived, signed token at ingress:

```
{
  "call_id": "...",
  "workload_id": "spiffe://mesh/sbc-pod-a3",   # SPIFFE/SPIRE identity, not just an IP
  "stir_shaken_attestation": "A",
  "risk_score": 0.12,
  "issued_at": "...",
  "expires_at": "..."                            # seconds, not minutes
}
```

This token is re-validated at **every SBC hop**, not just the ingress SBC. If the risk score changes mid-call (e.g. a fraud feed flags the number a second later), a downstream hop can still act — mute, watermark, force a confirmation step, or gracefully degrade to a recorded/verified line — without dropping calls that remain trustworthy.

## Why quorum, not just "two SBCs"

A simple active/passive pair still has a single point of *decision*: one system decides whether the call is legitimate and whether the path is healthy. Trust Mesh requires **majority agreement across independently-operated legs** (different cloud, different carrier, different physical network) before a call is treated as fully trusted and routed. This means:

- A DDoS attack on one carrier/cluster cannot silently become a trust decision (the other legs are still scoring independently).
- A compromised or socially-engineered SBC policy on one leg gets outvoted rather than propagating.

## Network isolation on OpenShift

| Interface | Purpose | Minimum controls |
|---|---|---|
| `eth0` (OVN-Kubernetes) | Management, health checks, monitoring | Default-deny policy, RBAC, API auth only |
| `net1` (Multus) | SIP signaling | Provider allowlists, TLS/mTLS, rate limits, registration anomaly detection |
| `net2` (Multus) | RTP media | Dynamic SBC-controlled pinholes, expected IP/port validation, no open Internet |
| `net3` (SR-IOV) | Carrier-facing, low latency | VLAN/physical ACLs, dedicated firewalling |

Each interface is a separate security zone — compromising one must not grant access to another.

## Testing this design

| Test | Proves |
|---|---|
| Kill one carrier leg mid-call | Quorum Router fails over without a re-dial |
| Synthetic DDoS against one SBC/cluster | Other legs absorb load, call success rate holds |
| Spoofed caller ID / replayed voice sample | Risk Engine downgrades or challenges the call, doesn't silently connect it |
| Compromised SIP account behavior (unusual volume/destination) | Behavioral score flags it before a human notices |
| Full happy path | Registration → outbound → inbound → two-way audio → TLS → SRTP all pass together |

## What this does not claim to solve

Deepfake/voice-liveness detection is probabilistic and attackers adapt. For high-consequence requests (money, credentials, physical/operational commands), the Out-of-band Confirm step — an independent, attacker-uncontrolled channel — remains the backstop. No score alone should authorize those actions.
