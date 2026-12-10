"""Lifecycle tests for bounded local Qwen inference."""

from pathlib import Path
import sys
from threading import Event, Lock
from time import monotonic

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.assistant.adapters.qwen.local_model import QwenLocalModel


def test_timed_out_inference_blocks_overlap_and_recovers_after_completion():
    """A timed-out generation occupies its slot until its worker exits."""
    started = Event()
    release = Event()
    completed = Event()
    lock = Lock()
    calls = 0

    def controlled_generate(_question, _snapshot):
        """Block the first generation and return immediately thereafter.

        Args:
            _question: Ignored prompt supplied by the model adapter.
            _snapshot: Ignored evidence supplied by the model adapter.

        Returns:
            A distinct result for the first and subsequent generations.
        """
        nonlocal calls
        with lock:
            calls += 1
            call_number = calls
        if call_number == 1:
            started.set()
            release.wait(timeout=2)
            completed.set()
            return "first result"
        return "later result"

    model = QwenLocalModel(timeout_seconds=0.02)
    model._generate = controlled_generate

    try:
        with pytest.raises(TimeoutError, match="timed out"):
            model.select_fact_ids("question", {})
        assert started.wait(timeout=1)

        started_at = monotonic()
        with pytest.raises(TimeoutError, match="already in flight"):
            model.select_fact_ids("overlapping question", {})
        assert monotonic() - started_at < 0.2
        assert calls == 1

        release.set()
        assert completed.wait(timeout=1)
        assert model._inflight.result(timeout=1) == "first result"
        assert model.select_fact_ids("recovered question", {}) == "later result"
        assert calls == 2
    finally:
        release.set()
