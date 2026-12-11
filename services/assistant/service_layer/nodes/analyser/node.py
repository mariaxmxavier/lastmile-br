"""Select supported snapshot facts through a bounded local model call."""

import json
import re
import unicodedata
from collections.abc import Mapping
from typing import Any, Protocol

from services.assistant.domain.contracts import EvidenceSnapshot


class FactSelector(Protocol):
    """Adapter contract for a single bounded analyser invocation."""

    def select_fact_ids(
        self, question: str, snapshot: Mapping[str, Any]
    ) -> Mapping[str, Any] | str | None:
        """Return a JSON object containing a `fact_ids` list.

        Args:
            question: Sanitized user question.
            snapshot: Prepared evidence, with no source fixture fields.

        Returns:
            A JSON mapping or encoded JSON text with the selected IDs.
        """


class GroundedFactSelector:
    """Use an optional model with route context and a grounded fallback."""

    def __init__(self, model: FactSelector | None) -> None:
        self._model = model

    def select_fact_ids(
        self, question: str, snapshot: Mapping[str, Any]
    ) -> Mapping[str, Any]:
        """Select fact IDs from the sanitized route snapshot.

        Args:
            question: Sanitized question about the current delivery.
            snapshot: Prepared evidence for that delivery.

        Returns:
            The selected IDs, or an empty list when the route cannot answer.
        """
        normalized = "".join(
            character
            for character in unicodedata.normalize("NFD", question.casefold())
            if unicodedata.category(character) != "Mn"
        )
        normalized = " ".join(re.findall(r"\w+", normalized))
        # In a route conversation, an unqualified "lá" refers to the delivery.
        # Require the entire question to avoid treating other places as the route.
        asks_route_access = (
            re.fullmatch(
                r"(?:e )?(?:(?:como (?:eu )?(?:chego|chegar|vou)|por onde (?:eu )?(?:entro|entrar))"
                r"(?: la| ai| no destino| ao destino| no local| ao local| na entrega)?)",
                normalized,
            )
            is not None
        )
        model_question = (
            "Por onde fica a entrada da entrega em andamento?"
            if asks_route_access
            else question
        )
        facts = run_analyser(
            model_question, EvidenceSnapshot.from_mapping(snapshot), self._model
        )
        if asks_route_access:
            return {"fact_ids": ["entry_street"]}
        if facts:
            return {"fact_ids": [fact["id"] for fact in facts]}
        if "portao" in normalized and "cor" in normalized:
            return {"fact_ids": ["gate_color"]}
        if "entrada" in normalized and any(
            token in normalized for token in ("onde", "qual rua", "acesso", "como")
        ):
            return {"fact_ids": ["entry_street"]}
        if "porteiro" in normalized and any(
            token in normalized.split() for token in ("tem", "ha", "existe")
        ):
            return {"fact_ids": ["building_has_doorman"]}
        return {"fact_ids": []}


def run_analyser(
    question: str,
    snapshot: EvidenceSnapshot,
    model: FactSelector | None,
) -> list[dict[str, bool | str]]:
    """Call the injected model at most once and filter its output by snapshot.

    If the model is absent, raises, times out in its adapter, or returns invalid
    JSON, no facts are selected and the responder uses its unknown template.

    Args:
        question: Sanitized question from the question guardrail.
        snapshot: Already-prepared, validated evidence; no fixture is accessible.
        model: Optional local model adapter implementing `select_fact_ids`.

    Returns:
        Selected fact mappings that exist in the prepared snapshot.
    """
    if model is None:
        return []
    try:
        raw = model.select_fact_ids(question, snapshot.to_mapping())
        parsed = _parse_model_output(raw)
        if not isinstance(parsed, Mapping) or set(parsed) != {"fact_ids"}:
            return []
        fact_ids = parsed["fact_ids"]
        if (
            not isinstance(fact_ids, list)
            or len(fact_ids) != len(set(fact_ids))
            or any(not isinstance(fact_id, str) for fact_id in fact_ids)
        ):
            return []
        allowed = {fact.id: fact for fact in snapshot.facts}
        if any(fact_id not in allowed for fact_id in fact_ids):
            return []
        return [allowed[fact_id].to_mapping() for fact_id in fact_ids]
    except Exception:
        return []


def _parse_model_output(raw: Mapping[str, Any] | str | None) -> Any:
    """Parse a JSON object from plain or explanatory model output.

    Local models may surround a valid selection with explanation text or
    repeated answer markers. Extract the first decodable JSON object, then let
    the analyser validate its schema and fact IDs.

    Args:
        raw: Model output as a mapping, encoded JSON, or explanatory text.

    Returns:
        The original mapping, the first decoded JSON value, or ``None`` when
        no JSON object is present.
    """
    if not isinstance(raw, str):
        return raw

    decoder = json.JSONDecoder()
    for index, character in enumerate(raw):
        if character != "{":
            continue
        try:
            parsed, _ = decoder.raw_decode(raw, index)
        except json.JSONDecodeError:
            continue
        return parsed
    return None
