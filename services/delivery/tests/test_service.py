"""Use-case tests on a seeded SQLite store with fake ports."""

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from delivery.adapters import sqlite_store
from delivery.adapters.sqlite_store import SqliteUnitOfWork
from delivery.bootstrap import seed
from delivery.domain.models import EarningSource, RouteStatus
from delivery.service_layer.errors import (
    InvalidPeriod,
    InvalidTransition,
    NoCurrentRoute,
    RouteInProgress,
    RouteNotFound,
    RouteTaken,
)
from delivery.service_layer.service import DeliveryService

SAO_PAULO = timezone(timedelta(hours=-3))
MIRO = "rt-2026-1210-0042"
BENDITA = "rt-2026-1210-0043"
PADARIA = "rt-2026-1210-0040"
OTHER_COURIER = 101


class FixedClock:
    """Clock port fixed at one moment.

    Args:
        moment: The moment returned by ``now``.
    """

    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        """Return the fixed moment."""
        return self._moment


class FakeLoyalty:
    """Loyalty port that returns a constant add-on and records the calls."""

    def __init__(self, amount: float = 1.0) -> None:
        self.amount = amount
        self.calls: list[int] = []

    def add_on(self, driver_id: int) -> float:
        """Return the constant add-on and remember the courier."""
        self.calls.append(driver_id)
        return self.amount


class FakeGps:
    """GPS port that keeps the events in memory."""

    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def append(self, event: dict[str, Any]) -> None:
        """Keep one event."""
        self.events.append(event)


@pytest.fixture
def clock() -> FixedClock:
    """Tuesday 10 December 2026, 12:00 in São Paulo."""
    return FixedClock(datetime(2026, 12, 10, 12, 0, tzinfo=SAO_PAULO))


@pytest.fixture
def gps() -> FakeGps:
    """In-memory GPS port."""
    return FakeGps()


@pytest.fixture
def loyalty() -> FakeLoyalty:
    """Loyalty port with a 1.00 add-on."""
    return FakeLoyalty()


@pytest.fixture
def service(
    tmp_path: Path, clock: FixedClock, gps: FakeGps, loyalty: FakeLoyalty
) -> DeliveryService:
    """Delivery service on a freshly seeded store."""
    seed(tmp_path)
    return DeliveryService(
        uow_factory=lambda: SqliteUnitOfWork(tmp_path / "delivery.db"),
        gps_store=gps,
        loyalty=loyalty,
        clock=clock,
    )


def test_seed_counts_and_reset(tmp_path: Path) -> None:
    """Every entity holds 5 records; a second seed is a no-op; reset rebuilds the store."""
    counts = seed(tmp_path)
    assert counts == {
        "stores": 5,
        "courier_stats": 5,
        "routes": 5,
        "route_stops": 10,
        "earnings": 7,
        "promotions": 5,
        "gps_events": 5,
        "delivery_chats": 5,
    }
    assert seed(tmp_path) == counts
    assert seed(tmp_path, reset=True) == counts


def test_seed_reproduces_contract_examples(service: DeliveryService) -> None:
    """Week total 110.80, Ouro add-on 1.00, the in-progress route and 3 active promotions."""
    assert service.get_earnings(133, "WEEK").total == pytest.approx(110.80)
    current = service.current_route(133)
    assert current is not None
    assert (current.route_id, current.status) == (MIRO, RouteStatus.PICKED_UP)
    assert current.loyalty_add_on == 1.0
    assert [route.route_id for route in service.list_available_routes(133)] == [
        BENDITA,
        "rt-2026-1210-0044",
    ]
    assert [promo.promotion_id for promo in service.list_promotions(133)] == [
        "promo-0001",
        "promo-0002",
        "promo-0003",
    ]
    assert service.delivered_count_90d(133) == 620


def test_offline_courier_sees_no_routes(service: DeliveryService) -> None:
    """Going offline empties the available list; going online restores it."""
    assert service.set_availability(133, False) is False
    assert service.list_available_routes(133) == []
    assert service.set_availability(133, True) is True
    assert len(service.list_available_routes(133)) == 2


def test_listed_routes_carry_the_port_add_on(
    service: DeliveryService, loyalty: FakeLoyalty
) -> None:
    """The add-on of an available route comes from the loyalty port."""
    loyalty.amount = 2.5
    routes = service.list_available_routes(133)
    assert {route.loyalty_add_on for route in routes} == {2.5}


def test_accept_is_idempotent_for_the_same_courier(service: DeliveryService) -> None:
    """Accepting the same route again returns it unchanged."""
    route = service.accept_route(133, MIRO)
    assert route.driver_id == 133 and route.status is RouteStatus.PICKED_UP
    assert route.loyalty_add_on == 1.0


def test_delivered_route_cannot_be_accepted_again(service: DeliveryService) -> None:
    """A route already delivered is not available to accept, even for its courier."""
    with pytest.raises(RouteTaken):
        service.accept_route(133, PADARIA)


def test_accept_unknown_route(service: DeliveryService) -> None:
    """Unknown route ids raise RouteNotFound."""
    with pytest.raises(RouteNotFound):
        service.accept_route(133, "rt-missing")


def test_accept_taken_route_changes_nothing(service: DeliveryService) -> None:
    """A route held by another courier raises RouteTaken and keeps its owner."""
    service.accept_route(OTHER_COURIER, BENDITA)
    with pytest.raises(RouteTaken):
        service.accept_route(133, BENDITA)
    assert service.current_route(OTHER_COURIER) is not None
    assert all(
        route.route_id != BENDITA for route in service.list_available_routes(133)
    )


def test_second_route_while_one_is_open(service: DeliveryService) -> None:
    """A courier with a route in progress cannot accept another one."""
    with pytest.raises(RouteInProgress):
        service.accept_route(133, BENDITA)


def test_accept_sets_status_accepted(service: DeliveryService) -> None:
    """An accepted route becomes the current route with status ACCEPTED."""
    service.set_availability(OTHER_COURIER, True)
    route = service.accept_route(OTHER_COURIER, BENDITA)
    assert route.status is RouteStatus.ACCEPTED
    assert route.driver_id == OTHER_COURIER
    assert route.loyalty_add_on == 1.0


def test_status_must_follow_the_order(service: DeliveryService) -> None:
    """From PICKED_UP only DELIVERED is allowed."""
    with pytest.raises(InvalidTransition):
        service.advance_route(133, RouteStatus.ARRIVED_STORE)
    with pytest.raises(InvalidTransition):
        service.advance_route(133, RouteStatus.PICKED_UP)


def test_delivering_books_earnings_and_breakdown(
    service: DeliveryService, gps: FakeGps
) -> None:
    """Delivery returns 10.50 + 4.00 + 1.00 = 15.50 and books the three earnings."""
    before = service.get_earnings(133, "DAY")
    route, breakdown = service.advance_route(133, RouteStatus.DELIVERED)

    assert route.status is RouteStatus.DELIVERED
    assert breakdown is not None
    assert (breakdown.base, breakdown.promo, breakdown.loyalty, breakdown.total) == (
        10.5,
        4.0,
        1.0,
        15.5,
    )
    after = service.get_earnings(133, "DAY")
    assert after.total == pytest.approx(before.total + 15.5)
    assert len(after.entries) == len(before.entries) + 3
    assert after.totals_by_source[EarningSource.PROMO] == pytest.approx(
        before.totals_by_source.get(EarningSource.PROMO, 0.0) + 4.0
    )
    assert service.delivered_count_90d(133) == 621
    assert service.current_route(133) is None
    assert [event["status"] for event in gps.events] == ["DELIVERED"]


def test_no_current_route_to_advance(service: DeliveryService) -> None:
    """After delivery there is nothing left to advance."""
    service.advance_route(133, RouteStatus.DELIVERED)
    with pytest.raises(NoCurrentRoute):
        service.advance_route(133, RouteStatus.DELIVERED)


def test_status_steps_emit_gps_events(service: DeliveryService, gps: FakeGps) -> None:
    """Each status change appends one GPS event with the route and stop."""
    service.advance_route(133, RouteStatus.DELIVERED)
    assert len(gps.events) == 1
    assert gps.events[0]["delivery_id"] == MIRO
    assert gps.events[0]["driver_id"] == 133
    assert gps.events[0]["stop_seq"] == 2


def test_failed_delivery_rolls_back(
    service: DeliveryService, gps: FakeGps, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If one earning fails, the route status and earnings are unchanged."""
    original_add = sqlite_store.SqliteEarningRepository.add

    def failing_add(self: Any, earning: Any) -> None:
        if earning.source is EarningSource.PROMO:
            raise RuntimeError("disk full")
        original_add(self, earning)

    monkeypatch.setattr(sqlite_store.SqliteEarningRepository, "add", failing_add)
    with pytest.raises(RuntimeError):
        service.advance_route(133, RouteStatus.DELIVERED)

    current = service.current_route(133)
    assert current is not None and current.status is RouteStatus.PICKED_UP
    assert len(service.get_earnings(133, "MONTH").entries) == 7
    assert gps.events == []


def test_earnings_by_period(service: DeliveryService) -> None:
    """DAY sums the entries of today, WEEK the last seven days, MONTH the month."""
    assert service.get_earnings(133, "DAY").total == pytest.approx(62.30)
    assert service.get_earnings(133, "WEEK").total == pytest.approx(110.80)
    assert service.get_earnings(133, "MONTH").total == pytest.approx(110.80)


def test_earnings_rejects_unknown_period(service: DeliveryService) -> None:
    """Only DAY, WEEK and MONTH are valid periods."""
    with pytest.raises(InvalidPeriod):
        service.get_earnings(133, "YEAR")


def test_book_earning_from_another_service(service: DeliveryService) -> None:
    """A MISSION earning booked through the port shows up in the period."""
    earning_id = service.book_earning(133, 15.0, "MISSION", "Missão teste")
    assert earning_id.startswith("earn-")
    report = service.get_earnings(133, "DAY")
    assert any(entry.earning_id == earning_id for entry in report.entries)
    assert report.total == pytest.approx(62.30 + 15.0)


def test_book_earning_reuses_operation_reference(service: DeliveryService) -> None:
    """Retries with the same operation reference return one ledger row."""
    operation_ref = "claim-133-mis-2b8d4e77"
    first = service.book_earning(
        133, 8.0, "MISSION", "Faça 3 entregas hoje", operation_ref=operation_ref
    )
    second = service.book_earning(
        133, 8.0, "MISSION", "Faça 3 entregas hoje", operation_ref=operation_ref
    )
    assert first == second
    assert (
        sum(
            entry.earning_id == first
            for entry in service.get_earnings(133, "MONTH").entries
        )
        == 1
    )


def test_book_earning_validates_input(service: DeliveryService) -> None:
    """Negative amounts and unknown sources are rejected."""
    with pytest.raises(ValueError):
        service.book_earning(133, -1.0, "MISSION", "x")
    with pytest.raises(ValueError):
        service.book_earning(133, 1.0, "BONUS", "x")


def test_tinydb_failure_keeps_committed_route_event_for_recovery(
    tmp_path: Path,
    clock: FixedClock,
    loyalty: FakeLoyalty,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A document outage cannot undo completion and replay writes one event."""
    from delivery.adapters.tinydb_store import TinyDbGpsStore
    from lastmile_shared.stores import open_docs

    seed(tmp_path)
    store = TinyDbGpsStore(tmp_path / "delivery_docs.json")
    service = DeliveryService(
        uow_factory=lambda: SqliteUnitOfWork(tmp_path / "delivery.db"),
        gps_store=store,
        loyalty=loyalty,
        clock=clock,
    )
    before_earnings = service.get_earnings(133, "DAY")
    real_open_docs = open_docs

    def fail_docs(path: Path):
        raise OSError("document store unavailable")

    monkeypatch.setattr("delivery.adapters.tinydb_store.open_docs", fail_docs)
    route, _ = service.advance_route(133, RouteStatus.DELIVERED)
    assert route.status is RouteStatus.DELIVERED
    failed_attempts: list[tuple[str, str]] = []
    assert (
        service.reconcile_pending_events(
            on_reconciled=lambda event_id, outcome: failed_attempts.append(
                (event_id, outcome)
            )
        )
        == 0
    )
    assert len(failed_attempts) == 1
    assert failed_attempts[0][1] == "failed"
    assert "Delivery event reconciliation failed for event_id=" in caplog.text
    after_earnings = service.get_earnings(133, "DAY")
    assert len(after_earnings.entries) == len(before_earnings.entries) + 3
    assert after_earnings.total == pytest.approx(before_earnings.total + 15.5)

    monkeypatch.setattr("delivery.adapters.tinydb_store.open_docs", real_open_docs)
    successful_attempts: list[tuple[str, str]] = []
    assert (
        service.reconcile_pending_events(
            on_reconciled=lambda event_id, outcome: successful_attempts.append(
                (event_id, outcome)
            )
        )
        == 1
    )
    assert successful_attempts == [(failed_attempts[0][0], "success")]
    assert service.reconcile_pending_events() == 0
    docs = real_open_docs(tmp_path / "delivery_docs.json")
    try:
        events = docs.table("gps_events").search(
            lambda event: event.get("delivery_id") == MIRO
            and event.get("status") == "DELIVERED"
        )
    finally:
        docs.close()
    assert len(events) == 1


def test_replay_after_tinydb_upsert_before_ack_does_not_duplicate(
    tmp_path: Path, clock: FixedClock, loyalty: FakeLoyalty
) -> None:
    """A crash after document upsert is safe because replay uses event_id."""
    from delivery.adapters.tinydb_store import TinyDbGpsStore
    from lastmile_shared.stores import open_docs

    seed(tmp_path)

    class AckLostStore(TinyDbGpsStore):
        fail = True

        def append(self, event: dict[str, Any]) -> None:
            super().append(event)
            if self.fail:
                self.fail = False
                raise OSError("ack lost")

    store = AckLostStore(tmp_path / "delivery_docs.json")
    service = DeliveryService(
        uow_factory=lambda: SqliteUnitOfWork(tmp_path / "delivery.db"),
        gps_store=store,
        loyalty=loyalty,
        clock=clock,
    )
    service.advance_route(133, RouteStatus.DELIVERED)
    restarted = DeliveryService(
        uow_factory=lambda: SqliteUnitOfWork(tmp_path / "delivery.db"),
        gps_store=TinyDbGpsStore(tmp_path / "delivery_docs.json"),
        loyalty=loyalty,
        clock=clock,
    )
    assert restarted.reconcile_pending_events() == 1
    docs = open_docs(tmp_path / "delivery_docs.json")
    try:
        events = docs.table("gps_events").search(
            lambda event: event.get("delivery_id") == MIRO
            and event.get("status") == "DELIVERED"
        )
    finally:
        docs.close()
    assert len(events) == 1


def test_existing_delivery_files_migrate_without_losing_earnings_or_events(
    tmp_path: Path,
) -> None:
    """Keep-data migration adds outbox and operation refs without resetting seeds."""
    counts = seed(tmp_path)
    conn = sqlite3.connect(tmp_path / "delivery.db")
    old_earnings = conn.execute(
        "SELECT earning_id, amount FROM earnings ORDER BY earning_id"
    ).fetchall()
    conn.execute("DROP TABLE gps_outbox")
    conn.execute(
        "CREATE TABLE earnings_legacy (earning_id TEXT PRIMARY KEY, driver_id INTEGER NOT NULL, "
        "route_id TEXT, source TEXT NOT NULL, label TEXT NOT NULL, amount REAL NOT NULL, "
        "occurred_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO earnings_legacy SELECT earning_id, driver_id, route_id, source, label, "
        "amount, occurred_at FROM earnings"
    )
    conn.execute("DROP TABLE earnings")
    conn.execute("ALTER TABLE earnings_legacy RENAME TO earnings")
    conn.execute(
        "CREATE INDEX earnings_driver_date ON earnings(driver_id, occurred_at)"
    )
    conn.commit()
    conn.close()

    from lastmile_shared.stores import open_docs

    docs = open_docs(tmp_path / "delivery_docs.json")
    try:
        before_events = len(docs.table("gps_events"))
    finally:
        docs.close()
    assert seed(tmp_path) == counts
    conn = sqlite3.connect(tmp_path / "delivery.db")
    try:
        assert (
            conn.execute(
                "SELECT earning_id, amount FROM earnings ORDER BY earning_id"
            ).fetchall()
            == old_earnings
        )
        assert "operation_ref" in {
            row[1] for row in conn.execute("PRAGMA table_info(earnings)")
        }
        assert conn.execute("SELECT COUNT(*) FROM gps_outbox").fetchone()[0] == 0
    finally:
        conn.close()
    docs = open_docs(tmp_path / "delivery_docs.json")
    try:
        assert len(docs.table("gps_events")) == before_events
    finally:
        docs.close()


def test_promotions_drop_expired_ones(
    tmp_path: Path, gps: FakeGps, loyalty: FakeLoyalty
) -> None:
    """A promotion that ended before the clock is not listed."""
    seed(tmp_path)
    late = FixedClock(datetime(2026, 12, 10, 23, 0, tzinfo=SAO_PAULO))
    service = DeliveryService(
        uow_factory=lambda: SqliteUnitOfWork(tmp_path / "delivery.db"),
        gps_store=gps,
        loyalty=loyalty,
        clock=late,
    )
    assert [p.promotion_id for p in service.list_promotions(133)] == [
        "promo-0001",
        "promo-0002",
    ]
