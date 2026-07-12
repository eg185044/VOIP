import os

# Decision thresholds on the combined 0.0 (trusted) - 1.0 (fraudulent) risk score.
# A call under ALLOW_BELOW passes untouched. A call at/above REJECT_AT_OR_ABOVE
# is downgraded to a recorded/verified line. Everything in between gets a
# voice-liveness / out-of-band challenge instead of an outright block, which is
# the mechanism that lets us reject fake calls without blocking legitimate ones.
ALLOW_BELOW = float(os.getenv("RISK_ALLOW_BELOW", "0.30"))
REJECT_AT_OR_ABOVE = float(os.getenv("RISK_REJECT_AT_OR_ABOVE", "0.70"))

# Behavioral anomaly window: how many past calls per account we remember and
# the rolling window (seconds) used to compute call velocity.
BEHAVIOR_WINDOW_SECONDS = int(os.getenv("BEHAVIOR_WINDOW_SECONDS", "60"))
BEHAVIOR_VELOCITY_THRESHOLD = int(os.getenv("BEHAVIOR_VELOCITY_THRESHOLD", "5"))
BEHAVIOR_MAX_HISTORY = int(os.getenv("BEHAVIOR_MAX_HISTORY", "500"))

# Verifiable Call Passport signing. HS256 shared-secret is a stand-in for the
# demo; production deploys should issue passports off SPIFFE/SPIRE workload
# identity (mTLS, per ARCHITECTURE.md) instead of a shared secret.
PASSPORT_SIGNING_SECRET = os.getenv("PASSPORT_SIGNING_SECRET", "dev-only-shared-secret-change-me")
PASSPORT_TTL_SECONDS = int(os.getenv("PASSPORT_TTL_SECONDS", "30"))

WORKLOAD_ID = os.getenv("WORKLOAD_ID", "spiffe://trust-mesh/risk-engine")

QUORUM_MIN_VOTES = int(os.getenv("QUORUM_MIN_VOTES", "2"))
