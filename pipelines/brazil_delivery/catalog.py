"""Data catalog for the published Brazil delivery tables.

Writes one JSON and one Markdown file per published table, plus an index, to
``docs/dataset/tables/``. Column statistics are computed from the CSV files,
so they match what is on disk. Descriptions, grains, keys and provenance
labels are maintained in ``TABLES`` below.

Run from the repository root::

    python -m pipelines.brazil_delivery.catalog
"""

from __future__ import annotations

import argparse
import json
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from .io_data import TIMESTAMP_FORMAT, read_csv

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROCESSED = REPO_ROOT / "data" / "processed"
DEFAULT_SYNTHETIC = REPO_ROOT / "data" / "synthetic"
DEFAULT_OUT = REPO_ROOT / "docs" / "dataset" / "tables"
LOW_CARDINALITY = 20
TOP_N = 5
N_EXAMPLES = 3
DATETIME_SAMPLE = 1000
DATETIME_FORMATS = (TIMESTAMP_FORMAT, "ISO8601")

PROVENANCE_LABELS = {
    "ORIGINAL": "Copied from an original CSV with no change to the value.",
    "DERIVED": "Computed deterministically from original values (mapping, join, sum, quantile, flag).",
    "IMPUTED": "An original value was missing or invalid and was replaced by a sample from an empirical distribution (seed 42).",
    "SYNTHETIC": "Produced with randomness or templates. Not an observation.",
}
MIXED_NOTE = (
    "A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level "
    "source column named in the description says which one applies."
)

# Column spec: (provenance, unit or "", description).
TABLES = {
    "channels": {
        "layer": "processed",
        "description": "Sales channels of the marketplace. The source channel name is kept in original_channel_name; channel_name and channel_type are constants in this published copy.",
        "grain": "One row per channel.",
        "primary_key": ["channel_id"],
        "foreign_keys": {},
        "notes": [
            "channel_name is the constant IFOOD APP for every row. The source name is only in original_channel_name."
        ],
        "columns": {
            "channel_id": (
                "ORIGINAL",
                "",
                "Channel identifier from the source channels table. Referenced by orders.channel_id.",
            ),
            "channel_name": ("DERIVED", "", "Constant IFOOD APP for every row."),
            "channel_type": ("DERIVED", "", "Constant MARKETPLACE for every row."),
            "original_channel_name": (
                "ORIGINAL",
                "",
                "Channel name as in the source channels.csv (for example OTHER PLACE, PHONE PLACE).",
            ),
        },
    },
    "deliveries": {
        "layer": "processed",
        "description": "Deliveries as recorded by the source system. This is an unchanged copy of the original file and the base of every synthetic table.",
        "grain": "One row per delivery.",
        "primary_key": ["delivery_id"],
        "foreign_keys": {
            "delivery_order_id": "orders.delivery_order_id",
            "driver_id": "drivers.driver_id",
        },
        "notes": [
            "delivery_order_id repeats in this table; it is unique in orders. Each order can have several delivery rows.",
            "driver_id is empty when no courier is assigned. In delivery_features, driver_modal is then a sampled value.",
        ],
        "columns": {
            "delivery_id": (
                "ORIGINAL",
                "",
                "Delivery identifier. Unique. Keys delivery_details, gps_events, chat_messages and delivery_features.",
            ),
            "delivery_order_id": (
                "ORIGINAL",
                "",
                "Order identifier. Joins to orders.delivery_order_id.",
            ),
            "driver_id": (
                "ORIGINAL",
                "",
                "Courier identifier. Empty when no courier was assigned. Joins to drivers.driver_id.",
            ),
            "delivery_distance_meters": (
                "ORIGINAL",
                "meters",
                "Distance from the source system, unchanged. Invalid values are imputed only in delivery_features (see distance_source there).",
            ),
            "delivery_status": (
                "ORIGINAL",
                "",
                "Delivery outcome from the source: DELIVERED, CANCELLED or DELIVERING.",
            ),
        },
    },
    "drivers": {
        "layer": "processed",
        "description": "Couriers with the lowercase vehicle category used by the pipeline. The category is an empirical rule, not a measured vehicle type.",
        "grain": "One row per courier.",
        "primary_key": ["driver_id"],
        "foreign_keys": {},
        "notes": [
            "driver_modal electric_bike is set by a speed rule: a BIKER whose median delivery speed is above the 75th percentile of BIKER medians.",
            "Couriers with no observed delivery keep the direct mapping and are labelled ORIGINAL.",
        ],
        "columns": {
            "driver_id": (
                "ORIGINAL",
                "",
                "Courier identifier. Unique. Referenced by deliveries.driver_id.",
            ),
            "driver_modal": (
                "DERIVED",
                "",
                "Lowercase category: motoboy (from MOTOBOY), bike (from BIKER), or electric_bike (BIKER with the speed rule).",
            ),
            "driver_type": (
                "ORIGINAL",
                "",
                "Driver type from the source, for example LOGISTIC OPERATOR or FREELANCE.",
            ),
            "modal_source": (
                "DERIVED",
                "",
                "Rule that produced driver_modal: ORIGINAL (direct mapping) or DERIVED_SPEED (electric_bike speed rule).",
            ),
        },
    },
    "orders": {
        "layer": "processed",
        "description": "Marketplace orders with amounts, creation time, stage timestamps and stage metrics. This is an unchanged copy of the original file.",
        "grain": "One row per order.",
        "primary_key": ["order_id"],
        "foreign_keys": {
            "store_id": "stores.store_id",
            "channel_id": "channels.channel_id",
        },
        "notes": [
            "The order_metric_* columns are in minutes. This was verified against the order_moment_* timestamps: each metric equals the difference of one timestamp pair, with a median absolute difference of 0.0033 min (about 0.2 s). The matching pair is given in each column description. The pipeline uses order_metric_transit_time as duration_min.",
            "Timestamp columns are text in M/D/YYYY h:mm:ss AM/PM format. The catalog parses them for min and max.",
            "Currency is not stated in the repository; amounts are assumed to be BRL.",
        ],
        "columns": {
            "order_id": ("ORIGINAL", "", "Order identifier. Unique."),
            "store_id": (
                "ORIGINAL",
                "",
                "Store that received the order. Joins to stores.store_id.",
            ),
            "channel_id": (
                "ORIGINAL",
                "",
                "Channel of the order. Joins to channels.channel_id.",
            ),
            "payment_order_id": (
                "ORIGINAL",
                "",
                "Payment order identifier. Unique in this table. Referenced by payments.payment_order_id.",
            ),
            "delivery_order_id": (
                "ORIGINAL",
                "",
                "Delivery order identifier. Unique in this table. Referenced by deliveries.delivery_order_id, which can repeat.",
            ),
            "order_status": (
                "ORIGINAL",
                "",
                "Order status from the source: FINISHED or CANCELED.",
            ),
            "order_amount": (
                "ORIGINAL",
                "BRL (assumed)",
                "Order amount from the source.",
            ),
            "order_delivery_fee": (
                "ORIGINAL",
                "BRL (assumed)",
                "Delivery fee charged to the customer.",
            ),
            "order_delivery_cost": (
                "ORIGINAL",
                "BRL (assumed)",
                "Delivery cost for the marketplace. Empty in some rows.",
            ),
            "order_created_hour": (
                "ORIGINAL",
                "hour",
                "Hour of creation (0-23), as in the source.",
            ),
            "order_created_minute": (
                "ORIGINAL",
                "minute",
                "Minute of creation, as in the source.",
            ),
            "order_created_day": (
                "ORIGINAL",
                "day of month",
                "Day of creation, as in the source.",
            ),
            "order_created_month": (
                "ORIGINAL",
                "month",
                "Month of creation, as in the source.",
            ),
            "order_created_year": (
                "ORIGINAL",
                "year",
                "Year of creation, as in the source.",
            ),
            "order_moment_created": (
                "ORIGINAL",
                "datetime",
                "Time the order was created. Base for the start_ts imputation in delivery_features.",
            ),
            "order_moment_accepted": (
                "ORIGINAL",
                "datetime",
                "Time the store accepted the order.",
            ),
            "order_moment_ready": ("ORIGINAL", "datetime", "Time the order was ready."),
            "order_moment_collected": (
                "ORIGINAL",
                "datetime",
                "Time the order was collected from the store.",
            ),
            "order_moment_in_expedition": (
                "ORIGINAL",
                "datetime",
                "Time the order entered expedition (dispatch).",
            ),
            "order_moment_delivering": (
                "ORIGINAL",
                "datetime",
                "Time the delivery started. Used as start_ts in delivery_features when present.",
            ),
            "order_moment_delivered": (
                "ORIGINAL",
                "datetime",
                "Time the order was delivered.",
            ),
            "order_moment_finished": (
                "ORIGINAL",
                "datetime",
                "Time the order was finished in the system.",
            ),
            "order_metric_collected_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_collected minus order_moment_ready (median abs diff 0.0033 min; 100% of 317,507 rows within 0.5 min).",
            ),
            "order_metric_paused_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_delivering minus order_moment_in_expedition (median abs diff 0.0033 min; 100% of 297,594 rows within 0.5 min).",
            ),
            "order_metric_production_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_ready minus order_moment_created (median abs diff 0.0033 min; 100% of 343,892 rows within 0.5 min).",
            ),
            "order_metric_walking_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_in_expedition minus order_moment_ready (median abs diff 0.0033 min; 100% of 294,943 rows within 0.5 min).",
            ),
            "order_metric_expediton_speed_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_delivering minus order_moment_ready (median abs diff 0.0033 min; 100% of 334,417 rows within 0.5 min). Column name spelled as in the source.",
            ),
            "order_metric_transit_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_delivered minus order_moment_delivering when delivered is present (100% of 18,684 rows); otherwise order_moment_finished minus order_moment_delivering (100% of 324,458 rows). The pipeline uses it as duration_min.",
            ),
            "order_metric_cycle_time": (
                "ORIGINAL",
                "minutes",
                "Verified: order_moment_delivered minus order_moment_created when delivered is present (100% of 19,601 rows); otherwise order_moment_finished minus order_moment_created (100% of 333,779 rows).",
            ),
        },
    },
    "payments": {
        "layer": "processed",
        "description": "Payments made for orders. This is an unchanged copy of the original file.",
        "grain": "One row per payment. An order can have several payments.",
        "primary_key": ["payment_id"],
        "foreign_keys": {"payment_order_id": "orders.payment_order_id"},
        "notes": ["payment_order_id repeats: one order can have several payment rows."],
        "columns": {
            "payment_id": ("ORIGINAL", "", "Payment identifier. Unique."),
            "payment_order_id": (
                "ORIGINAL",
                "",
                "Order the payment belongs to. Joins to orders.payment_order_id.",
            ),
            "payment_amount": ("ORIGINAL", "BRL (assumed)", "Payment amount."),
            "payment_fee": ("ORIGINAL", "BRL (assumed)", "Fee on the payment."),
            "payment_method": (
                "ORIGINAL",
                "",
                "Payment method from the source, for example ONLINE, VOUCHER or DEBIT.",
            ),
            "payment_status": (
                "ORIGINAL",
                "",
                "Payment status from the source: PAID, CHARGEBACK or AWAITING.",
            ),
        },
    },
    "stores": {
        "layer": "processed",
        "description": "Stores with segment, coordinates and the city and state of their hub. Coordinates come from the store, or from its hub when the store has none.",
        "grain": "One row per store.",
        "primary_key": ["store_id"],
        "foreign_keys": {},
        "notes": [
            "hubs.csv is not published. store_city and store_state come from each store's hub.",
            "coord_source HUB_FILL marks rows whose coordinates were copied from the hub.",
        ],
        "columns": {
            "store_id": (
                "ORIGINAL",
                "",
                "Store identifier. Unique. Referenced by orders.store_id.",
            ),
            "store_name": (
                "ORIGINAL",
                "",
                "Store name from the source. Some names have trailing spaces.",
            ),
            "store_segment": (
                "ORIGINAL",
                "",
                "Store segment from the source, for example FOOD or GOOD.",
            ),
            "store_plan_price": (
                "ORIGINAL",
                "BRL (assumed)",
                "Plan price of the store from the source.",
            ),
            "store_latitude": (
                "ORIGINAL|DERIVED",
                "degrees (WGS84)",
                "Store latitude. For coord_source HUB_FILL rows it is the hub latitude (DERIVED).",
            ),
            "store_longitude": (
                "ORIGINAL|DERIVED",
                "degrees (WGS84)",
                "Store longitude. For coord_source HUB_FILL rows it is the hub longitude (DERIVED).",
            ),
            "store_city": ("ORIGINAL", "", "City of the store's hub (from hubs.csv)."),
            "store_state": (
                "ORIGINAL",
                "",
                "State of the store's hub (from hubs.csv).",
            ),
            "coord_source": (
                "DERIVED",
                "",
                "ORIGINAL when the store had coordinates; HUB_FILL when they were taken from its hub.",
            ),
        },
    },
    "delivery_details": {
        "layer": "synthetic",
        "description": "Simulated delivery details: destination coordinates, address, access type and courier instructions. These are simulated, not observations of real customers.",
        "grain": "One row per delivery (1:1 with deliveries).",
        "primary_key": ["delivery_id"],
        "foreign_keys": {"delivery_id": "deliveries.delivery_id"},
        "notes": [
            "All text and destination coordinates are simulated (Faker pt_BR and templates)."
        ],
        "columns": {
            "delivery_id": (
                "DERIVED",
                "",
                "Delivery identifier from deliveries. Unique in this table.",
            ),
            "address": (
                "SYNTHETIC",
                "",
                "Simulated street, number, neighbourhood, city and state (Faker pt_BR). Not a real address.",
            ),
            "complement": ("SYNTHETIC", "", "Template text for the unit or block."),
            "reference": ("SYNTHETIC", "", "Template text for a landmark reference."),
            "latitude": (
                "SYNTHETIC",
                "degrees (WGS84)",
                "Simulated destination latitude: the point at the ORIGINAL distance from the store, on a random bearing.",
            ),
            "longitude": (
                "SYNTHETIC",
                "degrees (WGS84)",
                "Simulated destination longitude, same method as latitude.",
            ),
            "delivery_instructions": (
                "SYNTHETIC",
                "",
                "Template instruction for the courier.",
            ),
            "historical_issues": (
                "SYNTHETIC",
                "",
                "Template history text, chosen with the scenario (for example Sem ocorrencias. when there was no issue).",
            ),
            "failure_reason": (
                "DERIVED",
                "",
                "Template reason chosen from the original delivery_status and order_status. Empty unless the delivery failed.",
            ),
            "access_type": (
                "SYNTHETIC",
                "",
                "Random access type: GATE, NO_BELL, DOORMAN, RECEPTION, BACK_HOUSE or SIDE_ENTRANCE.",
            ),
            "is_simulated": (
                "SYNTHETIC",
                "",
                "Always True. Marks the row as simulated.",
            ),
        },
    },
    "gps_events": {
        "layer": "synthetic",
        "description": "Two simulated GPS-like points per delivery: a departure at the store and a closing point. There is no route between them. These are simulated, not real GPS traces.",
        "grain": "Two rows per delivery: DEPARTURE, then ARRIVAL or STOPPED.",
        "primary_key": ["event_id"],
        "foreign_keys": {"delivery_id": "deliveries.delivery_id"},
        "notes": [
            "DEPARTURE is at the store position; the closing point is at the simulated arrival. STOPPED is the closing event of FAILED deliveries.",
            "expected_duration_min assumes travel time scales with distance. It is an assumption, not a measurement.",
        ],
        "columns": {
            "event_id": ("DERIVED", "", "Sequence number from 1. Unique."),
            "delivery_id": (
                "DERIVED",
                "",
                "Delivery the event belongs to. Joins to deliveries.delivery_id. Two rows per delivery.",
            ),
            "timestamp": (
                "DERIVED",
                "datetime (local, ISO 8601)",
                "DEPARTURE is at start_ts; the closing event is at start_ts plus duration_min. Inherits IMPUTED values (see delivery_features).",
            ),
            "latitude": (
                "DERIVED|SYNTHETIC",
                "degrees (WGS84)",
                "DEPARTURE uses the ORIGINAL store position (DERIVED). The closing point is simulated (SYNTHETIC).",
            ),
            "longitude": ("DERIVED|SYNTHETIC", "degrees (WGS84)", "Same as latitude."),
            "event_type": (
                "DERIVED",
                "",
                "DEPARTURE, ARRIVAL, or STOPPED (closing event of FAILED deliveries).",
            ),
            "distance_km": (
                "DERIVED",
                "km",
                "Great-circle distance from the store to this point, 3 decimals. 0 for DEPARTURE.",
            ),
            "expected_duration_min": (
                "DERIVED",
                "minutes",
                "Category P50 duration scaled by delivery distance over category P50 distance. Assumption.",
            ),
            "actual_duration_min": (
                "DERIVED",
                "minutes",
                "0 for DEPARTURE; duration_min of the delivery for the closing event (ORIGINAL or IMPUTED, see delivery_features).",
            ),
            "is_simulated": ("SYNTHETIC", "", "Always True."),
        },
    },
    "chat_messages": {
        "layer": "synthetic",
        "description": "Simulated courier and customer chat for each delivery, in pt_BR from templates. No language model was used. The messages column is a nested JSON list.",
        "grain": "One row per conversation. Each delivery has one conversation (1:1 with deliveries).",
        "primary_key": ["conversation_id"],
        "foreign_keys": {"delivery_id": "deliveries.delivery_id"},
        "notes": [
            "The chat outcome matches the original delivery_status. No chat claims a delivery for a delivery that was not DELIVERED.",
            "Each conversation has 2 to 4 messages (n_messages), set by the dialogue templates in text_gen.py.",
        ],
        "nested_json": {
            "column": "messages",
            "description": "JSON list of message objects, UTF-8, written with ensure_ascii=False.",
            "fields": {
                "message_id": "Position of the message in the conversation, from 1 to n.",
                "timestamp": "Local time of the message, ISO 8601 without time zone.",
                "sender_role": "Who sent the message.",
                "message_text": "Message text in Brazilian Portuguese, from templates.",
            },
        },
        "columns": {
            "conversation_id": ("DERIVED", "", "Sequence number from 1. Unique."),
            "delivery_id": (
                "DERIVED",
                "",
                "Delivery the conversation belongs to. Joins to deliveries.delivery_id. Unique in this table.",
            ),
            "n_messages": ("DERIVED", "count", "Number of entries in messages."),
            "messages": (
                "SYNTHETIC",
                "JSON",
                "Nested JSON list of messages. Schema in the nested_json section.",
            ),
            "is_simulated": ("SYNTHETIC", "", "Always True."),
        },
    },
    "delivery_features": {
        "layer": "synthetic",
        "description": "Per-delivery analysis features: courier category, start time, duration, distance, speed, anomaly flag, scenario and the source labels that say which values were imputed.",
        "grain": "One row per delivery (1:1 with deliveries).",
        "primary_key": ["delivery_id"],
        "foreign_keys": {"delivery_id": "deliveries.delivery_id"},
        "notes": [
            "driver_modal and category hold the same value. For deliveries with empty driver_id the value is sampled from the store's modal mix (IMPUTED). modal_source gives the rule behind driver_modal: ORIGINAL, DERIVED_SPEED or IMPUTED.",
            "anomaly_flag precedence: IMPLAUSIBLE_SPEED is checked before LONG_DURATION. A row gets IMPLAUSIBLE_SPEED when its speed is above the category P99 speed, otherwise LONG_DURATION when its duration is above the category P95 duration. Thresholds and flags use only rows with original duration and distance.",
            "scenario precedence: FAILED, then ANOMALOUS, then AMBIGUOUS, then SUCCESS. AMBIGUOUS is a SUCCESS row whose gps_offset_m is above the category P75.",
        ],
        "columns": {
            "delivery_id": (
                "DERIVED",
                "",
                "Delivery identifier from deliveries. Unique in this table.",
            ),
            "driver_modal": (
                "DERIVED|IMPUTED",
                "",
                "Courier category (motoboy, bike, electric_bike). IMPUTED when driver_id is empty.",
            ),
            "category": (
                "DERIVED",
                "",
                "Same value as driver_modal. Category key used by the profiles.",
            ),
            "duration_min": (
                "ORIGINAL|IMPUTED",
                "minutes",
                "order_metric_transit_time (ORIGINAL), or a value sampled from the category when missing or <= 0 (IMPUTED). See duration_source.",
            ),
            "duration_source": (
                "DERIVED",
                "",
                "ORIGINAL when duration_min came from the source, IMPUTED otherwise.",
            ),
            "start_ts": (
                "ORIGINAL|IMPUTED",
                "datetime (local, ISO 8601)",
                "order_moment_delivering (ORIGINAL), or order_moment_created plus the category median lag (IMPUTED). See start_ts_source.",
            ),
            "start_ts_source": (
                "DERIVED",
                "",
                "ORIGINAL when start_ts came from order_moment_delivering, IMPUTED otherwise.",
            ),
            "distance_source": (
                "DERIVED",
                "",
                "ORIGINAL when delivery_distance_meters was valid, IMPUTED when it was <= 0 or above the category P99.",
            ),
            "delivery_distance_meters": (
                "ORIGINAL|IMPUTED",
                "meters",
                "Source distance (ORIGINAL), or a value sampled from the category P5-P95 band (IMPUTED). See distance_source.",
            ),
            "delivery_hour": ("DERIVED", "hour (0-23)", "Hour of start_ts."),
            "speed_kmh": (
                "DERIVED",
                "km/h",
                "delivery_distance_meters divided by duration_min, in km/h.",
            ),
            "anomaly_flag": (
                "DERIVED",
                "",
                "NONE; LONG_DURATION (duration above the category P95); or IMPLAUSIBLE_SPEED (speed above the category P99).",
            ),
            "modal_source": (
                "DERIVED|IMPUTED",
                "",
                "Rule that produced driver_modal: ORIGINAL (direct mapping), DERIVED_SPEED (electric_bike speed rule), or IMPUTED (driver_id empty; sampled from the store's modal mix).",
            ),
            "scenario": (
                "DERIVED",
                "",
                "FAILED, ANOMALOUS, AMBIGUOUS or SUCCESS. Precedence as described in notes.",
            ),
            "duration_stratum": (
                "DERIVED",
                "",
                "Quintile of duration_min over all rows, Q1 (shortest) to Q5 (longest).",
            ),
            "gps_offset_m": (
                "SYNTHETIC",
                "meters",
                "Simulated distance between the destination and the arrival point (Gaussian, SD 15 m by default, scaled by category).",
            ),
        },
    },
}

ALL_TABLES = list(TABLES)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _rel(path: Path) -> str:
    """Returns a repository-relative POSIX path when possible.

    Args:
        path: Any file path.

    Returns:
        The path relative to the repository root, or the path as given.
    """
    try:
        return Path(path).resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _json_value(value):
    """Converts a pandas or numpy scalar into a JSON-friendly value.

    Args:
        value: Scalar value.

    Returns:
        A native Python value; missing values become None.
    """
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    return value


def _fmt(value) -> str:
    """Formats a JSON-friendly value for Markdown.

    Args:
        value: Value from a column statistic.

    Returns:
        A short text form.
    """
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:,.6f}".rstrip("0").rstrip(".")
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def _parse_datetime(series: pd.Series):
    """Parses a text column as datetimes when every sampled value parses.

    Args:
        series: Column read from the CSV.

    Returns:
        The parsed Series, or None when the column is not a datetime column.
    """
    if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return None
    sample = series.dropna().head(DATETIME_SAMPLE)
    if sample.empty:
        return None
    for fmt in DATETIME_FORMATS:
        if pd.to_datetime(sample, format=fmt, errors="coerce").notna().all():
            return pd.to_datetime(series, format=fmt, errors="coerce")
    return None


def _column_stats(series: pd.Series, spec: tuple | None) -> dict:
    """Computes the catalog entry for one column.

    Args:
        series: The column values.
        spec: (provenance, unit, description) from TABLES, or None when the
            column is not documented.

    Returns:
        A JSON-friendly dict with dtype, nulls, distinct count, range, top
        values and examples.
    """
    provenance, unit, description = spec or (
        "UNKNOWN",
        "",
        "Not documented in TABLES. Add an entry in pipelines/brazil_delivery/catalog.py.",
    )
    parsed = _parse_datetime(series)
    values = parsed if parsed is not None else series
    non_null = values.dropna()
    distinct = int(non_null.nunique())
    is_numeric = pd.api.types.is_numeric_dtype(
        values
    ) and not pd.api.types.is_bool_dtype(values)
    stats = {
        "dtype": "datetime" if parsed is not None else str(series.dtype),
        "provenance": provenance,
        "unit": unit or None,
        "description": description,
        "null_count": int(series.isna().sum()),
        "distinct_count": distinct,
        "is_unique": bool(distinct == len(non_null)),
        "min": None,
        "max": None,
        "top_values": None,
        "examples": [
            _json_value(v) for v in non_null.drop_duplicates().head(N_EXAMPLES)
        ],
    }
    if parsed is not None:
        stats["unparsed_count"] = int((parsed.isna() & series.notna()).sum())
    if (is_numeric or parsed is not None) and len(non_null):
        stats["min"] = _json_value(non_null.min())
        stats["max"] = _json_value(non_null.max())
    if 0 < distinct <= LOW_CARDINALITY:
        counts = non_null.value_counts().head(TOP_N)
        stats["top_values"] = [
            {"value": _json_value(v), "count": int(c)} for v, c in counts.items()
        ]
    return stats


def _nested_json_schema(series: pd.Series, spec: dict) -> dict:
    """Describes a column that holds a nested JSON list of objects.

    Args:
        series: The column of JSON text.
        spec: The "nested_json" entry of a table in TABLES (column, description, fields).

    Returns:
        Observed field types and value counts, the messages-per-row distribution
        and parse checks.
    """
    field_types: dict[str, set] = {}
    roles: Counter = Counter()
    texts: set = set()
    sizes: Counter = Counter()
    parse_errors = 0
    sequential = True
    for raw in series.dropna():
        try:
            items = json.loads(raw)
        except json.JSONDecodeError:
            parse_errors += 1
            continue
        sizes[len(items)] += 1
        sequential &= [m.get("message_id") for m in items] == list(
            range(1, len(items) + 1)
        )
        for item in items:
            for key, value in item.items():
                field_types.setdefault(key, set()).add(type(value).__name__)
            roles[item.get("sender_role")] += 1
            texts.add(item.get("message_text"))
    fields = []
    for name, description in spec["fields"].items():
        entry = {
            "name": name,
            "observed_types": sorted(field_types.get(name, [])),
            "description": description,
        }
        if name == "sender_role":
            entry["observed_values"] = dict(roles.most_common())
        if name == "message_text":
            entry["distinct_count"] = len(texts)
        fields.append(entry)
    return {
        "column": spec["column"],
        "format": "JSON list of objects, one per message",
        "description": spec["description"],
        "fields": fields,
        "messages_per_row": {str(k): v for k, v in sorted(sizes.items())},
        "total_messages": int(sum(k * v for k, v in sizes.items())),
        "parse_errors": parse_errors,
        "message_id_sequential": bool(sequential),
    }


def _join_code(
    child: str,
    child_col: str,
    child_file: str,
    parent: str,
    parent_col: str,
    parent_file: str,
) -> str:
    """Builds a pandas join example for one relation.

    Args:
        child: Table holding the foreign key.
        child_col: Foreign key column.
        child_file: Repository path of the child CSV.
        parent: Referenced table.
        parent_col: Referenced column.
        parent_file: Repository path of the parent CSV.

    Returns:
        A short Python snippet.
    """
    return (
        f'{child} = pd.read_csv("{child_file}")\n'
        f'{parent} = pd.read_csv("{parent_file}")\n'
        f'joined = {child}.merge({parent}, left_on="{child_col}", '
        f'right_on="{parent_col}", how="left")'
    )


def _cardinality(child_unique: bool, parent_unique: bool) -> str:
    """Names the cardinality of a relation from column uniqueness.

    Args:
        child_unique: True when the foreign key column has no repeated values.
        parent_unique: True when the referenced column has no repeated values.

    Returns:
        One of one-to-one, many-to-one, one-to-many or many-to-many, read from
        the child table towards the parent.
    """
    if child_unique and parent_unique:
        return "one-to-one"
    if parent_unique:
        return "many-to-one"
    if child_unique:
        return "one-to-many"
    return "many-to-many"


def _relations(stats: dict) -> list[dict]:
    """Lists every foreign key with its cardinality.

    Args:
        stats: Mapping of table name to its computed stats (columns and rows).

    Returns:
        One dict per relation, with from, to and cardinality.
    """
    relations = []
    for table in ALL_TABLES:
        for col, target in TABLES[table]["foreign_keys"].items():
            parent, parent_col = target.split(".")
            child_unique = stats[table]["columns"][col]["is_unique"]
            parent_unique = stats[parent]["columns"][parent_col]["is_unique"]
            relations.append(
                {
                    "from": f"{table}.{col}",
                    "to": target,
                    "cardinality": _cardinality(child_unique, parent_unique),
                }
            )
    return relations


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def _md_escape(text: str) -> str:
    """Escapes a value for a Markdown table cell.

    Args:
        text: Raw text.

    Returns:
        Text with pipes escaped and newlines removed.
    """
    return str(text).replace("|", "\\|").replace("\n", " ")


def _values_cell(col: dict) -> str:
    """Summarises the top values or examples of a column for Markdown.

    Args:
        col: Column entry from the table catalog.

    Returns:
        A short cell text.
    """
    if col["top_values"]:
        return ", ".join(
            f"`{_fmt(t['value'])}` ({t['count']:,})" for t in col["top_values"]
        )
    return ", ".join(f"`{_fmt(v)[:40]}`" for v in col["examples"])


def _render_markdown(doc: dict, relations: list[dict], files: dict[str, str]) -> str:
    """Renders one table catalog entry as Markdown.

    Args:
        doc: Table catalog entry.
        relations: All relations in the catalog, used for references and joins.

    Returns:
        The Markdown text.
    """
    name = doc["table"]
    lines = [
        f"# {name}",
        "",
        f"- Layer: {doc['layer']}",
        f"- File: `{doc['file']}`",
        f"- Row count: {doc['row_count']:,}",
        f"- JSON: [{name}.json]({name}.json)",
        "",
        doc["description"],
        "",
        "## Keys and grain",
        "",
        f"- Grain: {doc['grain']}",
        f"- Primary key: {', '.join(f'`{c}`' for c in doc['primary_key'])} "
        f"(unique: {'yes' if doc['primary_key_unique'] else 'NO'})",
    ]
    if doc["foreign_keys"]:
        lines.append("- Foreign keys:")
        lines += [f"  - `{c}` -> `{t}`" for c, t in doc["foreign_keys"].items()]
    incoming = [r for r in relations if r["to"].split(".")[0] == name]
    if incoming:
        lines.append("- Referenced by:")
        lines += [f"  - `{r['from']}` ({r['cardinality']})" for r in incoming]
    for note in doc["notes"]:
        lines.append(f"- Note: {note}")

    lines += [
        "",
        "## Columns",
        "",
        "Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). "
        + MIXED_NOTE,
        "",
        "| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |",
        "|---|---|---|---|---:|---:|---|---|---|---|",
    ]
    for col_name, col in doc["columns"].items():
        lines.append(
            f"| `{col_name}` | {col['dtype']} | {col['provenance']} | {_md_escape(col['unit'] or '')} "
            f"| {col['null_count']:,} | {col['distinct_count']:,} | {_md_escape(_fmt(col['min']))} "
            f"| {_md_escape(_fmt(col['max']))} | {_md_escape(_values_cell(col))} "
            f"| {_md_escape(col['description'])} |"
        )

    if "nested_json" in doc:
        nested = doc["nested_json"]
        lines += [
            "",
            f"## Nested JSON: `{nested['column']}`",
            "",
            nested["description"],
            "",
            f"- Total messages: {nested['total_messages']:,}",
            f"- Messages per row: "
            + ", ".join(
                f"{k} ({v:,} rows)" for k, v in nested["messages_per_row"].items()
            ),
            f"- Parse errors: {nested['parse_errors']}",
            f"- message_id runs 1..n in every row: {'yes' if nested['message_id_sequential'] else 'NO'}",
            "",
            "| Field | Observed JSON types | Description | Observed values or distinct count |",
            "|---|---|---|---|",
        ]
        for field in nested["fields"]:
            extra = ""
            if "observed_values" in field:
                extra = ", ".join(
                    f"`{k}` ({v:,})" for k, v in field["observed_values"].items()
                )
            if "distinct_count" in field:
                extra = f"{field['distinct_count']:,} distinct texts"
            lines.append(
                f"| `{field['name']}` | {', '.join(field['observed_types'])} "
                f"| {_md_escape(field['description'])} | {_md_escape(extra)} |"
            )
        lines += [
            "",
            "Example element:",
            "",
            "```json",
            json.dumps(
                [
                    {
                        "message_id": 1,
                        "timestamp": "2021-01-01T14:47:07",
                        "sender_role": "DRIVER",
                        "message_text": "(text)",
                    }
                ],
                ensure_ascii=False,
                indent=2,
            ),
            "```",
        ]

    joins = [
        r
        for r in relations
        if r["from"].split(".")[0] == name or r["to"].split(".")[0] == name
    ]
    if joins:
        lines += ["", "## Join examples", ""]
        for rel in joins:
            child, child_col = rel["from"].split(".")
            parent, parent_col = rel["to"].split(".")
            lines += [
                f"Join `{child}.{child_col}` to `{parent}.{parent_col}` "
                f"({rel['cardinality']}):",
                "",
                "```python",
                _join_code(
                    child,
                    child_col,
                    files[child],
                    parent,
                    parent_col,
                    files[parent],
                ),
                "```",
                "",
            ]
    return "\n".join(lines).rstrip() + "\n"


def _render_index_markdown(index: dict) -> str:
    """Renders the catalog index as Markdown.

    Args:
        index: The index dict written as index.json.

    Returns:
        The Markdown text.
    """
    lines = [
        "# Data catalog: published tables",
        "",
        "Generated by `pipelines/brazil_delivery/catalog.py` from the CSV files in "
        "`data/processed/` and `data/synthetic/`. Regenerate with "
        "`python -m pipelines.brazil_delivery.catalog`.",
        "",
        "Each table has a Markdown file for people and agents, and a JSON file with the "
        "same content for code. The JSON holds the exact dtype, null count, distinct count, "
        "range, top values and examples computed from the files.",
        "",
        "## Provenance labels",
        "",
    ]
    lines += [f"- `{k}`: {v}" for k, v in PROVENANCE_LABELS.items()]
    lines += [
        "",
        MIXED_NOTE,
        "",
        "## Tables",
        "",
        "| Table | Layer | Rows | Grain | Primary key | Files |",
        "|---|---|---:|---|---|---|",
    ]
    for t in index["tables"]:
        lines.append(
            f"| `{t['table']}` | {t['layer']} | {t['row_count']:,} | {_md_escape(t['grain'])} "
            f"| {', '.join(f'`{c}`' for c in t['primary_key'])} "
            f"| [md]({t['table']}.md), [json]({t['table']}.json), `{t['file']}` |"
        )
    lines += [
        "",
        "## Relations",
        "",
        "Cardinality is read from the first table towards the second. "
        "`many-to-one` means many rows in the first table share one row in the second.",
        "",
        "| From | To | Cardinality |",
        "|---|---|---|",
    ]
    for rel in index["relations"]:
        lines.append(f"| `{rel['from']}` | `{rel['to']}` | {rel['cardinality']} |")
    lines += [
        "",
        "Not published: the original Kaggle files (`data/original/`, git-ignored) "
        "and `hubs.csv`. Hub columns are folded into `stores`.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def _load_table(name: str, processed_dir: Path, synthetic_dir: Path) -> pd.DataFrame:
    """Reads one published table from its layer directory.

    Args:
        name: Table name, also the CSV file stem.
        processed_dir: Directory with the processed CSV files.
        synthetic_dir: Directory with the synthetic CSV files.

    Returns:
        The table as a DataFrame.
    """
    layer = TABLES[name]["layer"]
    folder = processed_dir if layer == "processed" else synthetic_dir
    return read_csv(Path(folder) / f"{name}.csv")


def build_catalog(processed_dir, synthetic_dir, out_dir) -> list[Path]:
    """Writes the per-table and index catalog files.

    Args:
        processed_dir: Directory with the processed CSV files.
        synthetic_dir: Directory with the synthetic CSV files.
        out_dir: Destination directory, created if missing.

    Returns:
        The paths of all written files.
    """
    processed_dir, synthetic_dir, out_dir = (
        Path(processed_dir),
        Path(synthetic_dir),
        Path(out_dir),
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    # Pass 1: statistics for every table (one table in memory at a time).
    stats: dict[str, dict] = {}
    for name in ALL_TABLES:
        spec = TABLES[name]
        df = _load_table(name, processed_dir, synthetic_dir)
        documented = spec["columns"]
        missing = [c for c in documented if c not in df.columns]
        if missing:
            warnings.warn(f"{name}: documented but not in the CSV: {missing}")
        columns = {
            col: _column_stats(df[col], documented.get(col)) for col in df.columns
        }
        for col in df.columns:
            if col not in documented:
                warnings.warn(f"{name}: column '{col}' is not documented in TABLES")
        pk = spec["primary_key"]
        stats[name] = {
            "row_count": len(df),
            "primary_key_unique": bool(not df.duplicated(pk).any()),
            "columns": columns,
            "nested": (
                _nested_json_schema(
                    df[spec["nested_json"]["column"]],
                    spec["nested_json"],
                )
                if "nested_json" in spec
                else None
            ),
            "file": _rel(
                (processed_dir if spec["layer"] == "processed" else synthetic_dir)
                / f"{name}.csv"
            ),
        }
        del df

    relations = _relations(stats)

    # Pass 2: write the files.
    written: list[Path] = []
    table_docs = []
    for name in ALL_TABLES:
        spec = TABLES[name]
        info = stats[name]
        doc = {
            "table": name,
            "layer": spec["layer"],
            "file": info["file"],
            "description": spec["description"],
            "grain": spec["grain"],
            "row_count": info["row_count"],
            "primary_key": spec["primary_key"],
            "primary_key_unique": info["primary_key_unique"],
            "foreign_keys": spec["foreign_keys"],
            "notes": spec.get("notes", []),
            "columns": info["columns"],
        }
        if info["nested"] is not None:
            doc["nested_json"] = info["nested"]
        doc["provenance_labels"] = PROVENANCE_LABELS
        json_path = out_dir / f"{name}.json"
        md_path = out_dir / f"{name}.md"
        json_path.write_text(
            json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        md_path.write_text(
            _render_markdown(doc, relations, {n: s["file"] for n, s in stats.items()}),
            encoding="utf-8",
        )
        written += [json_path, md_path]
        table_docs.append(
            {
                "table": name,
                "layer": spec["layer"],
                "row_count": info["row_count"],
                "grain": spec["grain"],
                "primary_key": spec["primary_key"],
                "file": info["file"],
                "catalog_json": _rel(json_path),
                "catalog_md": _rel(md_path),
            }
        )

    index = {
        "generated_by": "pipelines/brazil_delivery/catalog.py",
        "provenance_labels": PROVENANCE_LABELS,
        "tables": table_docs,
        "relations": relations,
    }
    index_json = out_dir / "index.json"
    index_md = out_dir / "index.md"
    index_json.write_text(
        json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    index_md.write_text(_render_index_markdown(index), encoding="utf-8")
    written += [index_json, index_md]
    return written


def main(argv=None) -> int:
    """Runs the catalog build from the command line.

    Args:
        argv: Optional argument list.

    Returns:
        0 on success.
    """
    parser = argparse.ArgumentParser(description="Build the dataset data catalog.")
    parser.add_argument("--processed", type=Path, default=DEFAULT_PROCESSED)
    parser.add_argument("--synthetic", type=Path, default=DEFAULT_SYNTHETIC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    written = build_catalog(args.processed, args.synthetic, args.out)
    for path in written:
        print(_rel(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
