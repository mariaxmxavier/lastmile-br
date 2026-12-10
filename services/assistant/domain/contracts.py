"""Typed contracts shared by the delivery assistant workflows and adapters."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

ALLOWED_FACT_IDS = frozenset({"building_has_doorman", "entry_street", "gate_color"})
MAX_QUESTION_LENGTH = 2000


def _require_exact_keys(value: Mapping[str, Any], keys: set[str], name: str) -> None:
    """Reject missing and unexpected keys at a contract boundary."""
    if set(value) != keys:
        missing = keys - set(value)
        extra = set(value) - keys
        raise ValueError(f"{name} keys mismatch; missing={missing}, extra={extra}")


@dataclass(frozen=True)
class FixtureInput:
    """Raw, single-stop fixture shape before sensitive notes are discarded."""

    has_doorman: bool
    entry_street: str
    gate_color: str
    notes: tuple[str, ...]

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "FixtureInput":
        """Parse the closed fixture input while retaining notes only temporarily.

        Args:
            value: Fixture mapping with building, gate, and raw notes fields.

        Returns:
            A typed fixture that can be projected into sanitized evidence.

        Raises:
            ValueError: If the fixture shape or field types are invalid.
        """
        _require_exact_keys(value, {"building", "gate", "notes"}, "fixture")
        building = value["building"]
        gate = value["gate"]
        notes = value["notes"]
        if not isinstance(building, Mapping) or not isinstance(gate, Mapping):
            raise ValueError("fixture building and gate must be objects")
        _require_exact_keys(building, {"has_doorman", "entry_street"}, "building")
        _require_exact_keys(gate, {"color"}, "gate")
        if not isinstance(building["has_doorman"], bool):
            raise ValueError("building.has_doorman must be boolean")
        if (
            not isinstance(building["entry_street"], str)
            or not building["entry_street"].strip()
        ):
            raise ValueError("building.entry_street must be non-empty text")
        if not isinstance(gate["color"], str) or not gate["color"].strip():
            raise ValueError("gate.color must be non-empty text")
        if not isinstance(notes, list) or any(
            not isinstance(note, str) for note in notes
        ):
            raise ValueError("fixture.notes must be a list of text")
        return cls(
            has_doorman=building["has_doorman"],
            entry_street=building["entry_street"].strip(),
            gate_color=gate["color"].strip(),
            notes=tuple(notes),
        )


@dataclass(frozen=True)
class EvidenceFact:
    """One typed and allowlisted fact safe for workflow and model use."""

    id: str
    value: bool | str

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "EvidenceFact":
        """Parse one fact and enforce the value type assigned to its ID.

        Args:
            value: Mapping containing exactly the fact ID and value.

        Returns:
            A typed allowlisted fact.

        Raises:
            ValueError: If its keys, ID, or value type are invalid.
        """
        _require_exact_keys(value, {"id", "value"}, "fact")
        fact_id = value["id"]
        fact_value = value["value"]
        if fact_id not in ALLOWED_FACT_IDS:
            raise ValueError(f"unknown fact ID: {fact_id}")
        expected_type = bool if fact_id == "building_has_doorman" else str
        if type(fact_value) is not expected_type:
            raise ValueError(f"invalid value type for fact: {fact_id}")
        if isinstance(fact_value, str) and not fact_value.strip():
            raise ValueError(f"fact value cannot be empty: {fact_id}")
        return cls(id=fact_id, value=fact_value)

    def to_mapping(self) -> dict[str, bool | str]:
        """Return the compact machine-facing JSON representation.

        Returns:
            A new mapping with the fact ID and typed value.
        """
        return {"id": self.id, "value": self.value}


@dataclass(frozen=True)
class EvidenceSnapshot:
    """Sanitized evidence available to the question workflow."""

    facts: tuple[EvidenceFact, ...]

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "EvidenceSnapshot":
        """Parse a closed snapshot containing unique, typed allowed facts.

        Args:
            value: Mapping with a single ``facts`` array.

        Returns:
            A sanitized snapshot with unique fact IDs.

        Raises:
            ValueError: If raw fields, unknown facts, or duplicate facts occur.
        """
        _require_exact_keys(value, {"facts"}, "evidence snapshot")
        raw_facts = value["facts"]
        if not isinstance(raw_facts, list):
            raise ValueError("snapshot.facts must be a list")
        facts = tuple(EvidenceFact.from_mapping(fact) for fact in raw_facts)
        ids = [fact.id for fact in facts]
        if len(ids) != len(set(ids)):
            raise ValueError("snapshot fact IDs must be unique")
        return cls(facts=facts)

    def to_mapping(self) -> dict[str, list[dict[str, bool | str]]]:
        """Return the safe, serializable evidence representation.

        Returns:
            A JSON-compatible mapping containing only typed allowed facts.
        """
        return {"facts": [fact.to_mapping() for fact in self.facts]}


@dataclass(frozen=True)
class PreparedRoute:
    """Evidence snapshot and Portuguese opening message stored after start."""

    snapshot: EvidenceSnapshot
    opening_message: str

    @classmethod
    def from_fixture(cls, fixture: FixtureInput) -> "PreparedRoute":
        """Project fixture fields into allowlisted evidence and a briefing.

        Args:
            fixture: Validated raw fixture; notes are intentionally ignored.

        Returns:
            A route result safe to persist in process memory.
        """
        snapshot = EvidenceSnapshot(
            facts=(
                EvidenceFact("building_has_doorman", fixture.has_doorman),
                EvidenceFact("entry_street", fixture.entry_street),
                EvidenceFact("gate_color", fixture.gate_color),
            )
        )
        if not fixture.has_doorman:
            opening_message = "🏢 Não há confirmação de porteiro."
        else:
            opening_message = (
                "🏢 O prédio tem *porteiro*.\n"
                f"📍 Use a entrada pela {fixture.entry_street}."
            )
        return cls(snapshot=snapshot, opening_message=opening_message)

    def to_mapping(self) -> dict[str, Any]:
        """Return only the prepared evidence and user-facing briefing.

        Returns:
            A JSON-compatible prepared route result.
        """
        return {
            "snapshot": self.snapshot.to_mapping(),
            "opening_message": self.opening_message,
        }


@dataclass(frozen=True)
class QuestionInput:
    """Bounded free-text question accepted without a topic selector."""

    question: str

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "QuestionInput":
        """Validate and normalize one user-entered free-text question.

        Args:
            value: Mapping with exactly one free-text ``question`` field.

        Returns:
            A trimmed question within the configured size bound.

        Raises:
            ValueError: If the field is missing, extra, empty, or oversized.
        """
        _require_exact_keys(value, {"question"}, "question input")
        question = value["question"]
        if not isinstance(question, str):
            raise ValueError("question must be text")
        question = question.strip()
        if not question or len(question) > MAX_QUESTION_LENGTH:
            raise ValueError("question must contain 1 to 2000 characters")
        return cls(question=question)


class ResponseStatus(str, Enum):
    """Closed machine statuses used by the shared Portuguese responder."""

    ANSWERED = "answered"
    UNKNOWN = "unknown"
    ROUTE_NOT_STARTED = "route_not_started"
    UNSAFE_QUESTION = "unsafe_question"
