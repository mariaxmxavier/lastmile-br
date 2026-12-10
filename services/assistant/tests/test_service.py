"""Use cases with fake ports and the TinyDB adapter on a temporary folder."""

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from assistant.adapters.tinydb_conversations import TinyDbConversationRepository
from assistant.bootstrap import build_service, seed
from assistant.domain.conversation import (
    Conversation,
    ConversationNotFoundError,
    InvalidMessageError,
)
from assistant.domain.intents import match_intent
from assistant.service_layer.service import AssistantService
from lastmile_shared.stores import load_seed, open_docs

SEED_FILE = (
    Path(__file__).resolve().parents[1] / "database" / "seed" / "conversations.json"
)
FIXED_NOW = datetime(2026, 12, 10, 10, 0, tzinfo=timezone(timedelta(hours=-3)))


class FakeConversations:
    """In-memory ConversationRepository for service tests."""

    def __init__(self) -> None:
        self.items: dict[str, Conversation] = {}

    def get(self, conversation_id: str, driver_id: int) -> Conversation | None:
        """Return the conversation when it exists for the driver."""
        found = self.items.get(conversation_id)
        if found is None or found.driver_id != driver_id:
            return None
        return found

    def save(self, conversation: Conversation) -> None:
        """Store the conversation object."""
        self.items[conversation.conversation_id] = conversation


def make_service(
    repo: FakeConversations | None = None, ids: list[str] | None = None
) -> tuple[AssistantService, FakeConversations]:
    """Build a service with a fake repository and a scripted id source."""
    repository = repo or FakeConversations()
    id_queue = list(ids or [])

    def next_id() -> str:
        return id_queue.pop(0) if id_queue else "conv_0badf00d"

    service = AssistantService(
        conversations=repository, clock=lambda: FIXED_NOW, new_conversation_id=next_id
    )
    return service, repository


def test_first_message_creates_conversation_with_generated_id() -> None:
    """A null conversation id starts a conversation with conv_ + 8 hex."""
    service, repo = make_service()
    result = service.send_message(133, None, "Cliente não atende")
    assert re.fullmatch(r"conv_[0-9a-f]{8}", result.conversation_id)
    assert result.reply_id == "msg_0001"
    assert result.reply_text == match_intent("Cliente não atende").reply_text
    assert [m.role for m in repo.items[result.conversation_id].messages] == [
        "courier",
        "assistant",
    ]


def test_two_turns_store_four_messages_in_order() -> None:
    """Continuing with the returned id appends both messages again."""
    service, repo = make_service()
    first = service.send_message(133, None, "Cliente não atende")
    second = service.send_message(133, first.conversation_id, "Já toquei em Cheguei")
    assert second.conversation_id == first.conversation_id
    assert second.reply_id == "msg_0002"
    messages = repo.items[first.conversation_id].messages
    assert [m.role for m in messages] == [
        "courier",
        "assistant",
        "courier",
        "assistant",
    ]
    assert messages[2].text == "Já toquei em Cheguei"


def test_unknown_conversation_raises_not_found() -> None:
    """An id that does not exist is rejected without writing anything."""
    service, repo = make_service()
    with pytest.raises(ConversationNotFoundError):
        service.send_message(133, "conv_deadbeef", "oi")
    assert repo.items == {}


def test_conversation_of_another_courier_is_not_found() -> None:
    """Conversations are scoped to the courier that owns them."""
    repo = FakeConversations()
    repo.items["conv_11111111"] = Conversation(
        "conv_11111111", 999, "2026-12-10T10:00:00-03:00"
    )
    service, _ = make_service(repo)
    with pytest.raises(ConversationNotFoundError):
        service.send_message(133, "conv_11111111", "oi")


@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_invalid_text_is_rejected_and_not_stored(text: str) -> None:
    """Invalid text raises before any conversation is created."""
    service, repo = make_service()
    with pytest.raises(InvalidMessageError):
        service.send_message(133, None, text)
    assert repo.items == {}


def test_new_id_collision_is_retried() -> None:
    """A generated id already in use is replaced by the next one."""
    repo = FakeConversations()
    repo.items["conv_aaaaaaaa"] = Conversation(
        "conv_aaaaaaaa", 133, "2026-12-01T00:00:00-03:00"
    )
    service, _ = make_service(repo, ids=["conv_aaaaaaaa", "conv_bbbbbbbb"])
    result = service.send_message(133, None, "loja atrasada")
    assert result.conversation_id == "conv_bbbbbbbb"


def test_seed_creates_five_conversations_and_is_idempotent(tmp_path: Path) -> None:
    """Seeding returns 5 and a second call does not duplicate records."""
    assert seed(tmp_path) == {"conversations": 5}
    assert seed(tmp_path) == {"conversations": 5}


def test_seed_reset_rebuilds_the_file(tmp_path: Path) -> None:
    """Reset deletes the store file and seeds it again."""
    seed(tmp_path)
    db = open_docs(tmp_path / "assistant_docs.json")
    service = AssistantService(
        TinyDbConversationRepository(db), clock=lambda: FIXED_NOW
    )
    service.send_message(133, "conv_7f3a9c21", "Loja atrasada")
    db.close()
    assert seed(tmp_path, reset=True) == {"conversations": 5}
    again = build_service(tmp_path).send_message(
        133, "conv_7f3a9c21", "Já toquei em Cheguei"
    )
    assert again.reply_id == "msg_0002"


def test_seeded_follow_up_reproduces_contract_example(tmp_path: Path) -> None:
    """Tapping Cheguei in the seeded conversation returns the contract's follow-up."""
    seed(tmp_path)
    result = build_service(tmp_path).send_message(
        133, "conv_7f3a9c21", "Já toquei em Cheguei"
    )
    assert result.conversation_id == "conv_7f3a9c21"
    assert result.reply_id == "msg_0002"
    assert result.reply_text.startswith("Ótimo. Aguarde mais alguns minutos na porta.")
    assert result.quick_replies == ("Falar com suporte",)


def test_seed_replies_agree_with_the_rules(tmp_path: Path) -> None:
    """Each seeded assistant reply is what the rules give for its courier text."""
    seed(tmp_path)
    for record in load_seed(SEED_FILE):
        courier, reply = record["messages"][0], record["messages"][1]
        expected = match_intent(courier["text"])
        assert reply["text"] == expected.reply_text
        assert tuple(reply["quickReplies"]) == expected.quick_replies


def test_tinydb_round_trip_keeps_camel_case_quick_replies(tmp_path: Path) -> None:
    """Stored assistant messages keep quickReplies; courier messages omit them.

    Args:
        tmp_path: Temporary data folder provided by pytest.
    """
    db = open_docs(tmp_path / "assistant_docs.json")
    repo = TinyDbConversationRepository(db)
    service = AssistantService(
        conversations=repo,
        clock=lambda: FIXED_NOW,
        new_conversation_id=lambda: "conv_12345678",
    )
    service.send_message(133, None, "Cliente não atende")
    db.close()

    raw = open_docs(tmp_path / "assistant_docs.json").table("conversations").all()
    assert len(raw) == 1
    courier, assistant = raw[0]["messages"]
    assert "quickReplies" not in courier
    assert assistant["quickReplies"] == ["Já toquei em Cheguei", "Falar com suporte"]

    reloaded = TinyDbConversationRepository(open_docs(tmp_path / "assistant_docs.json"))
    loaded = reloaded.get("conv_12345678", 133)
    assert loaded is not None
    assert loaded.messages[1].quick_replies == (
        "Já toquei em Cheguei",
        "Falar com suporte",
    )
    assert reloaded.get("conv_12345678", 999) is None
