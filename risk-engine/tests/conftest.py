import pytest

from app import behavior
from app.behavior import BehaviorStore


@pytest.fixture(autouse=True)
def reset_behavior_store():
    """The behavior store is a process-wide singleton keyed by account_id;
    reset it between tests so call-velocity history doesn't leak across
    test cases."""
    behavior.store = BehaviorStore()
    yield
    behavior.store = BehaviorStore()
