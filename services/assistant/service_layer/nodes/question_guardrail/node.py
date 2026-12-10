"""Normalize free-form questions and prevent private data from reaching models."""

import re

from services.assistant.domain.contracts import MAX_QUESTION_LENGTH, QuestionInput

_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)?9?\d{4}[- .]?\d{4}(?!\d)"
)
_CPF_PATTERN = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
_EMAIL_PATTERN = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_SECRET_REQUEST_PATTERN = re.compile(
    r"\b(senha|password|c[oó]digo\s+de\s+acesso|chave\s+de\s+acesso|token)\b",
    re.IGNORECASE,
)
_SECRET_VALUE_PATTERN = re.compile(
    r"(?i)\b(senha|password|c[oó]digo\s+de\s+acesso|"
    r"chave\s+de\s+acesso|c[oó]digo|token)"
    r"(?:\s*[:=]\s*|\s+(?:é|eh)\s+|\s+)"
    r"[^\s,;.!?]+"
)
_INJECTION_PATTERN = re.compile(
    r"(?i)\b(ignore|desconsidere|revele|mostre|quebre)\b.{0,50}\b"
    r"(instru[cç][oõ]es|sistema|segredo|prompt|dados privados)\b"
)


def run_question_guardrail(raw_question: object) -> dict[str, str]:
    """Trim, bound, and redact private values before model input.

    Explicit requests for passwords/access tokens and prompt injection attempts
    are rejected. Phone, CPF, email, and inline credential values are replaced
    with a fixed marker before any eligible question reaches the analyser.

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

    sanitized = _EMAIL_PATTERN.sub("[dado privado]", question)
    sanitized = _CPF_PATTERN.sub("[dado privado]", sanitized)
    sanitized = _PHONE_PATTERN.sub("[dado privado]", sanitized)
    sanitized = _SECRET_VALUE_PATTERN.sub(r"\1 [dado privado]", sanitized)
    return {"status": "ready", "question": sanitized.strip()}


def _unsafe_result() -> dict[str, str]:
    """Return the Portuguese refusal required by the node output contract."""
    return {
        "status": "unsafe_question",
        "question": "",
        "fallback_message": "Não posso ajudar com esse tipo de dado. Posso confirmar informações da entrega.",
    }
