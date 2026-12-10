"""Integrity checks for the published Brazil delivery dataset.

Every check returns a dict with the keys ``name``, ``passed`` and ``detail``.
The GPS file holds two rows per delivery (about 760k rows), so it is read
whole with pandas.
"""

import json
from pathlib import Path

import pandas as pd

LAT_RANGE = (-34.0, 6.0)
LON_RANGE = (-74.0, -34.0)
GPS_TS_FORMAT = "%Y-%m-%dT%H:%M:%S"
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
GPS_START_TYPE = "DEPARTURE"
GPS_END_TYPES = ["ARRIVAL", "STOPPED"]
CHAT_MESSAGE_KEYS = {"message_id", "timestamp", "sender_role", "message_text"}
CHATS_REQUIRED = [
    "conversation_id",
    "delivery_id",
    "n_messages",
    "messages",
    "is_simulated",
]
DETAILS_REQUIRED = [
    "delivery_id",
    "address",
    "latitude",
    "longitude",
    "access_type",
    "is_simulated",
]
BASE_REQUIRED = [
    "delivery_id",
    "delivery_status",
    "driver_modal",
    "category",
    "start_ts",
    "duration_min",
    "delivery_distance_meters",
]
DRIVER_MODALS = {"motoboy", "bike", "electric_bike"}
PROCESSED_CHANNEL_NAME = "IFOOD APP"
# Phrases that claim a successful delivery. A message that also contains a
# negation ("não", "nunca", "nem") is treated as a negated statement.
CLAIM_PATTERN = r"\b(?:entreguei|entregue|entregado|entregamos|entrega (?:conclu[ií]da|realizada))\b"
NEGATION_PATTERN = r"\b(?:n[aã]o|nunca|nem)\b"


def _check(name: str, passed: bool, detail: str) -> dict:
    """Builds one check result.

    Args:
        name: Stable identifier of the check.
        passed: Whether the check passed.
        detail: Human-readable summary of the outcome.

    Returns:
        A dict with keys ``name``, ``passed`` and ``detail``.
    """
    return {"name": name, "passed": bool(passed), "detail": detail}


def _as_bool(series: pd.Series) -> pd.Series:
    """Converts a bool or string flag column to a boolean Series.

    Args:
        series: Values such as ``True``, ``"True"`` or ``"true"``.

    Returns:
        Boolean Series that is True where the flag is true.
    """
    return series.astype(str).str.strip().str.lower().isin(["true", "1"])


def _read_column(path: str | Path, column: str) -> pd.Series:
    """Reads one column of a CSV file, falling back from UTF-8 to latin-1.

    Args:
        path: CSV file path.
        column: Column name to read.

    Returns:
        The column as a string Series.
    """
    try:
        frame = pd.read_csv(path, usecols=[column], dtype=str, encoding="utf-8")
    except UnicodeDecodeError:
        frame = pd.read_csv(path, usecols=[column], dtype=str, encoding="latin-1")
    return frame[column]


def _delivery_ids(deliveries: pd.DataFrame | str | Path) -> pd.Index:
    """Returns the unique delivery ids from the raw deliveries table.

    Args:
        deliveries: Either a DataFrame with ``delivery_id`` or the path of
            ``deliveries.csv``.

    Returns:
        Unique delivery ids as strings.
    """
    if isinstance(deliveries, pd.DataFrame):
        ids = deliveries["delivery_id"]
    else:
        ids = _read_column(deliveries, "delivery_id")
    return pd.Index(ids.dropna().astype(str).unique())


def _missing_check(name: str, frame: pd.DataFrame, columns: list[str]) -> dict:
    """Checks that required columns exist and contain no missing values.

    Args:
        name: Identifier for the resulting check.
        frame: Table to inspect.
        columns: Required column names.

    Returns:
        A check result.
    """
    absent = [c for c in columns if c not in frame.columns]
    bad = {
        c: int(frame[c].isna().sum())
        for c in columns
        if c in frame.columns and frame[c].isna().any()
    }
    parts = []
    if absent:
        parts.append(f"absent columns: {absent}")
    if bad:
        parts.append(f"missing values: {bad}")
    detail = "; ".join(parts) or f"{len(columns)} required columns complete"
    return _check(name, not absent and not bad, detail)


def _manifest_check(manifest_before: dict, manifest_after: dict) -> dict:
    """Checks that the SHA-256 manifest is identical before and after the run.

    Args:
        manifest_before: Mapping of file name to SHA-256 hex digest, taken
            before the pipeline ran.
        manifest_after: Mapping of file name to SHA-256 hex digest, taken
            after the pipeline ran.

    Returns:
        A check result.
    """
    before = dict(manifest_before or {})
    after = dict(manifest_after or {})
    changed = sorted(
        k for k in set(before) | set(after) if before.get(k) != after.get(k)
    )
    passed = bool(before) and not changed
    detail = (
        f"{len(before)} original files unchanged"
        if passed
        else f"changed or missing: {changed or 'empty manifest'}"
    )
    return _check("sha256_originals_unchanged", passed, detail)


def _base_checks(base: pd.DataFrame) -> list[dict]:
    """Checks keys, required columns and the absence of UNKNOWN labels in base.

    Args:
        base: Shared base frame with one row per delivery.

    Returns:
        List of check results.
    """
    dup = int(base["delivery_id"].duplicated().sum())
    modal = base["driver_modal"].astype(str)
    category = base["category"].astype(str)
    bad_modal = int((~modal.isin(DRIVER_MODALS)).sum())
    unknown = int(category.str.contains("UNKNOWN", case=False).sum())
    return [
        _check("pk_unique_base_delivery_id", dup == 0, f"{dup} duplicate delivery_id"),
        _missing_check("required_no_missing_base", base, BASE_REQUIRED),
        _check(
            "no_unknown_driver_modal_or_category",
            bad_modal == 0 and unknown == 0,
            f"driver_modal outside {sorted(DRIVER_MODALS)}: {bad_modal}; "
            f"category containing UNKNOWN: {unknown}",
        ),
    ]


def _details_checks(details: pd.DataFrame, delivery_ids: pd.Index) -> list[dict]:
    """Checks the delivery details table: keys, FK, coverage, coordinates, flag.

    Args:
        details: Delivery details table (``delivery_details.csv``).
        delivery_ids: Unique delivery ids from the raw deliveries table.

    Returns:
        List of check results.
    """
    ids = details["delivery_id"].astype(str)
    dup = int(ids.duplicated().sum())
    unknown = int((~ids.isin(delivery_ids)).sum())
    missing = int(delivery_ids.difference(pd.Index(ids.unique())).size)
    lat = pd.to_numeric(details["latitude"], errors="coerce")
    lon = pd.to_numeric(details["longitude"], errors="coerce")
    out_lat = int(((lat < LAT_RANGE[0]) | (lat > LAT_RANGE[1])).sum())
    out_lon = int(((lon < LON_RANGE[0]) | (lon > LON_RANGE[1])).sum())
    non_sim = int((~_as_bool(details["is_simulated"])).sum())
    return [
        _check(
            "pk_unique_details_delivery_id", dup == 0, f"{dup} duplicate delivery_id"
        ),
        _check(
            "fk_details_delivery_id", unknown == 0, f"{unknown} unknown delivery_id"
        ),
        _check(
            "details_cover_all_deliveries",
            missing == 0,
            f"{missing} deliveries without details",
        ),
        _missing_check("required_no_missing_details", details, DETAILS_REQUIRED),
        _check(
            "lat_lon_bounds_details",
            out_lat == 0 and out_lon == 0,
            f"lat out of {LAT_RANGE}: {out_lat}; lon out of {LON_RANGE}: {out_lon}",
        ),
        _check(
            "details_is_simulated_all_true",
            non_sim == 0,
            f"{non_sim} non-simulated rows",
        ),
    ]


def _gps_checks(
    gps_path: str | Path,
    status: pd.Series,
    delivery_ids: pd.Index,
) -> list[dict]:
    """Checks the GPS events: two rows per delivery, ordering and bounds.

    Args:
        gps_path: Path of ``gps_events.csv``.
        status: Delivery status indexed by string delivery_id (from base).
        delivery_ids: Unique delivery ids from the raw deliveries table.

    Returns:
        List of check results.
    """
    gps = pd.read_csv(
        gps_path,
        dtype={"delivery_id": str, "timestamp": str, "event_type": str},
    )
    absent = [c for c in GPS_COLUMNS if c not in gps.columns]
    if absent:
        return [_check("gps_columns_present", False, f"absent columns: {absent}")]

    results = [
        _missing_check("gps_required_no_missing", gps, GPS_COLUMNS),
        _check(
            "gps_pk_event_id_unique",
            not gps["event_id"].duplicated().any(),
            f"{int(gps['event_id'].duplicated().sum())} duplicate event_id",
        ),
    ]

    counts = gps.groupby("delivery_id").size()
    two_rows = int((counts != 2).sum())
    uncovered = int(status.index.difference(counts.index).size)
    results.append(
        _check(
            "gps_two_rows_per_delivery",
            two_rows == 0 and uncovered == 0,
            f"{two_rows} deliveries without exactly 2 rows; "
            f"{uncovered} deliveries without any GPS row",
        )
    )

    unknown = int((~gps["delivery_id"].isin(delivery_ids)).sum())
    results.append(
        _check(
            "gps_fk_delivery_id",
            unknown == 0,
            f"{unknown} rows with unknown delivery_id",
        )
    )

    types = gps["event_type"]
    start_ok = (
        gps.loc[types == GPS_START_TYPE]
        .groupby("delivery_id")
        .size()
        .reindex(counts.index, fill_value=0)
        == 1
    ).all()
    end_ok = (
        gps.loc[types.isin(GPS_END_TYPES)]
        .groupby("delivery_id")
        .size()
        .reindex(counts.index, fill_value=0)
        == 1
    ).all()
    results.append(
        _check(
            "gps_event_types_departure_then_end",
            bool(
                types.isin([GPS_START_TYPE, *GPS_END_TYPES]).all()
                and start_ok
                and end_ok
            ),
            f"event types {sorted(types.unique())}; one DEPARTURE and one ARRIVAL/STOPPED per delivery: "
            f"{bool(start_ok and end_ok)}",
        )
    )

    ts = pd.to_datetime(gps["timestamp"], format=GPS_TS_FORMAT, errors="coerce")
    unparsed = int((ts.isna() & gps["timestamp"].notna()).sum())
    frame = gps.assign(ts=ts)
    dep = frame.loc[types == GPS_START_TYPE].groupby("delivery_id")["ts"].first()
    end = frame.loc[types.isin(GPS_END_TYPES)].groupby("delivery_id")["ts"].first()
    reversed_ = int((end.reindex(dep.index) < dep).sum())
    results.append(
        _check(
            "gps_arrival_not_before_departure",
            unparsed == 0 and reversed_ == 0,
            f"{unparsed} unparseable timestamps; {reversed_} ARRIVAL/STOPPED earlier than DEPARTURE",
        )
    )

    lat = pd.to_numeric(gps["latitude"], errors="coerce")
    lon = pd.to_numeric(gps["longitude"], errors="coerce")
    out_lat = int(((lat < LAT_RANGE[0]) | (lat > LAT_RANGE[1])).sum())
    out_lon = int(((lon < LON_RANGE[0]) | (lon > LON_RANGE[1])).sum())
    results.append(
        _check(
            "gps_lat_lon_bounds",
            out_lat == 0 and out_lon == 0,
            f"lat out of {LAT_RANGE}: {out_lat}; lon out of {LON_RANGE}: {out_lon}",
        )
    )

    non_sim = int((~_as_bool(gps["is_simulated"])).sum())
    results.append(
        _check(
            "gps_is_simulated_all_true", non_sim == 0, f"{non_sim} non-simulated rows"
        )
    )
    return results


def _parse_chats(chats: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Parses the nested ``messages`` JSON into one row per message.

    Args:
        chats: Chat table with one row per delivery.

    Returns:
        Tuple of the flat message frame (delivery_id, message_id, timestamp,
        sender_role, message_text) and a dict of problem counts.
    """
    problems = {
        "unparseable": 0,
        "bad_shape": 0,
        "bad_message_ids": 0,
        "count_mismatch": 0,
    }
    rows = []
    for delivery_id, n_messages, raw in zip(
        chats["delivery_id"], chats["n_messages"], chats["messages"]
    ):
        try:
            messages = json.loads(raw)
        except (TypeError, ValueError):
            problems["unparseable"] += 1
            continue
        if not isinstance(messages, list) or not all(
            isinstance(m, dict) and CHAT_MESSAGE_KEYS <= m.keys() for m in messages
        ):
            problems["bad_shape"] += 1
            continue
        ids = sorted(m["message_id"] for m in messages)
        if ids != list(range(1, len(messages) + 1)):
            problems["bad_message_ids"] += 1
        if int(n_messages) != len(messages):
            problems["count_mismatch"] += 1
        rows.extend({"delivery_id": str(delivery_id), **m} for m in messages)
    frame = pd.DataFrame(
        rows,
        columns=[
            "delivery_id",
            "message_id",
            "timestamp",
            "sender_role",
            "message_text",
        ],
    )
    return frame, problems


def _chat_checks(
    chats: pd.DataFrame, status: pd.Series, delivery_ids: pd.Index
) -> list[dict]:
    """Checks the chat table: one row per delivery, JSON shape and claims.

    Args:
        chats: Chat table with one row per delivery.
        status: Delivery status indexed by string delivery_id (from base).
        delivery_ids: Unique delivery ids from the raw deliveries table.

    Returns:
        List of check results.
    """
    ids = chats["delivery_id"].astype(str)
    dup = int(ids.duplicated().sum())
    unknown = int((~ids.isin(delivery_ids)).sum())
    non_sim = int((~_as_bool(chats["is_simulated"])).sum())
    messages, problems = _parse_chats(chats)
    json_bad = problems["unparseable"] + problems["bad_shape"]
    id_bad = problems["bad_message_ids"] + problems["count_mismatch"]

    msg_status = messages["delivery_id"].map(status)
    texts = messages.loc[
        msg_status.notna() & (msg_status != "DELIVERED"), "message_text"
    ]
    texts = texts.fillna("")
    claims = int(
        (
            texts.str.contains(CLAIM_PATTERN, case=False, regex=True)
            & ~texts.str.contains(NEGATION_PATTERN, case=False, regex=True)
        ).sum()
    )
    return [
        _check("chats_one_row_per_delivery", dup == 0, f"{dup} duplicate delivery_id"),
        _check("fk_chats_delivery_id", unknown == 0, f"{unknown} unknown delivery_id"),
        _missing_check("required_no_missing_chats", chats, CHATS_REQUIRED),
        _check(
            "chats_messages_json_valid",
            json_bad == 0,
            f"{problems['unparseable']} unparseable; {problems['bad_shape']} with missing keys or wrong shape",
        ),
        _check(
            "chats_message_ids_and_counts",
            id_bad == 0,
            f"{problems['bad_message_ids']} conversations with message_id not 1..n; "
            f"{problems['count_mismatch']} n_messages mismatches",
        ),
        _check(
            "chats_is_simulated_all_true",
            non_sim == 0,
            f"{non_sim} non-simulated rows",
        ),
        _check(
            "chat_no_delivery_claim_for_non_delivered",
            claims == 0,
            f"{len(texts)} messages on non-delivered orders, {claims} claim delivery",
        ),
    ]


def _processed_checks(processed_dir: str | Path) -> list[dict]:
    """Checks the processed copies: no hubs table, channels all IFOOD APP.

    Args:
        processed_dir: Directory holding the processed tables.

    Returns:
        List of check results.
    """
    root = Path(processed_dir)
    no_hubs = not (root / "hubs.csv").exists()
    results = [
        _check(
            "processed_no_hubs_table",
            no_hubs,
            "hubs.csv absent" if no_hubs else "hubs.csv present in processed dir",
        )
    ]
    channels_path = root / "channels.csv"
    if not channels_path.exists():
        results.append(
            _check("processed_channels_ifood_app", False, "channels.csv missing")
        )
        return results
    names = _read_column(channels_path, "channel_name")
    other = int((names != PROCESSED_CHANNEL_NAME).sum())
    results.append(
        _check(
            "processed_channels_ifood_app",
            other == 0 and len(names) > 0,
            f"{other} of {len(names)} channels not named '{PROCESSED_CHANNEL_NAME}'",
        )
    )
    return results


def run_checks(
    manifest_before: dict,
    manifest_after: dict,
    deliveries: pd.DataFrame | str | Path,
    base: pd.DataFrame,
    details: pd.DataFrame,
    chats: pd.DataFrame,
    gps_path: str | Path,
    processed_dir: str | Path,
) -> list[dict]:
    """Runs the integrity checks on the generated and processed dataset.

    Args:
        manifest_before: SHA-256 manifest of the originals before the run,
            mapping file name to hex digest.
        manifest_after: SHA-256 manifest of the originals after the run.
        deliveries: Raw deliveries table (DataFrame) or the path of
            ``deliveries.csv``. Used for foreign-key and coverage checks.
        base: Shared base frame with one row per delivery.
        details: Delivery details table (``delivery_details.csv``).
        chats: Chat table (``chat_messages.csv``), one row per delivery.
        gps_path: Path of ``gps_events.csv``.
        processed_dir: Directory of the processed copies (``data/processed``).

    Returns:
        List of dicts, each with ``name`` (str), ``passed`` (bool) and
        ``detail`` (str).
    """
    raw_ids = _delivery_ids(deliveries)
    # The synthetic tables cover the generated scope (base), which equals the
    # full raw table unless run with --limit.
    delivery_ids = _delivery_ids(base)
    scope_in_raw = int((~delivery_ids.isin(raw_ids)).sum())
    status = (
        base.assign(delivery_id=base["delivery_id"].astype(str))
        .drop_duplicates("delivery_id")
        .set_index("delivery_id")["delivery_status"]
    )
    results = [_manifest_check(manifest_before, manifest_after)]
    results.append(
        _check(
            "fk_base_delivery_id_in_raw_deliveries",
            scope_in_raw == 0,
            f"{scope_in_raw} generated delivery_id not in deliveries.csv",
        )
    )
    results += _base_checks(base)
    results += _details_checks(details, delivery_ids)
    results += _chat_checks(chats, status, delivery_ids)
    results += _gps_checks(gps_path, status, delivery_ids)
    results += _processed_checks(processed_dir)
    return results
