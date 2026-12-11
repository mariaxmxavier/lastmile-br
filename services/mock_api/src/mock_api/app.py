"""FastAPI composition root of the simulated backend.

Seeds the stores, builds the four services, wires their ports in process and
mounts each service router on one app. Run from the repository root::

    services/.venv/Scripts/python -m uvicorn mock_api.app:app --app-dir services/mock_api/src --port 8000

Set ``LASTMILE_KEEP_DATA=1`` to keep the stores between starts. By default
every start resets them, so each demo begins from the same seed. Set
``LASTMILE_DEMO=1`` (the launcher does) to mount the demo-only reset route.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import os
import sys
from collections.abc import AsyncIterator
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any
from uuid import uuid4

_SERVICES_DIR = Path(__file__).resolve().parents[3]
for _src in sorted(_SERVICES_DIR.glob("*/src")):
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from assistant import bootstrap as assistant_bootstrap  # noqa: E402
from assistant.adapters.tinydb_conversations import (  # noqa: E402
    TinyDbConversationRepository,
)
from assistant.adapters.tinydb_lock import DOCUMENT_STORE_LOCK  # noqa: E402
from assistant.adapters.tinydb_route_conversations import (  # noqa: E402
    TinyDbRouteConversationRepository,
)
from assistant.entrypoints import http as assistant_http  # noqa: E402
from assistant.entrypoints import route_http as route_assistant_http  # noqa: E402
from assistant.service_layer.service import AssistantService  # noqa: E402
from assistant.service_layer.route_assistant import RouteAssistantService  # noqa: E402
from delivery import bootstrap as delivery_bootstrap  # noqa: E402
from delivery.entrypoints import http as delivery_http  # noqa: E402
from delivery.service_layer.service import DeliveryService  # noqa: E402
from fastapi import FastAPI, Response  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from gamification import bootstrap as gamification_bootstrap  # noqa: E402
from gamification.entrypoints import http as gamification_http  # noqa: E402
from gamification.service_layer.service import GamificationService  # noqa: E402
from lastmile_shared import stores as shared_stores  # noqa: E402
from lastmile_shared.http import ApiError, api_error_handler  # noqa: E402
from lastmile_shared.stores import open_docs  # noqa: E402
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

_SESSION_EVENT_PREFIX = "LASTMILE_SESSION_EVENT "
DEMO_RESET_PATH = "/demo/v1.0/reset"


class _DocsTable:
    """Table facade that resolves the current handle on every call.

    Args:
        docs: The reopenable document handle that owns the file.
        name: Collection name passed to ``TinyDB.table``.
    """

    def __init__(self, docs: "_ReopenableDocs", name: str) -> None:
        self._docs = docs
        self._name = name

    def __getattr__(self, attribute: str) -> Any:
        """Forward a table operation to the currently open handle.

        Args:
            attribute: Table method or attribute name, such as ``get``.

        Returns:
            The attribute of the current TinyDB table.
        """
        return getattr(self._docs.current(self._name), attribute)


class _ReopenableDocs:
    """TinyDB handle for the Assistant document file that a demo reset can reopen.

    The Assistant repositories cache a table for the life of the app, and TinyDB
    keeps its file open. Windows cannot delete an open file, so the demo reset
    closes this handle, reseeds the file, and reopens it. The repositories read
    through this object, so they see the reopened file without a rebuild.

    Args:
        path: TinyDB file that holds the Assistant documents.
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        self._db = open_docs(path)

    def table(self, name: str) -> _DocsTable:
        """Return a table facade for one collection.

        Args:
            name: Collection name.

        Returns:
            A facade that resolves the current handle on each call.
        """
        return _DocsTable(self, name)

    def current(self, name: str) -> Any:
        """Return the table of the currently open handle.

        Args:
            name: Collection name.

        Returns:
            The TinyDB table for ``name``.
        """
        return self._db.table(name)

    def close(self) -> None:
        """Release the file handle so the file can be deleted."""
        self._db.close()

    def reopen(self) -> None:
        """Open a new handle on the file after it has been reseeded."""
        self._db = open_docs(self._path)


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
    route_assistant: RouteAssistantService
    gamification: GamificationService


def create_app(
    data_dir: Path | None = None, *, recovery_interval_seconds: float | None = None
) -> FastAPI:
    """Build the simulated backend.

    The stores are seeded on every call. They are reset first unless the
    environment variable ``LASTMILE_KEEP_DATA`` is ``1``.

    Args:
        data_dir: Folder with the store files. Defaults to ``LASTMILE_DATA_DIR``
            or ``data/mock`` at the repository root.
        recovery_interval_seconds: Optional interval override for bounded
            background recovery passes. Defaults to 30 seconds.

    Returns:
        A FastAPI app with the four routers, the ApiError handler, CORS for the
        frontend dev server, and ``GET /health``. With ``LASTMILE_DEMO=1`` it
        also mounts the demo-only reset route.

    Raises:
        OSError: A store file cannot be created.
    """
    root = data_dir if data_dir is not None else shared_stores.data_dir()
    seed_all(root, reset=os.environ.get("LASTMILE_KEEP_DATA") != "1")
    demo_enabled = os.environ.get("LASTMILE_DEMO") == "1"
    reset_lock = threading.Lock()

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
    documents = _ReopenableDocs(root / assistant_bootstrap.DOCS_FILE)
    assistant = assistant_bootstrap.build_service(
        root, conversations=TinyDbConversationRepository(documents)
    )

    def route_is_active(driver_id: int, route_id: str) -> bool:
        """Check ownership by reading Delivery's current-route service port.

        Args:
            driver_id: Authenticated courier identifier.
            route_id: Requested route identifier.

        Returns:
            Whether the requested route is current for that courier.
        """
        route = delivery.current_route(driver_id)
        return route is not None and route.route_id == route_id

    route_model = None
    if os.environ.get("LASTMILE_ASSISTANT_QWEN", "1") == "1":
        from services.assistant.adapters.qwen.local_model import QwenLocalModel

        route_model = QwenLocalModel()
    route_assistant = assistant_bootstrap.build_route_service(
        root,
        route_is_active,
        conversations=TinyDbRouteConversationRepository(documents),
        model=route_model,
    )

    def record_recovery(operation_id: str, outcome: str) -> None:
        """Forward one stable storage operation outcome to the launcher.

        Args:
            operation_id: Stable outbox event or mission claim reference.
            outcome: ``success`` or ``failed`` from the reconciliation attempt.
        """
        _emit_session_event(
            {
                "event": "storage.recovery",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "operation_id": operation_id,
                "outcome": outcome,
            }
        )

    # Recover durable cross-store operations before serving requests.
    delivery.reconcile_pending_events(on_reconciled=record_recovery)
    gamification.reconcile_pending_claims(on_reconciled=record_recovery)

    interval = (
        recovery_interval_seconds
        if recovery_interval_seconds is not None
        else float(os.environ.get("LASTMILE_RECOVERY_INTERVAL_SECONDS", "30"))
    )
    if interval <= 0:
        raise ValueError("recovery interval must be positive")

    async def reconcile_periodically() -> None:
        """Retry bounded pending writes until the application shuts down."""
        while True:
            await asyncio.sleep(interval)
            for service_name, reconcile in (
                ("delivery:gps-outbox", delivery.reconcile_pending_events),
                ("gamification:mission-claims", gamification.reconcile_pending_claims),
            ):
                try:
                    reconcile(on_reconciled=record_recovery)
                except Exception:
                    record_recovery(service_name, "failed")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        """Start and cancel the periodic recovery task with the API lifespan.

        Args:
            _: FastAPI application entering or leaving its lifespan.

        Yields:
            Control to the ASGI server while the API is serving.
        """
        recovery_task = asyncio.create_task(reconcile_periodically())
        try:
            yield
        finally:
            recovery_task.cancel()
            await asyncio.gather(recovery_task, return_exceptions=True)

    app = FastAPI(
        title="LastMile BR simulated backend", version="1.0.0", lifespan=lifespan
    )
    app.state.services = Services(
        users=users,
        delivery=delivery,
        assistant=assistant,
        route_assistant=route_assistant,
        gamification=gamification,
    )
    app.state.data_dir = root
    app.add_exception_handler(ApiError, api_error_handler)
    frontend_origin = os.environ.get(
        "LASTMILE_FRONTEND_ORIGIN", "http://localhost:3000"
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[frontend_origin],
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def correlate_and_log_request(request: Any, call_next: Any) -> Any:
        """Attach a request ID and emit safe route metadata to the launcher.

        Args:
            request: Incoming HTTP request.
            call_next: Starlette handler for the remaining middleware and route.

        Returns:
            The response with its ``X-Request-ID`` header.
        """
        request_id = "req_" + uuid4().hex
        started = datetime.now(timezone.utc)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            response = Response(
                content="Internal Server Error",
                status_code=500,
                media_type="text/plain",
            )
            if request.headers.get("origin") == frontend_origin:
                response.headers["Access-Control-Allow-Origin"] = frontend_origin
                response.headers["Access-Control-Expose-Headers"] = "X-Request-ID"
                response.headers["Vary"] = "Origin"
        ended = datetime.now(timezone.utc)
        response.headers["X-Request-ID"] = request_id
        route = request.scope.get("route")
        route_template = getattr(route, "path", "Unmatched route")
        status = response.status_code
        _emit_session_event(
            {
                "event": "request.completed",
                "request_id": request_id,
                "method": request.method,
                "route": route_template,
                "started_at": started.isoformat(),
                "ended_at": ended.isoformat(),
                "status": status,
                "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                "outcome": (
                    "success"
                    if status < 400
                    else "client_error" if status < 500 else "server_error"
                ),
            }
        )
        return response

    app.include_router(users_http.build_router(users))
    app.include_router(delivery_http.build_router(delivery))
    app.include_router(assistant_http.build_router(assistant))
    app.include_router(route_assistant_http.build_route_router(route_assistant))
    app.include_router(gamification_http.build_router(gamification))

    capabilities: list[str] = []
    if demo_enabled:
        capabilities.append("reset")
        _mount_demo_reset(app, root, documents, reset_lock)

    @app.get("/health")
    def health() -> dict[str, Any]:
        """Report that the simulated backend is running and its capabilities.

        Returns:
            ``{"status": "ok", "capabilities": [...]}``. ``reset`` is listed
            only when the demo reset route is mounted.
        """
        return {"status": "ok", "capabilities": list(capabilities)}

    return app


def _mount_demo_reset(
    app: FastAPI,
    root: Path,
    documents: _ReopenableDocs,
    reset_lock: threading.Lock,
) -> None:
    """Mount ``POST /demo/v1.0/reset``, which reseeds every store in place.

    The route exists only in the local demo runtime (``LASTMILE_DEMO=1``) and is
    left out of the OpenAPI document. Concurrent resets run one at a time.

    Args:
        app: The app to mount the route on.
        root: Folder that holds the store files.
        documents: Assistant document handle to close and reopen around the reseed.
        reset_lock: Process lock that serializes resets.
    """

    @app.post(DEMO_RESET_PATH, status_code=204, include_in_schema=False)
    def reset_demo_data() -> Response:
        """Return every store to its seed.

        Returns:
            An empty ``204`` response once the stores are reseeded.
        """
        with reset_lock, DOCUMENT_STORE_LOCK:
            documents.close()
            try:
                seed_all(root, reset=True)
            finally:
                documents.reopen()
        return Response(status_code=204)


def _emit_session_event(event: dict[str, Any]) -> None:
    """Send an allowlist candidate over stdout for the launcher to persist."""
    print(
        _SESSION_EVENT_PREFIX + json.dumps(event, separators=(",", ":")),
        flush=True,
    )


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
