"""Composition helpers: seed the assistant document store and build services."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from assistant.adapters.tinydb_conversations import TinyDbConversationRepository
from assistant.service_layer.service import AssistantService
from lastmile_shared.stores import load_seed, open_docs

if TYPE_CHECKING:
    from assistant.service_layer.route_assistant import RouteAssistantService

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SEED_DIR = SERVICE_ROOT / "database" / "seed"
DOCS_FILE = "assistant_docs.json"


def seed(data_dir: Path, reset: bool = False) -> dict[str, int]:
    """Create or refresh ``assistant_docs.json`` from the versioned seed.

    Seeding a store that already has conversations is a no-op unless ``reset`` is set.

    Args:
        data_dir: Folder that holds the generated store files.
        reset: Delete the store file first, then seed it again.

    Returns:
        Record counts per collection, for example ``{"conversations": 5}``.
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / DOCS_FILE
    if reset and path.exists():
        path.unlink()
    db = open_docs(path)
    try:
        table = db.table("conversations")
        if len(table) == 0:
            table.insert_multiple(load_seed(SEED_DIR / "conversations.json"))
        return {"conversations": len(table)}
    finally:
        db.close()


def build_service(data_dir: Path, **ports: Any) -> AssistantService:
    """Wire the assistant service with the TinyDB adapter unless ports are given.

    Args:
        data_dir: Folder that holds ``assistant_docs.json``.
        **ports: Optional overrides passed to ``AssistantService``. The key
            ``conversations`` replaces the TinyDB repository; ``clock`` and
            ``new_conversation_id`` replace the defaults.

    Returns:
        A configured ``AssistantService``.
    """
    repository = ports.pop("conversations", None)
    if repository is None:
        repository = TinyDbConversationRepository(open_docs(data_dir / DOCS_FILE))
    return AssistantService(conversations=repository, **ports)


def build_route_service(
    data_dir: Path,
    route_is_active: Callable[[int, str], bool],
    **ports: Any,
) -> RouteAssistantService:
    """Wire route assistance with its Assistant-owned TinyDB repository.

    Args:
        data_dir: Folder holding the assistant document file.
        route_is_active: Read-only Delivery check for courier route ownership.
        **ports: Optional ``conversations`` repository, ``model``, and
            ``new_conversation_id`` overrides for composition and tests.

    Returns:
        Configured guarded route assistant service.
    """
    from assistant.adapters.tinydb_route_conversations import (
        TinyDbRouteConversationRepository,
    )
    from assistant.service_layer.route_assistant import RouteAssistantService

    repository = ports.pop("conversations", None)
    if repository is None:
        repository = TinyDbRouteConversationRepository(open_docs(data_dir / DOCS_FILE))
    return RouteAssistantService(
        conversations=repository,
        route_is_active=route_is_active,
        **ports,
    )
