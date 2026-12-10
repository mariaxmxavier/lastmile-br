"""Project raw route fixture data into the allowlisted evidence snapshot."""

from collections.abc import Mapping
from typing import Any

from services.assistant.adapters.guardrails.langchain_pii import (
    PIIRedactionError,
    redact_text,
)
from services.assistant.domain.contracts import FixtureInput, PreparedRoute


def run_evidence_guardrail(raw_fixture: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a raw fixture and discard private notes from workflow state.

    Args:
        raw_fixture: Closed source fixture mapping loaded by the start workflow.

    Returns:
        JSON-compatible prepared route containing only allowed facts and briefing.

    Raises:
        ValueError: If the fixture is invalid or PII sanitization fails.
    """
    fixture = FixtureInput.from_mapping(raw_fixture)
    prepared = PreparedRoute.from_fixture(fixture).to_mapping()
    try:
        for fact in prepared["snapshot"]["facts"]:
            if isinstance(fact["value"], str):
                fact["value"] = redact_text(fact["value"])
    except PIIRedactionError as error:
        raise ValueError("Evidence could not be safely sanitized.") from error

    values = {fact["id"]: fact["value"] for fact in prepared["snapshot"]["facts"]}
    if fixture.has_doorman:
        prepared["opening_message"] = (
            "🏢 O prédio tem *porteiro*.\n"
            f"📍 Use a entrada pela {values['entry_street']}."
        )
    return prepared
