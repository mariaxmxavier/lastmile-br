"""Domain rules: intent matching, reply ids and text validation (no I/O)."""

import pytest

from assistant.domain.conversation import (
    Conversation,
    InvalidMessageError,
    append_turn,
    validate_text,
)
from assistant.domain.intents import (
    FALLBACK_KEY,
    INTENTS,
    TOPIC_LABELS,
    match_intent,
    normalize,
    reply_id,
)


def test_normalize_strips_accents_case_and_extra_spaces() -> None:
    """Accents, case and repeated spaces do not change the match key."""
    assert normalize("  Cliente   NÃO atende ") == "cliente nao atende"


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("Cliente não atende", "cliente_nao_atende"),
        ("cliente nao atende", "cliente_nao_atende"),
        ("Endereço não encontrado", "endereco_nao_encontrado"),
        ("Loja atrasada", "loja_atrasada"),
        ("Quando cai o pagamento dos ganhos?", "ganhos_pagamento"),
        ("Como sobe meu Score?", "score_fidelidade"),
        ("Já toquei em Cheguei", "ja_toquei_cheguei"),
    ],
)
def test_match_intent_covers_each_topic(text: str, key: str) -> None:
    """Each help topic is reachable from its usual wording."""
    assert match_intent(text).key == key


def test_at_least_five_topic_intents_exist() -> None:
    """The spec requires at least five keyword intents besides the fallback."""
    assert len(INTENTS) >= 5


def test_cliente_nao_atende_reply_matches_contract_example() -> None:
    """The first reply is the contract's example text and chips."""
    intent = match_intent("Cliente não atende")
    assert intent.reply_text == (
        "Toque em Cheguei e aguarde 5 minutos antes de tentar contato de novo. "
        "Se o cliente continuar sem responder, siga o procedimento de entrega."
    )
    assert intent.quick_replies == ("Já toquei em Cheguei", "Falar com suporte")


def test_follow_up_reply_matches_contract_example() -> None:
    """The follow-up after tapping Cheguei is the contract's second example."""
    intent = match_intent("Já toquei em Cheguei")
    assert intent.reply_text == (
        "Ótimo. Aguarde mais alguns minutos na porta. Se o cliente não aparecer "
        "até o fim da espera, fale com o suporte para registrar a ocorrência."
    )
    assert intent.quick_replies == ("Falar com suporte",)


def test_fallback_lists_topics_for_unknown_text() -> None:
    """Unknown text gets the fallback with every topic as a quick reply."""
    intent = match_intent("bom dia")
    assert intent.key == FALLBACK_KEY
    assert intent.quick_replies == TOPIC_LABELS
    assert all(label in intent.reply_text for label in TOPIC_LABELS)


def test_reply_id_is_four_digit_sequence() -> None:
    """Reply ids are msg_ plus a zero-padded counter."""
    assert reply_id(1) == "msg_0001"
    assert reply_id(2) == "msg_0002"


def test_validate_text_trims_and_accepts_limits() -> None:
    """Surrounding spaces are removed; 1 and 1000 characters are accepted."""
    assert validate_text("  oi  ") == "oi"
    assert validate_text("a") == "a"
    assert validate_text("a" * 1000) == "a" * 1000


@pytest.mark.parametrize("text", ["", "   ", "a" * 1001])
def test_validate_text_rejects_empty_or_too_long(text: str) -> None:
    """Empty or over-long text raises the contract's validation error."""
    with pytest.raises(InvalidMessageError, match="entre 1 e 1000 caracteres"):
        validate_text(text)


def test_append_turn_adds_courier_then_assistant_message() -> None:
    """A turn appends two messages in order; quick replies only on the reply."""
    conversation = Conversation("conv_00000001", 133, "2026-12-10T10:00:00-03:00")
    append_turn(
        conversation,
        "Cliente não atende",
        "Resposta",
        ("Falar com suporte",),
        "2026-12-10T10:00:01-03:00",
    )
    roles = [m.role for m in conversation.messages]
    assert roles == ["courier", "assistant"]
    assert conversation.messages[0].quick_replies == ()
    assert conversation.messages[1].quick_replies == ("Falar com suporte",)
    assert conversation.assistant_message_count() == 1
