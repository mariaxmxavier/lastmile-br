"""Project raw route fixture data into the allowlisted evidence snapshot."""

from collections.abc import Mapping
from typing import Any

from services.assistant.domain.contracts import FixtureInput, PreparedRoute


def run_evidence_guardrail(raw_fixture: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a raw fixture and discard private notes from workflow state.

    Args:
        raw_fixture: Closed source fixture mapping loaded by the start workflow.

    Returns:
        JSON-compatible prepared route containing only allowed facts and briefing.
    """
    fixture = FixtureInput.from_mapping(raw_fixture)
    return PreparedRoute.from_fixture(fixture).to_mapping()
