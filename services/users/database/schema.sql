-- Users service: relational store (SQLite), file data/mock/users.db.
-- Keys follow docs/decisoes/bancos-relacional-e-nao-relacional.md.

CREATE TABLE IF NOT EXISTS drivers (
    driver_id           INTEGER PRIMARY KEY,
    courier_id          TEXT    NOT NULL UNIQUE,
    name                TEXT    NOT NULL,
    city                TEXT    NOT NULL,
    state               TEXT    NOT NULL CHECK (length(state) = 2),
    driver_modal        TEXT    NOT NULL CHECK (driver_modal IN ('MOTO', 'BIKE')),
    driver_type         TEXT    NOT NULL,
    photo_url           TEXT,
    joined_at           TEXT    NOT NULL,
    online_hours_28d    INTEGER NOT NULL CHECK (online_hours_28d >= 0),
    score_level         INTEGER CHECK (score_level IS NULL OR score_level BETWEEN 1 AND 3),
    score_updated_at    TEXT    NOT NULL,
    indicator_delivered   REAL CHECK (indicator_delivered IS NULL OR indicator_delivered BETWEEN 0 AND 100),
    indicator_collected   REAL CHECK (indicator_collected IS NULL OR indicator_collected BETWEEN 0 AND 100),
    indicator_ratings     REAL CHECK (indicator_ratings IS NULL OR indicator_ratings BETWEEN 1 AND 5),
    indicator_punctuality REAL CHECK (indicator_punctuality IS NULL OR indicator_punctuality >= 0),
    indicator_attendance  REAL CHECK (indicator_attendance IS NULL OR indicator_attendance BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS score_weeks (
    driver_id   INTEGER NOT NULL REFERENCES drivers (driver_id),
    week_start  TEXT    NOT NULL,
    score_level INTEGER NOT NULL CHECK (score_level BETWEEN 1 AND 3),
    PRIMARY KEY (driver_id, week_start)
);

CREATE INDEX IF NOT EXISTS ix_score_weeks_driver_week
    ON score_weeks (driver_id, week_start DESC);
