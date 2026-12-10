"""Simulated destinations, courier stop points and simplified GPS events."""

import numpy as np
import pandas as pd

EARTH_R_M = 6_371_008.8
M_PER_DEG_LAT = 111_320.0
LAT_RANGE = (-34.0, 6.0)
LON_RANGE = (-74.0, -34.0)
GPS_COLUMNS = [
    "event_id",
    "delivery_id",
    "timestamp",
    "latitude",
    "longitude",
    "event_type",
    "distance_km",
    "expected_duration_min",
    "actual_duration_min",
    "is_simulated",
]


def _haversine_m(lat1, lon1, lat2, lon2):
    """Computes great-circle distances between paired coordinates.

    Args:
        lat1: Latitudes of the first points in degrees.
        lon1: Longitudes of the first points in degrees.
        lat2: Latitudes of the second points in degrees.
        lon2: Longitudes of the second points in degrees.

    Returns:
        Distances in metres as a float64 array.
    """
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = (
        np.sin(np.radians(lat2 - lat1) / 2) ** 2
        + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_R_M * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def _destination(lat0, lon0, ang, bearing):
    """Computes great-circle destinations from radian origins.

    Args:
        lat0: Origin latitudes in radians.
        lon0: Origin longitudes in radians.
        ang: Angular distances (distance / Earth radius).
        bearing: Bearings in radians.

    Returns:
        Tuple of destination latitudes and longitudes in degrees.
    """
    lat1 = np.arcsin(
        np.sin(lat0) * np.cos(ang) + np.cos(lat0) * np.sin(ang) * np.cos(bearing)
    )
    lon1 = lon0 + np.arctan2(
        np.sin(bearing) * np.sin(ang) * np.cos(lat0),
        np.cos(ang) - np.sin(lat0) * np.sin(lat1),
    )
    return np.degrees(lat1), (np.degrees(lon1) + 540.0) % 360.0 - 180.0


def _clip_box(lat, lon):
    """Clamps coordinates to the Brazil bounding box used by the checks.

    Args:
        lat: Latitudes in degrees.
        lon: Longitudes in degrees.

    Returns:
        Tuple of clamped latitudes and longitudes.
    """
    return np.clip(lat, *LAT_RANGE), np.clip(lon, *LON_RANGE)


def make_destinations(df, profiles, rng, offset_sd_m=15.0):
    """Simulates destinations and courier stop points for each delivery.

    The destination is the great-circle point at delivery_distance_meters from
    the origin along a uniform random bearing. Distances are already cleaned
    upstream, so the only guard is a final clip to the Brazil bounding box. The
    arrival (courier stop point) is the destination shifted by a Gaussian offset.
    The offset standard deviation is offset_sd_m scaled by the category median
    duration relative to the overall median, clipped to [0.5, 2] (assumption).
    SUCCESS rows whose GPS offset exceeds their category P75 become AMBIGUOUS.

    Args:
        df: Base frame with origin_lat, origin_lon, delivery_distance_meters,
            category, duration_min, scenario, gps_eligible.
        profiles: Profiles dict; profiles["gps_offset_m"] is set in place to
            {category: {"P25", "P50", "P75", "P95"}} over gps_eligible rows.
        rng: numpy Generator used for bearings and offsets.
        offset_sd_m: Base standard deviation of the stop-point offset in metres.

    Returns:
        A copy of df with dest_lat, dest_lon, arrival_lat, arrival_lon and
        gps_offset_m added, and scenario updated.
    """
    n = len(df)
    lat0 = np.radians(df["origin_lat"].to_numpy(np.float64))
    lon0 = np.radians(df["origin_lon"].to_numpy(np.float64))
    ang = df["delivery_distance_meters"].to_numpy(np.float64) / EARTH_R_M
    bearing = rng.uniform(0.0, 2 * np.pi, n)
    dest_lat, dest_lon = _destination(lat0, lon0, ang, bearing)
    dest_lat, dest_lon = _clip_box(dest_lat, dest_lon)

    med = df.groupby("category")["duration_min"].transform("median")
    scale = np.clip(med.to_numpy(np.float64) / df["duration_min"].median(), 0.5, 2.0)
    sd = offset_sd_m * scale
    north = rng.normal(0.0, sd)
    east = rng.normal(0.0, sd)
    arr_lat = dest_lat + north / M_PER_DEG_LAT
    arr_lon = dest_lon + east / (M_PER_DEG_LAT * np.cos(np.radians(dest_lat)))
    arr_lat, arr_lon = _clip_box(arr_lat, arr_lon)
    offset = _haversine_m(dest_lat, dest_lon, arr_lat, arr_lon)

    out = df.copy()
    out["dest_lat"] = dest_lat
    out["dest_lon"] = dest_lon
    out["arrival_lat"] = arr_lat
    out["arrival_lon"] = arr_lon
    out["gps_offset_m"] = offset

    elig = out["gps_eligible"].to_numpy(bool)
    q = (
        out.loc[elig]
        .groupby("category")["gps_offset_m"]
        .quantile([0.25, 0.5, 0.75, 0.95])
        .unstack()
    )
    q.columns = ["P25", "P50", "P75", "P95"]
    profiles["gps_offset_m"] = {
        cat: {k: float(v) for k, v in row.items()}
        for cat, row in q.to_dict("index").items()
    }

    p75 = out["category"].map(q["P75"]).to_numpy(np.float64)
    ambiguous = (out["scenario"].to_numpy() == "SUCCESS") & (offset > p75)
    out["scenario"] = np.where(ambiguous, "AMBIGUOUS", out["scenario"].to_numpy())
    return out


def make_gps_events(df, profiles):
    """Builds the two simplified GPS events for every delivery, vectorized.

    Each delivery yields a DEPARTURE event at the origin store (timestamp
    start_ts) and a closing event at the arrival point (timestamp start_ts plus
    duration_min). The closing event is ARRIVAL, or STOPPED for FAILED
    scenarios. No route or trajectory is generated.

    distance_km is the great-circle distance from origin to arrival (0 for
    DEPARTURE). expected_duration_min is the category P50 duration scaled by
    delivery_distance_meters / category P50 distance (assumption). Both rows of a
    delivery carry the same expectation. actual_duration_min is 0 for DEPARTURE
    and duration_min for the closing event.

    Args:
        df: Frame with delivery_id, category, scenario, start_ts, duration_min,
            delivery_distance_meters, origin_lat, origin_lon, arrival_lat and
            arrival_lon.
        profiles: Profiles dict with duration_min_percentiles[cat]["P50"] and
            distance_m_percentiles[cat]["P50"] for each category.

    Returns:
        DataFrame with GPS_COLUMNS, sorted by delivery then event order.
        event_id runs from 1 within this frame.
    """
    n = len(df)
    category = df["category"]
    p50_dur = category.map(
        {c: float(v["P50"]) for c, v in profiles["duration_min_percentiles"].items()}
    ).to_numpy(np.float64)
    p50_dist = category.map(
        {c: float(v["P50"]) for c, v in profiles["distance_m_percentiles"].items()}
    ).to_numpy(np.float64)
    dist_m = df["delivery_distance_meters"].to_numpy(np.float64)
    expected = np.round(p50_dur * dist_m / p50_dist, 1)

    dur_min = df["duration_min"].to_numpy(np.float64)
    start = pd.to_datetime(df["start_ts"]).to_numpy().astype("datetime64[s]")
    end = start + np.rint(dur_min * 60.0).astype(np.int64).astype("timedelta64[s]")

    o_lat = df["origin_lat"].to_numpy(np.float64)
    o_lon = df["origin_lon"].to_numpy(np.float64)
    a_lat = df["arrival_lat"].to_numpy(np.float64)
    a_lon = df["arrival_lon"].to_numpy(np.float64)
    stopped = (df["scenario"] == "FAILED").to_numpy(bool)
    ids = df["delivery_id"].to_numpy()
    dist_km = np.round(_haversine_m(o_lat, o_lon, a_lat, a_lon) / 1000.0, 3)

    departure = pd.DataFrame(
        {
            "delivery_id": ids,
            "timestamp": np.datetime_as_string(start, unit="s"),
            "latitude": np.round(o_lat, 6),
            "longitude": np.round(o_lon, 6),
            "event_type": "DEPARTURE",
            "distance_km": 0.0,
            "expected_duration_min": expected,
            "actual_duration_min": 0.0,
        },
        index=np.arange(n) * 2,
    )
    arrival = pd.DataFrame(
        {
            "delivery_id": ids,
            "timestamp": np.datetime_as_string(end, unit="s"),
            "latitude": np.round(a_lat, 6),
            "longitude": np.round(a_lon, 6),
            "event_type": np.where(stopped, "STOPPED", "ARRIVAL"),
            "distance_km": dist_km,
            "expected_duration_min": expected,
            "actual_duration_min": np.round(dur_min, 1),
        },
        index=np.arange(n) * 2 + 1,
    )
    events = (
        pd.concat([departure, arrival]).sort_index(kind="stable").reset_index(drop=True)
    )
    events.insert(0, "event_id", np.arange(1, 2 * n + 1, dtype=np.int64))
    events["is_simulated"] = True
    return events[GPS_COLUMNS]


def write_gps_csv(df, profiles, path):
    """Writes gps_events.csv with a single DataFrame write.

    Args:
        df: Frame accepted by make_gps_events.
        profiles: Profiles dict accepted by make_gps_events.
        path: Output CSV path; overwritten.

    Returns:
        Total number of GPS rows written.
    """
    events = make_gps_events(df, profiles)
    events.to_csv(path, index=False)
    return len(events)
