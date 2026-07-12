# VOIP — Trust Mesh

**A single control-plane sidecar that solves VoIP's two hardest problems at once: keeping calls alive under attack, and proving a call is real.**

Most VoIP security treats **availability** (DDoS, outages) and **trust** (spoofing, deepfakes, fraud) as separate projects — one team buys DDoS scrubbing, another team buys STIR/SHAKEN. That split is the actual vulnerability: an attacker only needs to beat whichever control is weaker, and a "secure but down" call is exactly as useless as a "reachable but fake" call.

**Trust Mesh treats every call as a single distributed-systems transaction that must clear two checks together: is this real, and can it get through — checked continuously, not once at INVITE.**

---

## The idea, in one sentence

> Instead of one SBC guarding one path, run a **quorum of SBCs across providers and clouds** that only complete a call when a majority agree it is *both reachable and trustworthy* — so killing the call requires an attacker to defeat redundancy and identity at the same time, not just one of them.

---

## Architecture

```
                         ┌─────────────────────────────┐
                         │        TRUST MESH            │
                         │  (control plane, stateless)  │
                         │                               │
Caller ───INVITE────────▶│  Risk Engine   Quorum Router  │────────▶ Callee
                         │  (identity,    (picks N of M  │
                         │   behavior,     healthy SBC/  │
                         │   STIR/SHAKEN,  carrier paths, │
                         │   voice-liveness) live failover)│
                         └───────┬───────────────┬───────┘
                                 │               │
                     ┌───────────┘               └───────────┐
                     ▼                                        ▼
              SBC Pod (AWS/Cloud A)                    SBC Pod (OpenShift/Cloud B)
              eth0 mgmt · net1 SIP                      eth0 mgmt · net1 SIP
              net2 RTP  · net3 SR-IOV                   net2 RTP  · net3 SR-IOV
                     │                                        │
              Carrier 1 (SIP trunk)                    Carrier 2 (SIP trunk)
```

**Two failures, one mechanism:**

| Attack | What normally happens | What Trust Mesh does |
|---|---|---|
| DDoS floods one SBC/carrier | Call fails or degrades | Quorum Router already has ≥2 live legs across providers/clouds — silently reroutes in-flight, no re-dial |
| Spoofed / cloned voice, compromised SIP account | Call connects fine, sounds fine | Risk Engine scores the call in real time (STIR/SHAKEN attestation + account behavior + voice-liveness challenge); a low-trust call is downgraded — routed to a recorded/verified line, watermarked, or forced through a second-channel confirmation — **without dropping the legitimate calls around it** |

The point: **redundancy and identity share one decision loop.** A path that is available but unverified is treated the same as a path that is verified but unavailable — neither completes the call alone.

---

## Core components

1. **Quorum Router** — active-active mesh of SBCs across ≥2 SIP-trunk providers and ≥2 OpenShift clusters/zones. A call leg is only "chosen" if it's both healthy *and* passes the current risk threshold. Failover is sub-second because the alternate legs are already live, not cold-started.
2. **Risk Engine** — combines STIR/SHAKEN attestation, SIP account/behavioral anomaly scoring, and a lightweight voice-liveness challenge (an unpredictable spoken/DTMF challenge injected for high-risk calls only) into one score per call, refreshed mid-call, not just at setup.
3. **Verifiable Call Passport** — a short-lived, signed token (SPIFFE/SPIRE-style workload identity + call risk score) that travels with the call across SBC hops, so every hop — not just the ingress SBC — can check "should this call still be trusted?"
4. **Out-of-band Confirm** — for high-risk requests only (money, credentials, physical actions), the callee's app gets a one-tap independent confirmation over a channel the attacker doesn't control. Cheap, rare, and only triggered when the score demands it — so it never taxes normal calls.

---

## Why this is out-of-the-box

Existing tools solve these as two purchases: DDoS scrubbing/SBC HA on one side, STIR/SHAKEN/fraud analytics on the other. **Trust Mesh merges them into one scoring/routing decision**, so:

- An attacker who compromises a carrier can't also silently win on trust — the other legs are still scoring independently.
- An attacker who spoofs identity can't hide behind "the call quality is perfect" — routing health and identity confidence are evaluated together, every call, continuously.
- It bolts onto **existing SBCs/PBXs** as a sidecar control plane — no rip-and-replace.

> Design goal: reject fake calls without blocking real ones, and keep real calls working even while under attack.

---

## Runs on OpenShift

Each SBC pod carries separate interfaces so an attack or compromise on one plane can't reach another:

```
SBC Pod
├── eth0 = management        (OVN-Kubernetes)
├── net1 = SIP signaling     (Multus)
├── net2 = RTP media         (Multus)
└── net3 = carrier / SR-IOV  (low-latency direct NIC)
```

Workload identity for the Risk Engine and Quorum Router is issued via SPIFFE/SPIRE (OpenShift Zero Trust Workload Identity Manager), so services trust each other by verified identity, not by IP address or shared secret.

---

## Roadmap

- [ ] Quorum Router MVP: 2-provider, 2-cluster active-active failover with health+risk-gated routing
- [ ] Risk Engine v1: STIR/SHAKEN ingestion + basic behavioral anomaly scoring
- [ ] Verifiable Call Passport format (SPIFFE-based, signed, short-lived)
- [ ] Voice-liveness challenge for high-risk calls only
- [ ] Out-of-band confirmation app integration
- [ ] Helm chart / OpenShift Operator for one-command deploy
- [ ] Chaos + fraud drill suite (synthetic DDoS + synthetic spoofed-call testing in one pipeline)

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the detailed design and [docs/GLOSSARY.md](docs/GLOSSARY.md) for VoIP fundamentals.
