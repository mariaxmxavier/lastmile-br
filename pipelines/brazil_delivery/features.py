"""Derived delivery features and category profiles for the synthetic pipeline.

Both functions operate on the shared ``base`` frame built by ``io_data.load_base``.
The category is the lowercase driver modal (motoboy, bike, electric_bike).
Missing or invalid values are imputed and tagged with a ``*_source`` column
(ORIGINAL or IMPUTED). Profiles use ORIGINAL-observed values only.
"""

import numpy as np
import pandas as pd

DURATION_QS = (0.25, 0.5, 0.75, 0.95, 0.99)
DISTANCE_QS = (0.05, 0.25, 0.5, 0.75, 0.95)
DEFAULT_SEED = 42


def _f(value):
    """Converts a scalar to float, mapping NaN to None.

    Args:
        value: Numeric scalar.

    Returns:
        A float, or None when the value is missing.
    """
    return None if pd.isna(value) else float(value)


def _pct_dict(values, qs):
    """Builds a {"P25": ..., "P50": ...} dict of quantiles.

    Args:
        values: Numeric Series.
        qs: Iterable of quantiles in [0, 1].

    Returns:
        Dict keyed by percentile label, values JSON-serialisable floats or None.
    """
    return {f"P{round(q * 100)}": _f(values.quantile(q)) for q in qs}


def _impute_by_category(values, observed, category, rng, lo=0.05, hi=0.95):
    """Fills unobserved entries by sampling observed values of the same category.

    The donor pool is restricted to observed values between the category
    ``lo`` and ``hi`` quantiles, so imputed values never come from the tails.

    Args:
        values: Numeric Series to fill.
        observed: Boolean Series, True where the value is an original observation.
        category: Series with the category of each row.
        rng: numpy random Generator.
        lo: Lower quantile of the donor band.
        hi: Upper quantile of the donor band.

    Returns:
        A float Series equal to ``values`` with unobserved entries sampled.
    """
    filled = values.astype("float64").copy()
    obs_vals = filled[observed]
    obs_cat = category[observed]
    grouped = obs_vals.groupby(obs_cat)
    lows = obs_cat.map(grouped.quantile(lo))
    highs = obs_cat.map(grouped.quantile(hi))
    in_band = (obs_vals >= lows) & (obs_vals <= highs)
    pools = obs_vals[in_band].groupby(obs_cat[in_band])
    for name, pool in pools:
        need = ~observed & (category == name)
        count = int(need.sum())
        if count:
            filled.loc[need] = rng.choice(pool.to_numpy(), size=count)
    return filled


def add_features(base, rng=None):
    """Adds imputed values, derived features, anomaly flags and scenario labels.

    Imputation (all tagged with a source column):
        start_ts: created time plus the category median created-to-delivering
            lag when the delivering time is missing (start_ts_source).
        duration_min: sampled from observed durations of the same category, within
            its P5-P95 band, when missing or <= 0 (duration_source).
        delivery_distance_meters: sampled from observed positive distances of the
            same category, within its P5-P95 band, when <= 0 or above the
            category P99 (distance_source).

    Category thresholds (P95/P99 duration, P99 speed) use ORIGINAL-observed
    rows only. Anomaly flags apply only to those rows. eligible is True for all
    rows and is kept for compatibility. AMBIGUOUS scenarios are assigned later
    by geo.py from GPS offsets.

    Args:
        base: Shared base frame, one row per delivery_id.
        rng: Optional numpy random Generator. Defaults to
            ``np.random.default_rng(42)``.

    Returns:
        A copy of base with category, delivery_hour, eligible, speed_kmh,
        duration_anomaly, gps_eligible, anomaly_flag, driver_hist_deliveries,
        driver_hist_cancel_rate, scenario, duration_stratum and the source
        columns start_ts_source, duration_source, distance_source.
    """
    if rng is None:
        rng = np.random.default_rng(DEFAULT_SEED)
    df = base.copy()
    df["category"] = df["driver_modal"]
    cat = df["category"]

    created = df["created_ts"]
    lag_min = (df["start_ts"] - created).dt.total_seconds() / 60
    lag_ok = df["start_ts"].notna() & created.notna() & (lag_min >= 0)
    median_lag = lag_min[lag_ok].groupby(cat[lag_ok]).median()
    start_observed = df["start_ts"].notna()
    df["start_ts_source"] = np.where(start_observed, "ORIGINAL", "IMPUTED")
    lag_fill = pd.to_timedelta(cat.map(median_lag), unit="min")
    df["start_ts"] = df["start_ts"].where(start_observed, created + lag_fill)
    df["delivery_hour"] = df["start_ts"].dt.hour

    dur = df["duration_min"]
    dur_observed = dur.notna() & (dur > 0)
    df["duration_source"] = np.where(dur_observed, "ORIGINAL", "IMPUTED")
    df["duration_min"] = _impute_by_category(dur, dur_observed, cat, rng)

    dist = df["delivery_distance_meters"].astype("float64")
    positive = dist > 0
    dist_p99 = dist[positive].groupby(cat[positive]).quantile(0.99)
    dist_observed = positive & (dist <= cat.map(dist_p99))
    df["distance_source"] = np.where(dist_observed, "ORIGINAL", "IMPUTED")
    df["delivery_distance_meters"] = _impute_by_category(dist, dist_observed, cat, rng)

    df["eligible"] = True
    observed = (df["duration_source"] == "ORIGINAL") & (
        df["distance_source"] == "ORIGINAL"
    )
    df["speed_kmh"] = (df["delivery_distance_meters"] / 1000) / (
        df["duration_min"] / 60
    )

    obs_rows = df.loc[observed]
    dur_p95 = obs_rows.groupby("category")["duration_min"].quantile(0.95)
    dur_p99 = obs_rows.groupby("category")["duration_min"].quantile(0.99)
    speed_p99 = obs_rows.groupby("category")["speed_kmh"].quantile(0.99)

    df["duration_anomaly"] = observed & (df["duration_min"] > cat.map(dur_p95))
    df["gps_eligible"] = df["duration_min"] <= cat.map(dur_p99)
    speed_flag = observed & (df["speed_kmh"] > cat.map(speed_p99))
    df["anomaly_flag"] = np.select(
        [speed_flag, df["duration_anomaly"]],
        ["IMPLAUSIBLE_SPEED", "LONG_DURATION"],
        default="NONE",
    )

    df["driver_hist_deliveries"] = df.groupby("driver_id")["delivery_id"].transform(
        "size"
    )
    cancelled = df["delivery_status"] == "CANCELLED"
    df["driver_hist_cancel_rate"] = cancelled.groupby(df["driver_id"]).transform("mean")

    failed = (df["delivery_status"] != "DELIVERED") | (df["order_status"] == "CANCELED")
    df["scenario"] = np.select(
        [failed, df["anomaly_flag"] != "NONE"],
        ["FAILED", "ANOMALOUS"],
        default="SUCCESS",
    )

    ranks = df["duration_min"].rank(method="first")
    df["duration_stratum"] = pd.qcut(ranks, 5, labels=[f"Q{i}" for i in range(1, 6)])
    return df


def compute_profiles(df):
    """Summarises volumes, durations, peak hours, distances, statuses and speeds.

    Durations, distances, speeds and peak hours use ORIGINAL-observed values
    only. Volumes and status counts use all rows.

    Args:
        df: Frame returned by add_features.

    Returns:
        A JSON-serialisable dict with keys volume_by_category,
        volume_by_category_status, duration_min_percentiles, peak_hours,
        distance_m_percentiles, delivery_status, speed_kmh_percentiles, n_rows
        and n_observed.
    """
    dur_obs = df.loc[df["duration_source"] == "ORIGINAL"]
    dist_obs = df.loc[df["distance_source"] == "ORIGINAL"]
    speed_obs = df.loc[
        (df["duration_source"] == "ORIGINAL") & (df["distance_source"] == "ORIGINAL")
    ]
    hour_obs = df.loc[df["start_ts_source"] == "ORIGINAL"]

    volume_by_category = {
        str(cat): int(n) for cat, n in df.groupby("category").size().items()
    }
    volume_by_category_status = {}
    for (cat, status), n in df.groupby(["category", "delivery_status"]).size().items():
        volume_by_category_status.setdefault(str(cat), {})[str(status)] = int(n)

    duration = {
        str(cat): _pct_dict(sub, DURATION_QS)
        for cat, sub in dur_obs.groupby("category")["duration_min"]
    }
    duration["OVERALL"] = _pct_dict(dur_obs["duration_min"], DURATION_QS)

    peak_hours = {}
    hours = hour_obs.dropna(subset=["delivery_hour"]).groupby("category")[
        "delivery_hour"
    ]
    for cat, sub in hours:
        counts = sub.astype(int).value_counts().sort_index()
        top = counts.sort_values(ascending=False, kind="stable").head(3)
        peak_hours[str(cat)] = [int(h) for h in top.index]

    distance = {
        str(cat): _pct_dict(sub, DISTANCE_QS)
        for cat, sub in dist_obs.groupby("category")["delivery_distance_meters"]
    }

    total = len(df)
    status = {
        str(s): {"count": int(n), "share": float(n / total)}
        for s, n in df["delivery_status"].value_counts().items()
    }

    speed = {
        str(cat): {"P50": _f(sub.quantile(0.5)), "P99": _f(sub.quantile(0.99))}
        for cat, sub in speed_obs.groupby("category")["speed_kmh"]
    }

    return {
        "volume_by_category": volume_by_category,
        "volume_by_category_status": volume_by_category_status,
        "duration_min_percentiles": duration,
        "peak_hours": peak_hours,
        "distance_m_percentiles": distance,
        "delivery_status": status,
        "speed_kmh_percentiles": speed,
        "n_rows": int(total),
        "n_observed": int(len(speed_obs)),
    }
