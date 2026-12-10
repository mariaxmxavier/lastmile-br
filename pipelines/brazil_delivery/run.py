"""Entry point for the Brazil delivery synthetic dataset pipeline.

Runs twelve stages from the original CSVs to the processed copies and the
synthetic exports, and prints rich progress and traceability panels.

Run from the repository root::

    python -m pipelines.brazil_delivery.run --seed 42
"""

from __future__ import annotations

import argparse
import json
import math
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from . import catalog, checks, features, geo, io_data, reactv_tools, text_gen

REPO_ROOT = Path(__file__).resolve().parents[2]
TOTAL_STAGES = 12
SCENARIOS = ("SUCCESS", "FAILED", "AMBIGUOUS", "ANOMALOUS")
SOURCE_FILES = [
    "deliveries.csv",
    "orders.csv",
    "stores.csv",
    "hubs.csv",
    "drivers.csv",
    "payments.csv",
    "channels.csv",
]
ORIGIN_COLS = [
    "delivery_distance_meters",
    "delivery_status",
    "order_status",
    "driver_modal",
    "driver_type",
    "store_segment",
    "hub_city",
    "hub_state",
    "origin_lat",
    "origin_lon",
    "origin_source",
    "start_ts",
    "duration_min",
]
DERIVED_COLS = [
    "category",
    "delivery_hour",
    "speed_kmh",
    "anomaly_flag",
    "duration_stratum",
    "scenario",
    "duration_source",
    "distance_source",
    "start_ts_source",
]
FEATURE_EXPORT_COLS = [
    "delivery_id",
    "driver_modal",
    "category",
    "modal_source",
    "duration_min",
    "duration_source",
    "start_ts",
    "start_ts_source",
    "distance_source",
    "delivery_distance_meters",
    "delivery_hour",
    "speed_kmh",
    "anomaly_flag",
    "scenario",
    "duration_stratum",
    "gps_offset_m",
]
DETAIL_COLS = [
    "address",
    "complement",
    "reference",
    "delivery_instructions",
    "historical_issues",
    "failure_reason",
    "access_type",
]


# ---------------------------------------------------------------------------
# Arguments and small helpers
# ---------------------------------------------------------------------------


def _parse_args(argv=None) -> argparse.Namespace:
    """Parses command-line arguments.

    Args:
        argv: Optional argument list; defaults to ``sys.argv``.

    Returns:
        The parsed namespace.
    """
    parser = argparse.ArgumentParser(description="Brazil delivery synthetic pipeline.")
    parser.add_argument("--orig", type=Path, default=REPO_ROOT / "data" / "original")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "synthetic")
    parser.add_argument(
        "--processed", type=Path, default=REPO_ROOT / "data" / "processed"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--offset-sd", type=float, default=15.0, help="Arrival offset sd (m)"
    )
    parser.add_argument(
        "--examples", type=int, default=2, help="Terminal samples per stage"
    )
    parser.add_argument("--audit-per-scenario", type=int, default=5)
    parser.add_argument(
        "--limit", type=int, default=None, help="Use only the first N base rows"
    )
    return parser.parse_args(argv)


def _plain(value):
    """Converts numpy, pandas and datetime values into JSON-friendly objects.

    Args:
        value: Any value, possibly nested in dicts or lists.

    Returns:
        The same content with native Python types, NaN and NaT as None.
    """
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if value is None or value is pd.NaT:
        return None
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _short(value, limit: int = 90) -> str:
    """Formats a value as a single truncated line for terminal output.

    Args:
        value: Value to display.
        limit: Maximum number of characters.

    Returns:
        The truncated text.
    """
    if isinstance(value, str):
        text = value
    else:
        text = json.dumps(_plain(value), ensure_ascii=False, default=str)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _pick(row, cols) -> dict:
    """Selects existing columns from a row as plain values.

    Args:
        row: A pandas Series.
        cols: Column names to select.

    Returns:
        Mapping of column name to plain value (missing columns skipped).
    """
    return {c: _plain(row[c]) for c in cols if c in row.index}


def _find_path(paths: dict, stem: str):
    """Returns the path whose file name stem matches ``stem``.

    Args:
        paths: Mapping of file name to path.
        stem: File stem such as ``deliveries``.

    Returns:
        The matching path.
    """
    return next(v for k, v in paths.items() if Path(k).stem == stem)


def _table(title: str, headers, rows) -> Table:
    """Builds a rich table from headers and rows.

    Args:
        title: Table title.
        headers: Column headers.
        rows: Iterable of row sequences.

    Returns:
        A rich Table.
    """
    table = Table(title=title)
    for header in headers:
        table.add_column(str(header), overflow="fold")
    for row in rows:
        table.add_row(*[_short(v, 80) for v in row])
    return table


def _progress(console: Console) -> Progress:
    """Creates the shared progress display used by all stages.

    Args:
        console: Rich console to render to.

    Returns:
        An unstarted Progress instance.
    """
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        TextColumn("{task.fields[rate]}"),
        TextColumn("skipped={task.fields[skipped]}"),
        console=console,
    )


def _begin(prog: Progress, number: int, title: str, total=None, skipped="-") -> int:
    """Prints the stage header and adds its progress task.

    Args:
        prog: The shared Progress instance.
        number: Stage number (1-based).
        title: Stage title.
        total: Expected work units, or None when indeterminate.
        skipped: Skipped-count text shown on the progress line.

    Returns:
        The progress task id.
    """
    prog.console.rule(f"[bold cyan][{number:02d}/{TOTAL_STAGES}] {title}", align="left")
    return prog.add_task(title, total=total, rate="", skipped=skipped)


def _done(prog: Progress, tid: int, total: int = 1, rate: str = "") -> None:
    """Marks a stage task complete.

    Args:
        prog: The shared Progress instance.
        tid: Progress task id.
        total: Final total; also the completed count.
        rate: Optional rate text.
    """
    prog.update(tid, total=total, completed=total, rate=rate)


def _make_cb(prog: Progress, tid: int, total: int):
    """Builds a progress callback that reports completed work and rate.

    Args:
        prog: The shared Progress instance.
        tid: Progress task id.
        total: Total work units, used to clamp the completed count.

    Returns:
        A function ``cb(n_done)`` for the generator modules.
    """
    start = time.perf_counter()

    def cb(n_done) -> None:
        """Updates the progress task with the number of units done.

        Args:
            n_done: Units completed so far.
        """
        done = min(int(n_done), total)
        rate = done / max(time.perf_counter() - start, 1e-9)
        prog.update(tid, completed=done, rate=f"{rate:,.0f}/s")

    return cb


def _pick_samples(gen_df: pd.DataFrame, k: int) -> pd.DataFrame:
    """Chooses up to ``k`` rows per scenario for the traceability panels.

    Args:
        gen_df: All generated deliveries with final scenario labels.
        k: Rows per scenario.

    Returns:
        Concatenated sample rows in scenario order.
    """
    parts = [gen_df[gen_df["scenario"] == s].head(k) for s in SCENARIOS]
    return pd.concat(parts) if parts else gen_df.head(0)


# ---------------------------------------------------------------------------
# Traceability records and panels
# ---------------------------------------------------------------------------


def _source(row) -> dict:
    """Describes the source records behind one delivery.

    Args:
        row: Delivery row.

    Returns:
        Dict of key identifiers and the source file list.
    """
    ids = _pick(
        row, ["delivery_id", "delivery_order_id", "store_id", "hub_id", "driver_id"]
    )
    return {**ids, "files": list(SOURCE_FILES)}


def _rec(
    stage: str,
    row,
    *,
    source,
    original,
    derived,
    assumptions,
    method,
    generated,
    provenance,
) -> dict:
    """Assembles one traceability record.

    Args:
        stage: Stage label, e.g. ``07_destinations``.
        row: Delivery row the record describes.
        source: Source record identifiers.
        original: Observed input values.
        derived: Values derived from the observations.
        assumptions: Synthetic assumptions as text.
        method: Generation method description.
        generated: Generated values.
        provenance: Mapping of section to ORIGINAL, DERIVED or SYNTHETIC.

    Returns:
        A JSON-friendly dict.
    """
    return {
        "delivery_id": _plain(row["delivery_id"]),
        "stage": stage,
        "scenario": _plain(row["scenario"]),
        "source_records": source,
        "original_values": original,
        "derived_features": derived,
        "assumptions": assumptions,
        "generation_method": method,
        "generated_values": generated,
        "provenance": provenance,
    }


def _dest_records(samples: pd.DataFrame, offset_sd: float) -> list[dict]:
    """Builds stage 7 records for the sample deliveries.

    Args:
        samples: Sample delivery rows after make_destinations.
        offset_sd: Arrival offset standard deviation in metres.

    Returns:
        One record per sample row.
    """
    return [
        _rec(
            "07_destinations",
            row,
            source=_source(row),
            original=_pick(
                row,
                [
                    "origin_lat",
                    "origin_lon",
                    "delivery_distance_meters",
                    "origin_source",
                ],
            ),
            derived=_pick(
                row,
                ["category", "speed_kmh", "anomaly_flag", "distance_source"],
            ),
            assumptions=[
                "Bearing uniform on 0-360 degrees (no road network used)",
                f"Arrival offset ~ Gaussian(sd={offset_sd} m) scaled by category",
                "delivery_distance_meters treated as the exact origin-to-destination distance; invalid distances were imputed upstream from P5-P95 donors; coordinates are clipped to the Brazil box as a safety step",
                "AMBIGUOUS when gps_offset_m is above the category P75",
            ],
            method="numpy vectorised haversine great-circle destination, Gaussian arrival offset, haversine dest-to-arrival",
            generated=_pick(
                row,
                [
                    "dest_lat",
                    "dest_lon",
                    "arrival_lat",
                    "arrival_lon",
                    "gps_offset_m",
                    "scenario",
                ],
            ),
            provenance={
                "original_values": "ORIGINAL",
                "derived_features": "DERIVED",
                "generated_values": "SYNTHETIC",
            },
        )
        for _, row in samples.iterrows()
    ]


def _text_records(
    samples: pd.DataFrame, details: pd.DataFrame, chats: pd.DataFrame
) -> list[dict]:
    """Builds stage 8 records for the sample deliveries.

    Args:
        samples: Sample delivery rows.
        details: Details frame from text_gen.make_details.
        chats: Chat frame from text_gen.make_chats.

    Returns:
        One record per sample row that has a details row.
    """
    det = details.set_index("delivery_id")
    records = []
    for _, row in samples.iterrows():
        did = row["delivery_id"]
        if did not in det.index:
            continue
        chat_rows = chats[chats["delivery_id"] == did]
        chat_list = json.loads(chat_rows.iloc[0]["messages"]) if len(chat_rows) else []
        records.append(
            _rec(
                "08_details_chats",
                row,
                source=_source(row),
                original=_pick(
                    row,
                    [
                        "hub_city",
                        "hub_state",
                        "store_segment",
                        "delivery_status",
                        "order_status",
                    ],
                ),
                derived=_pick(
                    row,
                    [
                        "dest_lat",
                        "dest_lon",
                        "gps_offset_m",
                        "anomaly_flag",
                        "duration_min",
                    ],
                ),
                assumptions=[
                    "Street, bairro and building number are synthetic Faker pt_BR values",
                    "Access type, instructions and history are drawn from template pools",
                    "Chat outcome is limited to what the delivery status supports",
                ],
                method="Faker('pt_BR') plus rng-selected templates per scenario (text_gen.make_details, make_chats)",
                generated={**_pick(det.loc[did], DETAIL_COLS), "chat": chat_list},
                provenance={
                    "original_values": "ORIGINAL",
                    "derived_features": "DERIVED",
                    "generated_values": "SYNTHETIC",
                },
            )
        )
    return records


def _gps_records(pairs) -> list[dict]:
    """Builds stage 9 records from the two-point GPS events of sample deliveries.

    Args:
        pairs: Iterable of (sample row, events frame) tuples; each events frame
            holds the DEPARTURE and closing (ARRIVAL or STOPPED) rows.

    Returns:
        One record per pair.
    """
    records = []
    for row, events in pairs:
        records.append(
            _rec(
                "09_gps_events",
                row,
                source=_source(row),
                original=_pick(
                    row, ["origin_lat", "origin_lon", "start_ts", "duration_min"]
                ),
                derived=_pick(
                    row,
                    [
                        "delivery_distance_meters",
                        "arrival_lat",
                        "arrival_lon",
                        "gps_offset_m",
                    ],
                ),
                assumptions=[
                    "Two points per delivery: DEPARTURE at the origin store, closing point at the arrival",
                    "No route or trajectory is simulated; distance_km is great-circle origin to arrival",
                    "expected_duration_min = category P50 duration scaled by distance / category P50 distance",
                    "Events are simulated (is_simulated=True), not real GPS traces",
                ],
                method="geo.make_gps_events on this 1-row frame: lat/lon, distance_km, expected and actual minutes",
                generated={
                    "points": _plain(
                        events[
                            [
                                "event_type",
                                "timestamp",
                                "latitude",
                                "longitude",
                                "distance_km",
                                "expected_duration_min",
                                "actual_duration_min",
                            ]
                        ].to_dict("records")
                    )
                },
                provenance={
                    "original_values": "ORIGINAL",
                    "derived_features": "DERIVED",
                    "generated_values": "SYNTHETIC",
                },
            )
        )
    return records


def _print_trace(console: Console, rec: dict) -> None:
    """Prints one traceability panel for a record.

    Args:
        console: Console to print to.
        rec: Traceability record.
    """
    table = Table(
        title=f"{rec['stage']} | delivery {rec['delivery_id']} | scenario {rec['scenario']}",
        expand=True,
    )
    table.add_column("Block", style="cyan", no_wrap=True)
    table.add_column("Field", no_wrap=True)
    table.add_column("Value", overflow="fold")
    table.add_column("Tag", no_wrap=True)

    def block(name: str, data: dict, tag: str) -> None:
        """Adds one row per key of a data mapping to the panel table.

        Args:
            name: Block name shown in the first column.
            data: Mapping of field to value.
            tag: Provenance tag shown in the last column.
        """
        for key, value in data.items():
            table.add_row(name, key, _short(value, 120), tag)

    block("ORIGINAL DATA", rec["source_records"], "ORIGINAL")
    block("ORIGINAL DATA", rec["original_values"], "ORIGINAL")
    block("PREMISES", rec["derived_features"], "OBSERVED")
    for i, text in enumerate(rec["assumptions"], 1):
        table.add_row("PREMISES", f"assumption {i}", text, "ASSUMPTION")
    table.add_row("TRANSFORMATION", "method", rec["generation_method"], "METHOD")
    block(
        "GENERATED DATA",
        rec["generated_values"],
        rec["provenance"].get("generated_values", "SYNTHETIC"),
    )
    table.add_row("PROVENANCE", "sections", _short(rec["provenance"], 120), "-")
    console.print(table)


def _check_fields(check: dict) -> tuple[str, bool, str]:
    """Reads name, passed and detail from one check result.

    Args:
        check: One entry from checks.run_checks.

    Returns:
        Tuple of (name, passed, detail).
    """
    name = check.get("check_name") or check.get("name") or check.get("check") or "?"
    return str(name), bool(check.get("passed")), str(check.get("detail", ""))


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------


def main(argv=None) -> int:
    """Runs the twelve pipeline stages.

    Args:
        argv: Optional argument list.

    Returns:
        0 when all integrity checks pass, 1 otherwise.
    """
    args = _parse_args(argv)
    console = Console()
    rng = np.random.default_rng(args.seed)
    Faker.seed(args.seed)
    out: Path = args.out
    processed: Path = args.processed
    out.mkdir(parents=True, exist_ok=True)

    with _progress(console) as prog:
        # 01 Originals
        tid = _begin(prog, 1, "Ensure original CSVs")
        paths = io_data.ensure_originals(args.orig)
        prog.console.print(_table("Original files", ["File", "Path"], paths.items()))
        _done(prog, tid)

        # 02 Manifest before
        tid = _begin(prog, 2, "SHA-256 manifest of originals (before)")
        manifest_before = io_data.sha256_manifest(paths)
        prog.console.print(
            _table(
                "SHA-256 (before)",
                ["File", "SHA-256 (first 16)"],
                [(k, v[:16]) for k, v in manifest_before.items()],
            )
        )
        _done(prog, tid)

        # 03 Schemas
        tid = _begin(prog, 3, "Inspect schemas")
        schemas = io_data.inspect_schemas(paths)
        prog.console.print(
            _table(
                "Schemas",
                ["File", "Rows", "Columns"],
                [
                    (k, v.get("rows"), ", ".join(map(str, v.get("columns", []))))
                    for k, v in schemas.items()
                ],
            )
        )
        _done(prog, tid)

        # 04 Base frame and processed copies
        tid = _begin(prog, 4, "Load base frame and write processed copies")
        base = io_data.load_base(args.orig, rng)
        written = io_data.write_processed(args.orig, processed, base)
        prog.console.print(
            _table(
                "Processed copies",
                ["File", "Path"],
                [(k, v) for k, v in written.items()],
            )
        )
        if args.limit:
            base = base.head(args.limit)
        prog.console.print(f"base rows: {len(base):,}")
        _done(prog, tid)

        # 05 Features and imputation (every delivery is generated)
        tid = _begin(prog, 5, "Features and imputation", total=len(base))
        gen_df = features.add_features(base, rng)
        _done(prog, tid, total=len(gen_df))
        n_dur = int((gen_df["duration_source"] == "IMPUTED").sum())
        n_dist = int((gen_df["distance_source"] == "IMPUTED").sum())
        n_start = int((gen_df["start_ts_source"] == "IMPUTED").sum())
        prog.console.print(
            f"deliveries generated: {len(gen_df):,}  imputed: duration {n_dur:,}, "
            f"distance {n_dist:,}, start_ts {n_start:,}"
        )

        # 06 Profiles
        tid = _begin(prog, 6, "Category profiles")
        profiles = features.compute_profiles(gen_df)
        prog.console.print(
            Panel(
                f"OBSERVED profile keys: {', '.join(profiles.keys())}\n"
                f"{_short(profiles, 600)}",
                title="Stage 06 | PREMISES (profiles)",
                expand=True,
            )
        )
        _done(prog, tid)

        # 07 Destinations
        tid = _begin(prog, 7, "Destinations and arrival offsets", total=len(gen_df))
        gen_df = geo.make_destinations(
            gen_df, profiles, rng, offset_sd_m=args.offset_sd
        )
        _done(prog, tid, total=len(gen_df))
        samples = _pick_samples(gen_df, args.audit_per_scenario)
        dest_recs = _dest_records(samples, args.offset_sd)
        for rec in dest_recs[: args.examples]:
            _print_trace(prog.console, rec)

        # 08 Details and chats
        tid = _begin(prog, 8, "Delivery details and chats", total=len(gen_df))
        details = text_gen.make_details(
            gen_df, profiles, rng, progress=_make_cb(prog, tid, len(gen_df))
        )
        chats = text_gen.make_chats(
            gen_df, details, rng, progress=_make_cb(prog, tid, len(gen_df))
        )
        details.to_csv(out / "delivery_details.csv", index=False)
        chats.to_csv(out / "chat_messages.csv", index=False)
        _done(prog, tid, total=len(gen_df))
        text_recs = _text_records(samples, details, chats)
        for rec in text_recs[: args.examples]:
            _print_trace(prog.console, rec)

        # 09 GPS events (two points per delivery)
        tid = _begin(prog, 9, "GPS events (2 points per delivery)", total=len(gen_df))
        gps_path = out / "gps_events.csv"
        n_events = geo.write_gps_csv(gen_df, profiles, gps_path)
        _done(prog, tid, total=len(gen_df))
        prog.console.print(f"gps rows written: {int(n_events):,} -> {gps_path}")
        (out / "profiles.json").write_text(
            json.dumps(_plain(profiles), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        pairs = [
            (samples.iloc[i], geo.make_gps_events(samples.iloc[[i]], profiles))
            for i in range(len(samples))
        ]
        gps_recs = _gps_records(pairs)
        for rec in gps_recs[: args.examples]:
            _print_trace(prog.console, rec)

        # 10 ReActV verification
        tid = _begin(prog, 10, "ReActV tool verification", total=len(samples))
        det_idx = details.set_index("delivery_id")
        for i in range(len(samples)):
            row = samples.iloc[i]
            merged = dict(row.to_dict())
            if row["delivery_id"] in det_idx.index:
                merged.update(det_idx.loc[row["delivery_id"]].to_dict())
            outputs = reactv_tools.run_tools(merged, profiles)
            if i < args.examples:
                prog.console.print(
                    _table(
                        f"ReActV | delivery {row['delivery_id']} ({row['scenario']})",
                        ["Tool", "Output"],
                        [(k, v) for k, v in outputs.items()],
                    )
                )
            prog.update(tid, completed=i + 1)
        _done(prog, tid, total=max(len(samples), 1))

        # 11 Integrity checks and exports
        tid = _begin(prog, 11, "Integrity checks and exports")
        manifest_after = io_data.sha256_manifest(paths)
        deliveries = io_data.read_csv(_find_path(paths, "deliveries"))
        gen_df[FEATURE_EXPORT_COLS].to_csv(out / "delivery_features.csv", index=False)
        results = checks.run_checks(
            manifest_before,
            manifest_after,
            deliveries,
            gen_df,
            details,
            chats,
            str(gps_path),
            str(processed),
        )
        (out / "checks.json").write_text(
            json.dumps(_plain(results), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (out / "manifest_sha256.json").write_text(
            json.dumps(
                {
                    "algorithm": "sha256",
                    "before": _plain(manifest_before),
                    "after": _plain(manifest_after),
                    "unchanged": manifest_before == manifest_after,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        stale = out / "generation_examples.jsonl"
        if stale.exists():
            stale.unlink()
        check_rows = [_check_fields(c) for c in results]
        failed = [name for name, passed, _ in check_rows if not passed]
        prog.console.print(
            _table(
                "Integrity checks",
                ["Check", "Passed", "Detail"],
                [(n, p, d) for n, p, d in check_rows],
            )
        )
        _done(prog, tid)

        # 12 Summary
        tid = _begin(prog, 12, "Summary and documentation")
        dataset_doc = REPO_ROOT / "docs" / "dataset" / "README.md"
        paper_dir = REPO_ROOT / "docs" / "paper"
        prog.console.print(
            _table(
                "Documentation",
                ["Path", "Exists"],
                [
                    (str(dataset_doc), dataset_doc.exists()),
                    (str(paper_dir), paper_dir.exists()),
                ],
            )
        )
        exports = [
            "delivery_details.csv",
            "delivery_features.csv",
            "gps_events.csv",
            "chat_messages.csv",
            "profiles.json",
            "manifest_sha256.json",
            "checks.json",
        ]
        prog.console.print(
            _table(
                "Exports",
                ["File", "Bytes", "Path"],
                [
                    (
                        n,
                        (out / n).stat().st_size if (out / n).exists() else "missing",
                        str(out / n),
                    )
                    for n in exports
                ],
            )
        )
        scenario_counts = gen_df["scenario"].value_counts()
        modal_counts = gen_df["category"].value_counts()
        summary_rows = [
            ("deliveries generated", len(gen_df)),
            ("gps rows", n_events),
            ("processed dir", str(processed)),
            ("checks passed", f"{len(check_rows) - len(failed)}/{len(check_rows)}"),
            ("originals unchanged", manifest_before == manifest_after),
        ]
        summary_rows += [
            (f"scenario {s}", int(scenario_counts.get(s, 0))) for s in SCENARIOS
        ]
        summary_rows += [(f"modal {m}", int(n)) for m, n in modal_counts.items()]
        prog.console.print(
            _table("Integrity summary", ["Metric", "Value"], summary_rows)
        )
        catalog_dir = REPO_ROOT / "docs" / "dataset" / "tables"
        catalog_files = catalog.build_catalog(processed, out, catalog_dir)
        prog.console.print(f"data catalog: {len(catalog_files)} files -> {catalog_dir}")
        _done(prog, tid)

    if failed:
        console.print(f"[red]Failed checks: {', '.join(failed)}[/red]")
        return 1
    console.print("[green]All integrity checks passed.[/green]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
