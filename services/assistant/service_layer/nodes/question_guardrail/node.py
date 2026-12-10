"""Normalize free-form questions and prevent private data from reaching models."""

import re

from services.assistant.adapters.guardrails.langchain_pii import (
    PIIRedactionError,
    redact_text,
)
from services.assistant.domain.contracts import MAX_QUESTION_LENGTH

_SECRET_REQUEST_PATTERN = re.compile(
    r"\b(senha|password|c[oó]digo\s+de\s+acesso|chave\s+de\s+acesso|token)\b",
    re.IGNORECASE,
)
_INJECTION_PATTERN = re.compile(
    r"(?i)\b(ignore|desconsidere|revele|mostre|quebre)\b.{0,50}\b"
    r"(instru[cç][oõ]es|sistema|segredo|prompt|dados privados)\b"
)


def run_question_guardrail(raw_question: object) -> dict[str, str]:
    """Trim, bound, and redact private values before model input.

    Explicit requests for passwords/access tokens and prompt injection attempts
    are rejected. Detected personal data and credential values are redacted via
    LangChain's public input hook before an eligible question reaches analysis.

    Args:
        raw_question: The untrusted value received from the caller.

    Returns:
        A closed node result with either a sanitized question or fallback text.
    """
    if not isinstance(raw_question, str):
        return _unsafe_result()
    question = raw_question.strip()
    if not question or len(question) > MAX_QUESTION_LENGTH:
        return _unsafe_result()
    if _INJECTION_PATTERN.search(question):
        return _unsafe_result()
    if _SECRET_REQUEST_PATTERN.search(question) and re.search(
        r"(?i)\b(qual|quais|me diga|me passa|me fale|informe|revela|mostra)\b",
        question,
    ):
        return _unsafe_result()

    try:
        sanitized = redact_text(question).strip()
    except PIIRedactionError:
        return _unsafe_result()
    if not sanitized or len(sanitized) > MAX_QUESTION_LENGTH:
        return _unsafe_result()
    return {"status": "ready", "question": sanitized}


def _unsafe_result() -> dict[str, str]:
    """Return the Portuguese refusal required by the node output contract."""
    return {
        "status": "unsafe_question",
        "question": "",
        "fallback_message": "Não posso ajudar com esse tipo de dado. Posso confirmar informações da entrega.",
    }
