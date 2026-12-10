"""Tests for the process-local demo fixture and route memory."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import threading
import time

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.assistant.adapters.demo.fixture import load_demo_fixture
from services.assistant.adapters.demo.state import DemoState
from services.assistant.domain.contracts import PreparedRoute


def _prepare_demo_fixture():
    """Build the safe route result from the one synthetic fixture."""
    return PreparedRoute.from_fixture(load_demo_fixture())


def test_demo_fixture_has_required_facts_and_discards_private_note():
    """Fixture contains the route facts but its private note is not projected."""
    fixture = load_demo_fixture()
    prepared = PreparedRoute.from_fixture(fixture)

    assert len(fixture.notes) == 1
    assert {fact.id for fact in prepared.snapshot.facts} == {
        "building_has_doorman",
        "entry_street",
        "gate_color",
    }
    values = {fact.id: fact.value for fact in prepared.snapshot.facts}
    assert values == {
        "building_has_doorman": True,
        "entry_street": "rua lateral",
        "gate_color": "azul",
    }
    assert "porteiro" in prepared.opening_message
    assert "11987654321" not in str(prepared.to_mapping())


def test_demo_state_is_empty_until_preparation_succeeds_and_can_retry():
    """A failed preparation stores nothing and a later start can succeed.

    Raises:
        RuntimeError: The first preparation intentionally fails.
    """
    state = DemoState()
    prepared = _prepare_demo_fixture()

    assert state.snapshot is None

    def fail_once():
        """Simulate a fixture preparation failure.

        Raises:
            RuntimeError: The simulated fixture read fails.
        """
        raise RuntimeError("fixture unavailable")

    with pytest.raises(RuntimeError, match="fixture unavailable"):
        state.initialize_and_read(fail_once)

    assert state.snapshot is None
    result = state.initialize_and_read(lambda: prepared)
    assert result.prepared == prepared
    assert result.replayed is False
    assert state.snapshot == prepared.snapshot


def test_repeated_starts_replay_the_same_prepared_briefing():
    """Once initialized, subsequent starts return the stored briefing."""
    state = DemoState()
    prepared = _prepare_demo_fixture()
    first = state.initialize_and_read(lambda: prepared)

    def unexpected_prepare():
        """Fail if replay mistakenly starts preparation again.

        Raises:
            AssertionError: Preparation was incorrectly invoked on replay.
        """
        raise AssertionError("preparation should not run for a replay")

    replay = state.initialize_and_read(unexpected_prepare)

    assert first.prepared.opening_message == replay.prepared.opening_message
    assert first.replayed is False
    assert replay.replayed is True


def test_concurrent_starts_prepare_exactly_once():
    """Concurrent initialization serializes the injected preparation call."""
    state = DemoState()
    prepared = _prepare_demo_fixture()
    call_count = 0
    count_lock = threading.Lock()

    def prepare_once():
        """Count concurrent attempts and return the same safe route.

        Returns:
            The already prepared synthetic route.
        """
        nonlocal call_count
        with count_lock:
            call_count += 1
        time.sleep(0.02)
        return prepared

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(
            executor.map(lambda _: state.initialize_and_read(prepare_once), range(8))
        )

    assert call_count == 1
    assert sum(result.replayed for result in results) == 7
    assert all(result.prepared == prepared for result in results)
