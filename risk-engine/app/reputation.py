"""Cross-carrier fraud/reputation feed.

Stand-in for a shared reputation feed (e.g. numbers reported as spoofed or
robocall sources by other carriers/operators). Demo uses a static in-memory
set; production would query an external feed on a short-TTL cache.
"""

_KNOWN_BAD_NUMBERS: set[str] = {
    "+10000000000",
    "+15550001111",
}


def score(from_number: str) -> tuple[float, str | None]:
    if from_number in _KNOWN_BAD_NUMBERS:
        return 1.0, f"from_number {from_number} is on cross-carrier fraud/reputation feed"
    return 0.0, None
