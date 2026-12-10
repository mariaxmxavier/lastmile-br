-- Relational store of the delivery service (file: data/mock/delivery.db).
-- Keys follow docs/decisoes/bancos-relacional-e-nao-relacional.md.

CREATE TABLE stores (
    store_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    district TEXT NOT NULL,
    city TEXT NOT NULL
);

CREATE TABLE courier_stats (
    driver_id INTEGER PRIMARY KEY,
    deliveries_90d_baseline INTEGER NOT NULL CHECK (deliveries_90d_baseline >= 0),
    available INTEGER NOT NULL DEFAULT 0 CHECK (available IN (0, 1))
);

CREATE TABLE routes (
    route_id TEXT PRIMARY KEY,
    driver_id INTEGER REFERENCES courier_stats (driver_id),
    status TEXT NOT NULL CHECK (
        status IN ('AVAILABLE', 'ACCEPTED', 'ARRIVED_STORE', 'PICKED_UP', 'DELIVERED')
    ),
    value REAL NOT NULL CHECK (value >= 0),
    distance_km REAL NOT NULL CHECK (distance_km >= 0),
    eta_min INTEGER NOT NULL CHECK (eta_min >= 0),
    promo REAL CHECK (promo IS NULL OR promo >= 0),
    loyalty_add_on REAL CHECK (loyalty_add_on IS NULL OR loyalty_add_on >= 0),
    -- An unassigned route is AVAILABLE; an assigned route is never AVAILABLE.
    CHECK ((driver_id IS NULL) = (status = 'AVAILABLE'))
);

-- A courier has at most one route in progress (the 409 ROUTE_IN_PROGRESS rule).
CREATE UNIQUE INDEX routes_one_open_per_driver
    ON routes (driver_id)
    WHERE driver_id IS NOT NULL AND status <> 'DELIVERED';

CREATE TABLE route_stops (
    route_id TEXT NOT NULL REFERENCES routes (route_id),
    seq INTEGER NOT NULL CHECK (seq >= 1),
    kind TEXT NOT NULL CHECK (kind IN ('STORE', 'CUSTOMER')),
    store_id INTEGER REFERENCES stores (store_id),
    name TEXT NOT NULL,
    district TEXT NOT NULL,
    PRIMARY KEY (route_id, seq)
);

CREATE TABLE earnings (
    earning_id TEXT PRIMARY KEY,
    driver_id INTEGER NOT NULL REFERENCES courier_stats (driver_id),
    route_id TEXT REFERENCES routes (route_id),
    source TEXT NOT NULL CHECK (source IN ('DELIVERY', 'PROMO', 'LOYALTY', 'MISSION', 'RANKING')),
    label TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    occurred_at TEXT NOT NULL, -- ISO 8601 with offset, for example 2026-12-07T19:40:00-03:00
    operation_ref TEXT UNIQUE
);

CREATE INDEX earnings_driver_date ON earnings (driver_id, occurred_at);

CREATE TABLE gps_outbox (
    event_id TEXT PRIMARY KEY,
    delivery_id TEXT NOT NULL,
    driver_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    stop_seq INTEGER NOT NULL,
    recorded_at TEXT NOT NULL,
    delivered_at TEXT
);
CREATE INDEX gps_outbox_pending ON gps_outbox (event_id) WHERE delivered_at IS NULL;

CREATE TABLE promotions (
    promotion_id TEXT PRIMARY KEY,
    driver_id INTEGER NOT NULL REFERENCES courier_stats (driver_id),
    kind TEXT NOT NULL CHECK (kind IN ('EXCLUSIVE', 'ZONE', 'ROUTE')),
    title TEXT NOT NULL,
    max_amount REAL NOT NULL CHECK (max_amount >= 0),
    progress_current INTEGER NOT NULL CHECK (progress_current >= 0),
    progress_target INTEGER NOT NULL CHECK (progress_target >= 1),
    ends_at TEXT NOT NULL, -- ISO 8601 with offset
    zone_code TEXT,
    zone_name TEXT,
    CHECK ((zone_code IS NULL) = (zone_name IS NULL))
);
