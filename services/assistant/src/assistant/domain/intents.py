"""Rule-based intents for the courier assistant (pure functions, no I/O)."""

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Intent:
    """A help topic the assistant can answer.

    Attributes:
        key: Stable identifier of the intent.
        keywords: Normalized phrases; any one of them matches the message.
        reply_text: pt-BR reply shown to the courier.
        quick_replies: Tappable follow-up chips for the reply.
    """

    key: str
    keywords: tuple[str, ...]
    reply_text: str
    quick_replies: tuple[str, ...]


FALLBACK_KEY = "ajuda_geral"

TOPIC_LABELS: tuple[str, ...] = (
    "Cliente não atende",
    "Endereço não encontrado",
    "Loja atrasada",
    "Ganhos e pagamento",
    "Score e Fidelidade",
)

INTENTS: tuple[Intent, ...] = (
    Intent(
        key="ja_toquei_cheguei",
        keywords=("ja toquei", "toquei em cheguei", "ja toquei em cheguei"),
        reply_text=(
            "Ótimo. Aguarde mais alguns minutos na porta. Se o cliente não "
            "aparecer até o fim da espera, fale com o suporte para registrar a "
            "ocorrência."
        ),
        quick_replies=("Falar com suporte",),
    ),
    Intent(
        key="cliente_nao_atende",
        keywords=(
            "cliente nao atende",
            "cliente nao responde",
            "cliente nao esta atendendo",
            "nao atende",
            "ninguem atende",
        ),
        reply_text=(
            "Toque em Cheguei e aguarde 5 minutos antes de tentar contato de novo. "
            "Se o cliente continuar sem responder, siga o procedimento de entrega."
        ),
        quick_replies=("Já toquei em Cheguei", "Falar com suporte"),
    ),
    Intent(
        key="endereco_nao_encontrado",
        keywords=(
            "endereco nao encontrado",
            "nao encontro o endereco",
            "nao acho o endereco",
            "endereco errado",
            "endereco nao existe",
        ),
        reply_text=(
            "Confira o complemento e o ponto de referência no app. Se ainda não "
            "achar o endereço, ligue para o cliente pelo app antes de pedir ajuda "
            "ao suporte."
        ),
        quick_replies=("Ligar para o cliente", "Falar com suporte"),
    ),
    Intent(
        key="loja_atrasada",
        keywords=(
            "loja atrasada",
            "loja atrasou",
            "pedido atrasado",
            "loja demorando",
            "restaurante demorando",
            "atraso na loja",
        ),
        reply_text=(
            "Aguarde o pedido ficar pronto na loja. Se passar do horário previsto "
            "sem novidade, avise o suporte pelo chat para registrar o atraso."
        ),
        quick_replies=("Falar com suporte",),
    ),
    Intent(
        key="ganhos_pagamento",
        keywords=(
            "ganhos",
            "ganho",
            "pagamento",
            "pagamentos",
            "quanto ganhei",
            "repasse",
            "saque",
        ),
        reply_text=(
            "Seus ganhos aparecem na tela Ganhos, separados por período e por "
            "origem. Os pagamentos seguem o calendário de repasse da sua conta."
        ),
        quick_replies=("Ver ganhos", "Falar com suporte"),
    ),
    Intent(
        key="score_fidelidade",
        keywords=("score", "fidelidade", "nivel", "tier", "ouro", "prata", "bronze"),
        reply_text=(
            "O Score mostra sua avaliação recente como entregador. A Fidelidade "
            "depende do tempo com Score 3 e do número de entregas nos últimos 3 meses."
        ),
        quick_replies=("Ver Score", "Falar com suporte"),
    ),
)

FALLBACK_INTENT = Intent(
    key=FALLBACK_KEY,
    keywords=(),
    reply_text=(
        "Ainda não sei responder isso. Posso ajudar com estes assuntos: "
        + ", ".join(TOPIC_LABELS)
        + "."
    ),
    quick_replies=TOPIC_LABELS,
)

_WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Lowercase, strip accents and collapse whitespace.

    Args:
        text: Raw courier text.

    Returns:
        The normalized text used for keyword matching.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return _WHITESPACE.sub(" ", without_accents.lower()).strip()


def match_intent(text: str) -> Intent:
    """Find the first intent whose keyword appears in the text.

    Args:
        text: Courier message text.

    Returns:
        The matching intent, or the fallback intent listing the topics.
    """
    normalized = normalize(text)
    for intent in INTENTS:
        if any(keyword in normalized for keyword in intent.keywords):
            return intent
    return FALLBACK_INTENT


def reply_id(assistant_message_number: int) -> str:
    """Build the reply id for the n-th assistant message of a conversation.

    Args:
        assistant_message_number: 1-based index among assistant messages.

    Returns:
        An id such as ``msg_0001``.
    """
    return f"msg_{assistant_message_number:04d}"
