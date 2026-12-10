"""Apply deterministic PII redaction through LangChain state hooks."""

from collections.abc import Callable
from typing import Any

from langchain.agents.middleware import PIIMiddleware
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.runtime import Runtime

_CUSTOM_DETECTORS = (
    (
        "cpf",
        r"(?<!\d)(?:\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})(?!\d)",
    ),
    (
        "br_phone_number",
        r"(?<!\d)(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)?" r"(?:9\d{4}|\d{4})[- .]?\d{4}(?!\d)",
    ),
    (
        "api_auth_token",
        r"(?i)(?:\bBearer\s+[A-Za-z0-9._~+/-]{16,}|"
        r"\b(?:sk|pk)_(?:live|test)_[A-Za-z0-9_-]{8,}|"
        r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|"
        r"\bgithub_pat_[A-Za-z0-9_]{20,}|"
        r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)",
    ),
    (
        "credential",
        r"(?i)\b(?:senha|password|token|c[oó]digo(?:\s+de\s+acesso)?|"
        r"chave(?:\s+de\s+acesso)?|credential)\b"
        r"(?:\s*[:=]\s*|\s+(?:(?:é|eh)\s+)?)(?!\[REDACTED_)[^\s,;.!?]+",
    ),
)

PII_MIDDLEWARE = [
    PIIMiddleware(
        pii_type=pii_type,
        strategy="redact",
        apply_to_input=True,
        apply_to_output=True,
        detector=detector,
    )
    for pii_type, detector in (
        ("email", None),
        ("credit_card", None),
        ("ip", None),
        ("mac_address", None),
        ("url", None),
        *_CUSTOM_DETECTORS,
    )
]


class PIIRedactionError(ValueError):
    """Raised when PII cannot be safely redacted by the middleware hooks."""


def redact_text(value: str) -> str:
    """Redact private text by invoking each LangChain input state hook.

    Args:
        value: Untrusted free text represented as a human message.

    Returns:
        Text sanitized with the configured built-in and custom detectors.

    Raises:
        PIIRedactionError: If any detector fails while processing the text.
    """
    state = {"messages": [HumanMessage(content=value)]}
    for middleware in PII_MIDDLEWARE:
        state = _run_hook(middleware.before_model, state)
    return str(state["messages"][-1].content)


def redact_response(value: str) -> str:
    """Redact private text in a final response through output state hooks.

    Args:
        value: Deterministic response text before it is returned to a caller.

    Returns:
        Response text sanitized with the configured detectors.

    Raises:
        PIIRedactionError: If any detector fails while processing the response.
    """
    state = {"messages": [AIMessage(content=value)]}
    for middleware in PII_MIDDLEWARE:
        state = _run_hook(middleware.after_model, state)
    return str(state["messages"][-1].content)


def _run_hook(
    hook: Callable[[dict[str, Any], Runtime[Any]], dict[str, Any] | None],
    state: dict[str, Any],
) -> dict[str, Any]:
    """Call a public LangChain state hook with a real LangGraph runtime.

    Args:
        hook: Public before-model or after-model middleware hook.
        state: Current state containing the message to sanitize.

    Returns:
        State updated with the hook's sanitized message, if any.
    """
    try:
        updated = hook(state, Runtime())
    except Exception as error:
        raise PIIRedactionError("PII redaction failed closed.") from error
    if updated is not None:
        state = {**state, **updated}
    return state
