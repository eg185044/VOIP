"""STIR/SHAKEN attestation scoring.

In production this would validate the SIP Identity header's signature against
the issuing carrier's certificate (RFC 8224/8588). Here we take the
attestation level the SBC already extracted and turn it into a risk
contribution, since the point of Trust Mesh is fusing that signal with
behavioral and liveness signals rather than re-implementing STIR/SHAKEN
verification itself.
"""

from .models import Attestation

# Risk contribution per attestation level: 0.0 = fully trusted signal,
# 1.0 = fully untrusted signal.
_ATTESTATION_RISK = {
    Attestation.A: 0.05,
    Attestation.B: 0.35,
    Attestation.C: 0.65,
    Attestation.NONE: 0.85,
}


def score(attestation: Attestation) -> tuple[float, str | None]:
    risk = _ATTESTATION_RISK[attestation]
    reason = None
    if attestation != Attestation.A:
        reason = f"stir_shaken_attestation={attestation.value}"
    return risk, reason
