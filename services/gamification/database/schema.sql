-- Gamification store (SQLite, data/mock/gamification.db). Relational: money, status rules, ranking.
-- Owned by the gamification service only. Foreign keys are enforced by connect_sqlite().
--
-- driver_id columns reference drivers in the users service. That table lives in
-- another database file, so no FOREIGN KEY is declared here (a service never reads
-- another service's tables; the decision record allows this only through ports).
--
-- Ranking position rule: position = 1 + (listed rows with more points) + rivals_ahead.
-- The store holds only the 5 seed rows per entity, but the ranking must reach #12 for
-- the demo courier. rivals_ahead is a simulated offset: the unlisted rivals ranked above
-- that courier. cutoff_points is the simulated points of position #10, used for nextTier
-- when #10 is not among the listed rows. Both are documented simulation fields.

CREATE TABLE missions (
    mission_id        TEXT PRIMARY KEY,
    driver_id         INTEGER NOT NULL,
    title             TEXT NOT NULL,
    period            TEXT NOT NULL CHECK (period IN ('DAILY', 'WEEKLY', 'MONTHLY')),
    progress_current  INTEGER NOT NULL CHECK (progress_current >= 0),
    progress_target   INTEGER NOT NULL CHECK (progress_target >= 1),
    reward_kind       TEXT NOT NULL CHECK (reward_kind IN ('MONEY', 'XP')),
    reward_amount     REAL NOT NULL CHECK (reward_amount >= 0),
    ends_at           TEXT NOT NULL,
    status            TEXT NOT NULL CHECK (status IN ('ACTIVE', 'COMPLETED', 'CLAIMED')),
    earning_id        TEXT
);
CREATE INDEX ix_missions_driver ON missions (driver_id, status);

CREATE TABLE mission_claims (
    operation_ref TEXT PRIMARY KEY,
    driver_id INTEGER NOT NULL,
    mission_id TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    label TEXT NOT NULL,
    earning_id TEXT
);
CREATE INDEX ix_mission_claims_pending ON mission_claims (operation_ref)
    WHERE earning_id IS NULL;

CREATE TABLE badges (
    badge_id     TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    unlock_hint  TEXT NOT NULL
);

CREATE TABLE driver_badges (
    driver_id   INTEGER NOT NULL,
    badge_id    TEXT NOT NULL REFERENCES badges (badge_id),
    earned_at   TEXT NOT NULL,
    PRIMARY KEY (driver_id, badge_id)
);

CREATE TABLE ranking_points (
    city            TEXT NOT NULL,
    month           TEXT NOT NULL CHECK (month GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]'),
    driver_id       INTEGER NOT NULL,
    display_name    TEXT NOT NULL,
    deliveries      INTEGER NOT NULL CHECK (deliveries >= 0),
    score_level     INTEGER NOT NULL CHECK (score_level IN (1, 2, 3)),
    points          REAL NOT NULL CHECK (points >= 0),
    rivals_ahead    INTEGER NOT NULL DEFAULT 0 CHECK (rivals_ahead >= 0),
    cutoff_points   REAL CHECK (cutoff_points IS NULL OR cutoff_points >= 0),
    PRIMARY KEY (city, month, driver_id)
);
