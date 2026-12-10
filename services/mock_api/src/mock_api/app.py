"""FastAPI composition root of the simulated backend.

Seeds the stores, builds the four services, wires their ports in process and
mounts each service router on one app. Run from the repository root::

    services/.venv/Scripts/python -m uvicorn mock_api.app:app --app-dir services/mock_api/src --port 8000

Set ``LASTMILE_KEEP_DATA=1`` to keep the stores between starts. By default
every start resets them, so each demo begins from the same seed.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SERVICES_DIR = Path(__file__).resolve().parents[3]
for _src in sorted(_SERVICES_DIR.glob("*/src")):
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from assistant import bootstrap as assistant_bootstrap  # noqa: E402
from assistant.entrypoints import http as assistant_http  # noqa: E402
from assistant.service_layer.service import AssistantService  # noqa: E402
from delivery import bootstrap as delivery_bootstrap  # noqa: E402
from delivery.entrypoints import http as delivery_http  # noqa: E402
from delivery.service_layer.service import DeliveryService  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from gamification import bootstrap as gamification_bootstrap  # noqa: E402
from gamification.entrypoints import http as gamification_http  # noqa: E402
from gamification.service_layer.service import GamificationService  # noqa: E402
from lastmile_shared import stores as shared_stores  # noqa: E402
from lastmile_shared.http import ApiError, api_error_handler  # noqa: E402
from users import bootstrap as users_bootstrap  # noqa: E402
from users.entrypoints import http as users_http  # noqa: E402
from users.service_layer.services import UsersService  # noqa: E402

from mock_api.ports import (  # noqa: E402
    DeliveryStatsAdapter,
    EarningsAdapter,
    LoyaltyBridge,
    ScoreHistoryAdapter,
)
from mock_api.seed import seed_all  # noqa: E402

CORS_ORIGINS = ["http://localhost:3000"]


@dataclass(frozen=True)
class Services:
    """The four service objects behind the routers, kept on ``app.state``.

    Args:
        users: Courier profile and Score service.
        delivery: Routes, earnings and promotions service.
        assistant: Rule-based courier assistant service.
        gamification: Missions, badges, Fidelidade and ranking service.
    """

    users: UsersService
    delivery: DeliveryService
    assistant: AssistantService
    gamification: GamificationService


def create_app(data_dir: Path | None = None) -> FastAPI:
    """Build the simulated backend.

    The stores are seeded on every call. They are reset first unless the
    environment variable ``LASTMILE_KEEP_DATA`` is ``1``.

    Args:
        data_dir: Folder with the store files. Defaults to ``LASTMILE_DATA_DIR``
            or ``data/mock`` at the repository root.

    Returns:
        A FastAPI app with the four routers, the ApiError handler, CORS for the
        frontend dev server, and ``GET /health``.

    Raises:
        OSError: A store file cannot be created.
    """
    root = data_dir if data_dir is not None else shared_stores.data_dir()
    seed_all(root, reset=os.environ.get("LASTMILE_KEEP_DATA") != "1")

    users = users_bootstrap.build_service(root)
    loyalty = LoyaltyBridge()
    delivery = delivery_bootstrap.build_service(root, loyalty=loyalty)
    gamification = gamification_bootstrap.build_service(
        root,
        score_history=ScoreHistoryAdapter(users),
        delivery_stats=DeliveryStatsAdapter(delivery),
        earnings=EarningsAdapter(delivery),
    )
    loyalty.bind(gamification)
    assistant = assistant_bootstrap.build_service(root)

    app = FastAPI(title="LastMile BR simulated backend", version="1.0.0")
    app.state.services = Services(
        users=users,
        delivery=delivery,
        assistant=assistant,
        gamification=gamification,
    )
    app.state.data_dir = root
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(users_http.build_router(users))
    app.include_router(delivery_http.build_router(delivery))
    app.include_router(assistant_http.build_router(assistant))
    app.include_router(gamification_http.build_router(gamification))

    @app.get("/health")
    def health() -> dict[str, str]:
        """Report that the simulated backend is running.

        Returns:
            A fixed ``{"status": "ok"}`` body.
        """
        return {"status": "ok"}

    return app


_app: FastAPI | None = None


def __getattr__(name: str) -> Any:
    """Build the module-level ``app`` on first access.

    Lazy creation lets tests import this module without touching ``data/mock``.
    Uvicorn reads ``mock_api.app:app`` with ``getattr``, so it still works.

    Args:
        name: Attribute name requested from the module.

    Returns:
        The shared FastAPI app when ``name`` is ``"app"``.

    Raises:
        AttributeError: The attribute does not exist.
    """
    global _app
    if name != "app":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    if _app is None:
        _app = create_app()
    return _app
