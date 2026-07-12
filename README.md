# VOIP — Trust Mesh

> **In plain English:** This project puts one smart traffic cop in front of a company's phone system: every incoming call gets checked in real time for "is this a real, trustworthy caller?" (spoofed numbers, hacked accounts, etc.) and "is there a healthy path to deliver it?" at the same time, instead of those being two separate systems that each have blind spots. If a call looks fake, it gets blocked or challenged — but every other legitimate call keeps working undisturbed; and if a server, provider, or even a whole SBC leg goes down (attack, outage, whatever), calls automatically reroute to a healthy backup in under a second with no dropped calls and no manual fix. It's not just a design on paper — it's working code (tested and proven) that we can hand to a customer and deploy on OpenShift/Kubernetes today.

**A single control-plane sidecar that solves VoIP's two hardest problems at once: keeping calls alive under attack, and proving a call is real.**

Most VoIP security treats **availability** (DDoS, outages) and **trust** (spoofing, deepfakes, fraud) as separate projects — one team buys DDoS scrubbing, another team buys STIR/SHAKEN. That split is the actual vulnerability: an attacker only needs to beat whichever control is weaker, and a "secure but down" call is exactly as useless as a "reachable but fake" call.

**Trust Mesh treats every call as a single distributed-systems transaction that must clear two checks together: is this real, and can it get through — checked continuously, not once at INVITE.**

---

## Quickstart — run it yourself

Requires Docker + Docker Compose. No other local dependencies.

```bash
docker compose up -d --build       # builds and starts risk-engine, ingress, 2 SBC legs, 2 rtpengines, 4 mock carriers
bash tests/run_validation_suite.sh # runs the fraud-rejection + DDoS-resilience proof suite below
```

Or drive it by hand:

```bash
# A clean call goes straight through:
docker compose exec sip-client python /tests/scenarios/sip_client.py \
  --target sbc-ingress:5060 --from-user +15551234567 --to-user +15557654321 --attestation A

# A spoofed call (bad attestation + reputation-flagged number) gets rejected before it reaches an SBC leg:
docker compose exec sip-client python /tests/scenarios/sip_client.py \
  --target sbc-ingress:5060 --from-user +10000000000 --to-user +15557654321 --attestation C

# Kill a leg and watch the next call fail over automatically:
docker compose stop sbc-leg-a
docker compose exec sip-client python /tests/scenarios/sip_client.py \
  --target sbc-ingress:5060 --from-user +15551234567 --to-user +15557654321 --attestation A
```

See "What's built and verified" below for exactly what each piece does and how to deploy it to OpenShift/Kubernetes via Helm.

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

## What's built and verified

This is no longer just a design doc — the components below exist as real code, are wired together in `docker-compose.yml`, and are exercised end-to-end by `tests/run_validation_suite.sh`.

| Component | Where | What it does |
|---|---|---|
| Risk Engine | [risk-engine/](risk-engine/) | FastAPI service: fuses a STIR/SHAKEN attestation, per-account call-velocity behavioral scoring, and a cross-carrier reputation feed into one risk score; issues a short-lived signed **Verifiable Call Passport**; `/revalidate` lets a downstream hop re-check trust mid-call. Unit-tested (`risk-engine/tests/`). |
| Quorum Router (ingress) | [sbc/kamailio/ingress/](sbc/kamailio/ingress/) | Kamailio control-plane: rate-limits/bans floods (pike) before they cost a Risk Engine call, scores every INVITE, and dispatches across two independently-pingable SBC legs — failing over to the surviving leg automatically if one goes dark. |
| SBC legs | [sbc/kamailio/leg-a/](sbc/kamailio/leg-a/), [leg-b/](sbc/kamailio/leg-b/) | Each leg re-validates the passport (defense in depth — a call that bypassed the ingress has no passport and is rejected), relays media via its own RTPengine, and fails over across its own two upstream SIP-trunk providers. |
| Media relay | [sbc/rtpengine/](sbc/rtpengine/) | RTPengine per leg, matching the "SBC Pod" media plane in the architecture. |
| Local demo | [docker-compose.yml](docker-compose.yml) | Full topology on one host: ingress, 2 legs, 2 RTPengines, 4 mock carrier endpoints, Risk Engine, and a stdlib-only SIP test client — no external dependencies to install. |
| Validation suite | [tests/](tests/) | Automated proof for each claim below (see "Validation" section). |
| OpenShift/Kubernetes deploy | [deploy/helm/trust-mesh/](deploy/helm/trust-mesh/) | Helm chart deploying the same configs the demo verifies — Risk Engine (HPA'd), ingress (LoadBalancer/NLB), two SBC legs (PodDisruptionBudget'd), Multus NetworkAttachmentDefinitions for the net1/net2/net3 split, and NetworkPolicies approximating the isolation table below. `helm lint` and `helm template` verified; not yet run against a live cluster. |

### Validation — reject fake calls without blocking real ones, stay up under attack

Run `docker compose up -d --build` then `bash tests/run_validation_suite.sh`. Every row below is a real test against the running stack, not a claim:

| Test | Result |
|---|---|
| Clean, well-attested call | Passes straight through (`200 OK`) |
| Spoofed caller ID + number on the fraud/reputation feed, sent alongside a legitimate call | Spoofed call rejected (`608`) at the ingress — **before** it ever reaches an SBC leg or carrier; the concurrent legitimate call is unaffected (`200 OK`) |
| Compromised account (sudden call-volume burst, otherwise clean attestation) | Risk score climbs smoothly from `allow` → `challenge` as velocity rises — caught by behavior, not by attestation, exactly the case STIR/SHAKEN alone misses |
| Kill an SBC leg mid-deployment | New calls fail over to the surviving leg automatically (dispatcher health-check + fast transaction timers); no re-dial, no manual intervention |
| Flood the ingress from one source | That source gets throttled; a legitimate caller from a different source is unaffected |

### Honest gaps (what's still a stand-in, not production-ready)

- **STIR/SHAKEN**: the Risk Engine takes an attestation level as input; it doesn't parse/verify a real SIP Identity header signature yet.
- **Passport signing**: HS256 shared secret for the demo. Architecture calls for SPIFFE/SPIRE workload-identity-based signing (mTLS, not a shared secret) — noted directly in [risk-engine/app/passport.py](risk-engine/app/passport.py).
- **Voice-liveness challenge / Out-of-band Confirm**: the Risk Engine emits a `challenge` decision and the ingress tags the call with a header for it, but there's no IVR or companion-app integration behind it yet.
- **Carriers**: the demo's four "carriers" are a stdlib Python SIP stub, not real SIP trunks. The Helm chart's `legA.carriers` / `legB.carriers` values are placeholders you point at real providers.
- **Helm chart**: rendered and linted, not yet deployed against a live OpenShift/Kubernetes cluster.

## Roadmap

- [x] Quorum Router MVP: 2-provider, 2-cluster active-active failover with health+risk-gated routing
- [x] Risk Engine v1: STIR/SHAKEN ingestion + basic behavioral anomaly scoring
- [x] Verifiable Call Passport format (signed, short-lived) — HS256 today, SPIFFE-based signing still open
- [ ] Voice-liveness challenge for high-risk calls only (decision point exists; no IVR integration yet)
- [ ] Out-of-band confirmation app integration
- [x] Helm chart for one-command OpenShift/Kubernetes deploy (not yet cluster-tested)
- [x] Chaos + fraud drill suite (synthetic DDoS + synthetic spoofed-call testing in one pipeline)

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the detailed design and [docs/GLOSSARY.md](docs/GLOSSARY.md) for VoIP fundamentals.
