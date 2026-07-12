"""Behavioral / account anomaly scoring.

Tracks per-account call velocity and destination diversity in-memory. This is
intentionally simple (a demo stand-in for a real feature store) but the
signal it produces - "this account is suddenly calling far more than usual,
or to destinations it never calls" - is what catches a compromised SIP
account even when every individual call has valid credentials and a clean
STIR/SHAKEN attestation.
"""

import time
from collections import defaultdict, deque

from .config import (
    BEHAVIOR_MAX_HISTORY,
    BEHAVIOR_VELOCITY_THRESHOLD,
    BEHAVIOR_WINDOW_SECONDS,
)


class BehaviorStore:
    def __init__(self) -> None:
        self._calls: dict[str, deque] = defaultdict(
            lambda: deque(maxlen=BEHAVIOR_MAX_HISTORY)
        )
        self._destinations: dict[str, set] = defaultdict(set)

    def record_and_score(
        self, account_id: str, to_number: str, now: float | None = None
    ) -> tuple[float, str | None]:
        now = now if now is not None else time.time()
        history = self._calls[account_id]
        history.append(now)

        window_start = now - BEHAVIOR_WINDOW_SECONDS
        recent = [t for t in history if t >= window_start]

        destinations = self._destinations[account_id]
        is_new_destination = to_number not in destinations
        destinations.add(to_number)

        velocity = len(recent)
        if velocity <= 1:
            return 0.0, None

        # Scale risk from 0 at the threshold to 1.0 once volume is 3x
        # the threshold - i.e. a gentle ramp, not a hard cliff, so a couple
        # of legitimate back-to-back calls never gets flagged.
        over = max(0.0, velocity - BEHAVIOR_VELOCITY_THRESHOLD)
        risk = min(1.0, over / (2 * BEHAVIOR_VELOCITY_THRESHOLD))

        reason = None
        if velocity > BEHAVIOR_VELOCITY_THRESHOLD:
            reason = (
                f"call_velocity={velocity} calls in {BEHAVIOR_WINDOW_SECONDS}s "
                f"(threshold={BEHAVIOR_VELOCITY_THRESHOLD})"
            )
        elif is_new_destination and velocity > 1:
            risk = max(risk, 0.1)

        return risk, reason


# Process-wide singleton; a production deployment would back this with a
# shared store (Redis) so all Risk Engine replicas see the same account
# history regardless of which pod handled a given call.
store = BehaviorStore()
