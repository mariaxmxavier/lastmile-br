"""ReActV-style verification tools for synthetic delivery records.

Each tool grounds a single delivery row (a dict or pandas Series holding the
feature and detail columns) against the category profiles computed by
``features.compute_profiles``. Profile lookups are defensive: a missing key
yields ``None`` and the tool reports ``UNKNOWN`` instead of raising.

Expected row keys (all optional, read with ``.get``): ``category``,
``delivery_hour``, ``duration_min``, ``gps_offset_m``, ``access_type``,
``delivery_instructions``, ``complement``, ``reference``,
``historical_issues``, ``delivery_status``, ``order_status``,
``failure_reason``, ``driver_hist_deliveries``, ``driver_hist_cancel_rate``.

Expected profile keys (as produced by ``features.compute_profiles`` and
``geo.make_destinations``): ``duration_min_percentiles[category][P95]``,
``gps_offset_m[category][P75]``, ``peak_hours[category]`` (list of hours),
``volume_by_category[category]`` (int). ``OVERALL`` is the fallback category
for duration statistics.
"""

import math
import re
from typing import Any, Mapping

FALLBACK_CATEGORY = "OVERALL"
CODE_PATTERN = re.compile(r"(?:c[oó]digo|senha|code)\D{0,12}(\d{3,8})", re.IGNORECASE)


def _value(row: Mapping[str, Any], key: str) -> Any:
    """Return a row value, mapping missing and NaN values to None.

    Args:
        row: Delivery row as a dict or pandas Series.
        key: Column name.

    Returns:
        The value, or None when absent or NaN.
    """
    value = row.get(key)
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return value


def _lookup(profiles: Mapping[str, Any], *keys: str) -> Any:
    """Walk nested profile dicts, returning None when any level is missing.

    Args:
        profiles: Profiles dictionary.
        *keys: Successive keys to follow.

    Returns:
        The nested value, or None.
    """
    node: Any = profiles
    for key in keys:
        if not isinstance(node, Mapping):
            return None
        node = node.get(key)
    return node


def _stat(
    profiles: Mapping[str, Any], metric: str, category: str | None, pct: str
) -> float | None:
    """Return a percentile from a category profile, falling back to overall.

    Args:
        profiles: Profiles dictionary.
        metric: Profile section, for example ``duration`` or ``gps_offset_m``.
        category: Category alias such as ``A``.
        pct: Percentile key such as ``P95``.

    Returns:
        The percentile value, or None when unavailable.
    """
    value = _lookup(profiles, metric, category, pct) if category else None
    if value is None:
        value = _lookup(profiles, metric, FALLBACK_CATEGORY, pct)
    return float(value) if value is not None else None


def _peak_hours(profiles: Mapping[str, Any], category: str | None) -> set[int]:
    """Return the peak hours recorded for a category.

    Args:
        profiles: Profiles dictionary.
        category: Category alias.

    Returns:
        Set of hours in 0-23; empty when unavailable.
    """
    hours = _lookup(profiles, "peak_hours", category) if category else None
    if not isinstance(hours, (list, tuple, set)):
        return set()
    result: set[int] = set()
    for hour in hours:
        try:
            result.add(int(hour))
        except (TypeError, ValueError):
            continue
    return result


def identify_entrance(
    row: Mapping[str, Any], profiles: Mapping[str, Any]
) -> dict[str, Any]:
    """Decide whether the GPS arrival point suggests an alternative entrance.

    Compares the courier's GPS offset from the destination with the category
    P75 offset. Offsets above P75 mean the courier likely stopped elsewhere.

    Args:
        row: Delivery row with ``category`` and ``gps_offset_m``.
        profiles: Profiles with ``gps_offset_m`` percentiles.

    Returns:
        Dict with ``tool``, ``status`` (ALTERNATIVE_ENTRANCE, STANDARD_PATH or
        UNKNOWN), ``gps_offset_m``, ``threshold_p75_m`` and ``recommendation``.
    """
    category = _value(row, "category")
    offset = _value(row, "gps_offset_m")
    p75 = _stat(profiles, "gps_offset_m", category, "P75")
    if offset is None or p75 is None:
        return {
            "tool": "identify_entrance",
            "status": "UNKNOWN",
            "gps_offset_m": offset,
            "threshold_p75_m": p75,
            "recommendation": "Sem dados de GPS suficientes.",
        }
    if float(offset) > p75:
        status = "ALTERNATIVE_ENTRANCE"
        recommendation = "Usar entrada alternativa conforme instruções."
    else:
        status = "STANDARD_PATH"
        recommendation = "Usar o caminho padrão até o endereço."
    return {
        "tool": "identify_entrance",
        "status": status,
        "gps_offset_m": float(offset),
        "threshold_p75_m": p75,
        "recommendation": recommendation,
    }


def get_access_code(row: Mapping[str, Any]) -> dict[str, Any]:
    """Extract the access type and any access code from the customer notes.

    Args:
        row: Delivery row with ``access_type``, ``delivery_instructions`` and
            ``complement``.

    Returns:
        Dict with ``tool``, ``access_type``, ``access_code`` (str or None),
        ``low_confidence`` (True when no code was found) and ``instructions``.
    """
    notes = " ".join(
        str(text)
        for text in (_value(row, "delivery_instructions"), _value(row, "complement"))
        if text
    )
    match = CODE_PATTERN.search(notes)
    code = match.group(1) if match else None
    return {
        "tool": "get_access_code",
        "access_type": _value(row, "access_type"),
        "access_code": code,
        "low_confidence": code is None,
        "instructions": _value(row, "delivery_instructions"),
    }


def check_restrictions(
    row: Mapping[str, Any], profiles: Mapping[str, Any]
) -> dict[str, Any]:
    """Flag duration and time-of-day restrictions for the delivery.

    Args:
        row: Delivery row with ``category``, ``duration_min`` and
            ``delivery_hour``.
        profiles: Profiles with ``duration_min_percentiles`` P95 and ``peak_hours``.

    Returns:
        Dict with ``tool``, ``status`` (RESTRICTED, CLEAR or UNKNOWN),
        ``restrictions`` (list of flag names), ``duration_min``,
        ``duration_p95_min`` and ``delivery_hour``.
    """
    category = _value(row, "category")
    duration = _value(row, "duration_min")
    hour = _value(row, "delivery_hour")
    p95 = _stat(profiles, "duration_min_percentiles", category, "P95")
    restrictions: list[str] = []
    if duration is not None and p95 is not None and float(duration) > p95:
        restrictions.append("LONG_DURATION")
    if hour is not None and int(hour) in _peak_hours(profiles, category):
        restrictions.append("PEAK_HOUR")
    if duration is None and hour is None:
        status = "UNKNOWN"
    else:
        status = "RESTRICTED" if restrictions else "CLEAR"
    return {
        "tool": "check_restrictions",
        "status": status,
        "restrictions": restrictions,
        "duration_min": duration,
        "duration_p95_min": p95,
        "delivery_hour": hour,
    }


def get_delivery_history(
    row: Mapping[str, Any], profiles: Mapping[str, Any]
) -> dict[str, Any]:
    """Summarise category statistics and the driver's historical pattern.

    Args:
        row: Delivery row with ``category``, ``driver_hist_deliveries``,
            ``driver_hist_cancel_rate`` and ``historical_issues``.
        profiles: Profiles with ``volume_by_category`` and
            ``duration_min_percentiles``.

    Returns:
        Dict with ``tool``, ``category``, ``category_volume``,
        ``duration_percentiles`` (P25, P50, P75, P95), ``driver_deliveries``,
        ``driver_cancel_rate`` and ``historical_issues``.
    """
    category = _value(row, "category")
    volume = _lookup(profiles, "volume_by_category", category) if category else None
    percentiles = {
        pct: _stat(profiles, "duration_min_percentiles", category, pct)
        for pct in ("P25", "P50", "P75", "P95")
    }
    return {
        "tool": "get_delivery_history",
        "category": category,
        "category_volume": volume,
        "duration_percentiles": percentiles,
        "driver_deliveries": _value(row, "driver_hist_deliveries"),
        "driver_cancel_rate": _value(row, "driver_hist_cancel_rate"),
        "historical_issues": _value(row, "historical_issues"),
    }


def verify_location(
    row: Mapping[str, Any], profiles: Mapping[str, Any]
) -> dict[str, Any]:
    """Check the GPS offset against the category offset distribution.

    Args:
        row: Delivery row with ``category`` and ``gps_offset_m``.
        profiles: Profiles with ``gps_offset_m`` percentiles.

    Returns:
        Dict with ``tool``, ``status`` (PASS, WARN or UNKNOWN), ``gps_offset_m``
        and ``threshold_p75_m``.
    """
    category = _value(row, "category")
    offset = _value(row, "gps_offset_m")
    p75 = _stat(profiles, "gps_offset_m", category, "P75")
    if offset is None or p75 is None:
        status = "UNKNOWN"
    else:
        status = "PASS" if float(offset) <= p75 else "WARN"
    return {
        "tool": "verify_location",
        "status": status,
        "gps_offset_m": offset,
        "threshold_p75_m": p75,
    }


def verify_timing(
    row: Mapping[str, Any], profiles: Mapping[str, Any]
) -> dict[str, Any]:
    """Check whether the delivery timing is typical for its category.

    Passes when the delivery hour is a peak hour for the category or the
    duration is at most the category P95.

    Args:
        row: Delivery row with ``category``, ``delivery_hour`` and
            ``duration_min``.
        profiles: Profiles with ``peak_hours`` and ``duration_min_percentiles`` P95.

    Returns:
        Dict with ``tool``, ``status`` (PASS, WARN or UNKNOWN), ``delivery_hour``,
        ``duration_min`` and ``duration_p95_min``.
    """
    category = _value(row, "category")
    hour = _value(row, "delivery_hour")
    duration = _value(row, "duration_min")
    p95 = _stat(profiles, "duration_min_percentiles", category, "P95")
    if hour is None and duration is None:
        status = "UNKNOWN"
    else:
        in_peak = hour is not None and int(hour) in _peak_hours(profiles, category)
        within_p95 = duration is not None and p95 is not None and float(duration) <= p95
        status = "PASS" if (in_peak or within_p95) else "WARN"
    return {
        "tool": "verify_timing",
        "status": status,
        "delivery_hour": hour,
        "duration_min": duration,
        "duration_p95_min": p95,
    }


def confirm_delivery(row: Mapping[str, Any]) -> dict[str, Any]:
    """Confirm the delivery outcome against the recorded status.

    A delivery is CONFIRMED only when ``delivery_status`` is DELIVERED and the
    order was not cancelled. Otherwise it is NOT_DELIVERED, with the recorded
    failure reason when present.

    Args:
        row: Delivery row with ``delivery_status``, ``order_status`` and
            ``failure_reason``.

    Returns:
        Dict with ``tool``, ``status`` (CONFIRMED or NOT_DELIVERED), ``delivery_status``,
        ``order_status`` and ``reason`` (None when confirmed).
    """
    delivery_status = _value(row, "delivery_status")
    order_status = _value(row, "order_status")
    if delivery_status == "DELIVERED" and order_status != "CANCELED":
        status = "CONFIRMED"
        reason = None
    else:
        status = "NOT_DELIVERED"
        reason = _value(row, "failure_reason") or order_status or delivery_status
    return {
        "tool": "confirm_delivery",
        "status": status,
        "delivery_status": delivery_status,
        "order_status": order_status,
        "reason": reason,
    }


def run_tools(
    row: Mapping[str, Any], profiles: Mapping[str, Any]
) -> dict[str, dict[str, Any]]:
    """Run all seven verification tools on one delivery row.

    Args:
        row: Delivery row as a dict or pandas Series.
        profiles: Profiles dictionary from ``features.compute_profiles``.

    Returns:
        Dict mapping each tool name to its result dict.
    """
    return {
        "identify_entrance": identify_entrance(row, profiles),
        "get_access_code": get_access_code(row),
        "check_restrictions": check_restrictions(row, profiles),
        "get_delivery_history": get_delivery_history(row, profiles),
        "verify_location": verify_location(row, profiles),
        "verify_timing": verify_timing(row, profiles),
        "confirm_delivery": confirm_delivery(row),
    }
