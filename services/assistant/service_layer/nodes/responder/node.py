"""Render grounded results using deterministic Brazilian Portuguese templates."""

from collections.abc import Mapping, Sequence
from typing import Any

from services.assistant.domain.contracts import EvidenceFact, ResponseStatus


def render_response(
    status: ResponseStatus | str,
    facts: Sequence[Mapping[str, Any]] = (),
    opening_message: str | None = None,
    fallback_message: str | None = None,
) -> dict[str, str]:
    """Render one response from validated facts or a fixed fallback template.

    Args:
        status: Closed response status.
        facts: Facts already selected and validated against the snapshot.
        opening_message: Prepared route briefing for the start workflow.
        fallback_message: Guardrail-specific fixed refusal, if applicable.

    Returns:
        The responder's closed status/message mapping.
    """
    response_status = ResponseStatus(status)
    if response_status is ResponseStatus.ANSWERED:
        if opening_message:
            return {"status": response_status.value, "message": opening_message}
        parsed = [EvidenceFact.from_mapping(fact) for fact in facts]
        messages = [_render_fact(fact.id, fact.value) for fact in parsed]
        if messages:
            return {"status": response_status.value, "message": "\n".join(messages)}
        response_status = ResponseStatus.UNKNOWN

    if response_status is ResponseStatus.UNKNOWN:
        message = "Não tenho confirmação desse caminho. Confirme a entrada ao chegar."
    elif response_status is ResponseStatus.ROUTE_NOT_STARTED:
        message = "Inicie a rota para eu consultar as informações da entrega."
    else:
        message = fallback_message or (
            "Não posso ajudar com esse tipo de dado. Posso confirmar informações da entrega."
        )
    return {"status": response_status.value, "message": message}


def _render_fact(fact_id: str, value: bool | str) -> str:
    """Map a known fact to the corresponding short Portuguese sentence."""
    if fact_id == "gate_color":
        return f"🚪 O portão é *{value}*."
    if fact_id == "entry_street":
        return f"📍 A entrada fica pela *{value}*."
    if fact_id == "building_has_doorman" and value is True:
        return "🏢 O prédio tem *porteiro*."
    if fact_id == "building_has_doorman":
        return "🏢 Não há confirmação de porteiro."
    raise ValueError(f"unsupported response fact: {fact_id}")
