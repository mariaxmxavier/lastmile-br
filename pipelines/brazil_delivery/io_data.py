"""Load and verify the original Brazilian delivery center CSV files.

The original files are read-only inputs. They are only written once, when
they are extracted from the source zip or copied from the Kaggle download.
Processed copies of the originals are written to a separate folder by
``write_processed``.
"""

import hashlib
import shutil
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ORIGINAL_FILES = [
    "channels.csv",
    "deliveries.csv",
    "drivers.csv",
    "hubs.csv",
    "orders.csv",
    "payments.csv",
    "stores.csv",
]
PROCESSED_COPY_FILES = ["deliveries.csv", "orders.csv", "payments.csv"]
ZIP_NAME = "brazilian-delivery-center.zip"
KAGGLE_DATASET = "nosbielcs/brazilian-delivery-center"
TIMESTAMP_FORMAT = "%m/%d/%Y %I:%M:%S %p"
DEFAULT_SEED = 42
MODAL_MAP = {"MOTOBOY": "motoboy", "BIKER": "bike"}
MODAL_CATEGORIES = ["bike", "electric_bike", "motoboy"]
ELECTRIC_QUANTILE = 0.75


def read_csv(path, **kwargs):
    """Read a CSV file, falling back to latin-1 when it is not valid UTF-8.

    Args:
        path: Path to the CSV file.
        **kwargs: Extra keyword arguments passed to ``pandas.read_csv``.

    Returns:
        The parsed DataFrame.
    """
    try:
        return pd.read_csv(path, encoding="utf-8", **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1", **kwargs)


def _find_file(root, name):
    """Return the first file called ``name`` under ``root``, or None."""
    for candidate in Path(root).rglob(name):
        if candidate.is_file():
            return candidate
    return None


def ensure_originals(orig_dir):
    """Make sure the seven original CSV files exist in ``orig_dir``.

    If any file is missing, the source zip in ``orig_dir`` is extracted when
    present. Otherwise the dataset is downloaded with kagglehub and the CSV
    files are copied into ``orig_dir``. Existing files are never overwritten.

    Args:
        orig_dir: Directory that holds (or will hold) the original CSV files.

    Returns:
        A dict mapping each CSV file name to its absolute path.

    Raises:
        FileNotFoundError: If a required file is still missing after
            extraction or download.
    """
    orig_dir = Path(orig_dir)
    orig_dir.mkdir(parents=True, exist_ok=True)

    missing = [name for name in ORIGINAL_FILES if not (orig_dir / name).is_file()]
    if missing:
        zip_path = orig_dir / ZIP_NAME
        if zip_path.is_file():
            with zipfile.ZipFile(zip_path) as archive:
                archive.extractall(orig_dir)
        else:
            import kagglehub

            download_dir = Path(kagglehub.dataset_download(KAGGLE_DATASET))
            for name in missing:
                source = _find_file(download_dir, name)
                if source is not None:
                    shutil.copy2(source, orig_dir / name)

        # Zip archives may nest the CSV files in a sub-folder.
        for name in missing:
            if (orig_dir / name).is_file():
                continue
            source = _find_file(orig_dir, name)
            if source is not None and source.parent != orig_dir:
                shutil.copy2(source, orig_dir / name)

    still_missing = [name for name in ORIGINAL_FILES if not (orig_dir / name).is_file()]
    if still_missing:
        raise FileNotFoundError(
            f"Original files missing in {orig_dir}: {still_missing}"
        )

    return {name: str((orig_dir / name).resolve()) for name in ORIGINAL_FILES}


def sha256_manifest(paths):
    """Compute SHA-256 hashes of files, reading them in chunks.

    Args:
        paths: Dict mapping a file name to its path.

    Returns:
        A dict mapping each file name to its hex SHA-256 digest.
    """
    manifest = {}
    for name, path in paths.items():
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        manifest[name] = digest.hexdigest()
    return manifest


def inspect_schemas(paths):
    """Report the row count and column names of each file.

    Args:
        paths: Dict mapping a file name to its path.

    Returns:
        A dict mapping each file name to ``{"rows": int, "columns": list}``.
    """
    schemas = {}
    for name, path in paths.items():
        frame = read_csv(path)
        schemas[name] = {"rows": int(len(frame)), "columns": list(frame.columns)}
    return schemas


def _load_table(orig_dir, name, columns):
    """Read one original table, keeping only the requested columns."""
    return read_csv(Path(orig_dir) / name, usecols=columns)


def _derive_driver_modal(base, eligible):
    """Map driver modals to motoboy, bike or electric_bike.

    BIKER drivers whose median speed over their eligible deliveries is above
    the 75th percentile of BIKER-driver median speeds become electric_bike.

    Args:
        base: Joined base frame with raw ``driver_modal`` (MOTOBOY/BIKER).
        eligible: Boolean Series of rows with observed distance, duration,
            start time and origin.

    Returns:
        A tuple (modal Series, modal_source Series). modal_source is
        ORIGINAL or DERIVED_SPEED, and NaN where there is no driver modal.
    """
    speed = (base["delivery_distance_meters"] / 1000) / (base["duration_min"] / 60)
    per_driver = (
        pd.DataFrame(
            {
                "driver_id": base["driver_id"],
                "modal": base["driver_modal"],
                "speed": speed.where(eligible),
            }
        )
        .loc[base["driver_id"].notna()]
        .groupby("driver_id")
        .agg(modal=("modal", "first"), speed=("speed", "median"))
    )
    biker = (per_driver["modal"] == "BIKER").to_numpy()
    threshold = per_driver.loc[biker, "speed"].quantile(ELECTRIC_QUANTILE)
    electric_ids = per_driver.index[
        biker & (per_driver["speed"] > threshold).to_numpy()
    ]
    is_electric = base["driver_id"].isin(electric_ids).to_numpy()

    modal = base["driver_modal"].map(MODAL_MAP)
    modal = modal.mask(is_electric, "electric_bike")
    source = pd.Series(
        np.where(is_electric, "DERIVED_SPEED", "ORIGINAL"), index=base.index
    ).where(modal.notna())
    return modal, source


def _impute_modal(modal, store_id, rng):
    """Fill missing driver modals by sampling the modal mix of the same store.

    Stores without observed modals fall back to the overall modal mix.

    Args:
        modal: Series of driver modals (NaN where there is no driver).
        store_id: Series of store ids aligned with ``modal``.
        rng: numpy random Generator.

    Returns:
        A tuple (filled modal Series, boolean Series of imputed rows).
    """
    need = modal.isna().to_numpy()
    store_key = store_id.astype("float64")
    have = modal.notna() & store_key.notna()
    overall = (
        modal.dropna()
        .value_counts(normalize=True)
        .reindex(MODAL_CATEGORIES, fill_value=0.0)
    )
    table = pd.crosstab(store_key[have], modal[have]).reindex(
        columns=MODAL_CATEGORIES, fill_value=0
    )
    table = table.div(table.sum(axis=1), axis=0)
    table.index = table.index.astype("float64")

    probs = table.reindex(store_key[need].to_numpy()).to_numpy(dtype="float64")
    probs = np.where(np.isnan(probs), overall.to_numpy()[None, :], probs)
    cumulative = np.cumsum(probs, axis=1)
    draws = rng.random(len(cumulative))
    picks = np.minimum(
        (draws[:, None] >= cumulative).sum(axis=1), len(MODAL_CATEGORIES) - 1
    )

    filled = modal.copy()
    filled.loc[need] = np.array(MODAL_CATEGORIES)[picks]
    return filled, pd.Series(need, index=modal.index)


def load_base(orig_dir, rng=None):
    """Build the base frame with one row per delivery.

    Joins deliveries with orders, stores, hubs and drivers. The origin is the
    store position, or the hub position when the store has no coordinates.
    Driver modals are lowercase (motoboy, bike, electric_bike). Deliveries
    without a driver get a modal sampled from the same store's mix.

    Args:
        orig_dir: Directory that holds the original CSV files.
        rng: Optional numpy random Generator. Defaults to
            ``np.random.default_rng(42)``.

    Returns:
        A DataFrame with one row per ``delivery_id``. Raw timestamps and
        durations are kept here; add_features imputes missing values.
    """
    if rng is None:
        rng = np.random.default_rng(DEFAULT_SEED)
    ensure_originals(orig_dir)

    deliveries = _load_table(
        orig_dir,
        "deliveries.csv",
        [
            "delivery_id",
            "delivery_order_id",
            "driver_id",
            "delivery_distance_meters",
            "delivery_status",
        ],
    )
    orders = _load_table(
        orig_dir,
        "orders.csv",
        [
            "delivery_order_id",
            "store_id",
            "order_status",
            "order_moment_created",
            "order_moment_delivering",
            "order_metric_transit_time",
        ],
    ).drop_duplicates(subset="delivery_order_id")
    stores = _load_table(
        orig_dir,
        "stores.csv",
        ["store_id", "hub_id", "store_segment", "store_latitude", "store_longitude"],
    ).drop_duplicates(subset="store_id")
    hubs = _load_table(
        orig_dir,
        "hubs.csv",
        ["hub_id", "hub_city", "hub_state", "hub_latitude", "hub_longitude"],
    ).drop_duplicates(subset="hub_id")
    drivers = _load_table(
        orig_dir, "drivers.csv", ["driver_id", "driver_modal", "driver_type"]
    ).drop_duplicates(subset="driver_id")

    for frame, key in [
        (deliveries, "driver_id"),
        (orders, "store_id"),
        (stores, "store_id"),
        (stores, "hub_id"),
        (hubs, "hub_id"),
        (drivers, "driver_id"),
        (orders, "delivery_order_id"),
    ]:
        if key in frame.columns:
            frame[key] = pd.to_numeric(frame[key], errors="coerce").astype("Int64")

    base = deliveries.merge(orders, on="delivery_order_id", how="left")
    base = base.merge(stores, on="store_id", how="left")
    base = base.merge(hubs, on="hub_id", how="left")
    base = base.merge(drivers, on="driver_id", how="left")

    has_store_coords = base["store_latitude"].notna() & base["store_longitude"].notna()
    base["origin_lat"] = np.where(
        has_store_coords, base["store_latitude"], base["hub_latitude"]
    ).astype("float64")
    base["origin_lon"] = np.where(
        has_store_coords, base["store_longitude"], base["hub_longitude"]
    ).astype("float64")
    base["origin_source"] = np.where(has_store_coords, "store", "hub")

    base["start_ts"] = pd.to_datetime(
        base["order_moment_delivering"], format=TIMESTAMP_FORMAT, errors="coerce"
    )
    base["created_ts"] = pd.to_datetime(
        base["order_moment_created"], format=TIMESTAMP_FORMAT, errors="coerce"
    )
    base["duration_min"] = pd.to_numeric(
        base["order_metric_transit_time"], errors="coerce"
    ).astype("float64")
    base["delivery_distance_meters"] = pd.to_numeric(
        base["delivery_distance_meters"], errors="coerce"
    ).astype("float64")

    eligible = (
        (base["delivery_distance_meters"] > 0)
        & (base["duration_min"] > 0)
        & base["start_ts"].notna()
        & base["origin_lat"].notna()
    )
    modal, source = _derive_driver_modal(base, eligible)
    modal, imputed = _impute_modal(modal, base["store_id"], rng)
    base["driver_modal"] = modal
    base["modal_source"] = source.mask(imputed, "IMPUTED")

    keep = [
        "delivery_id",
        "delivery_order_id",
        "driver_id",
        "delivery_distance_meters",
        "delivery_status",
        "order_status",
        "store_id",
        "store_segment",
        "hub_id",
        "hub_city",
        "hub_state",
        "driver_modal",
        "modal_source",
        "driver_type",
        "origin_lat",
        "origin_lon",
        "origin_source",
        "start_ts",
        "created_ts",
        "duration_min",
    ]
    return base[keep].reset_index(drop=True)


def _store_hub_frame(orig_dir):
    """Return stores with hub city, state and coordinates joined in."""
    stores = read_csv(Path(orig_dir) / "stores.csv")
    hubs = read_csv(
        Path(orig_dir) / "hubs.csv",
        usecols=["hub_id", "hub_city", "hub_state", "hub_latitude", "hub_longitude"],
    ).drop_duplicates(subset="hub_id")
    return stores.merge(hubs, on="hub_id", how="left")


def write_processed(orig_dir, out_dir, base):
    """Write processed copies of the original tables to ``out_dir``.

    No hubs table is written. Stores get the hub city and state and missing
    coordinates filled from their hub. Channels are normalised to the single
    marketplace channel. Drivers get the lowercase modal and its source.
    Deliveries, orders and payments are copied unchanged. The originals are
    never modified.

    Args:
        orig_dir: Directory that holds the original CSV files.
        out_dir: Destination directory, created if missing.
        base: Base frame from load_base or add_features (uses driver_id,
            driver_modal and modal_source).

    Returns:
        A dict mapping each written file name to its path as a string.

    Raises:
        ValueError: If out_dir is the same directory as orig_dir.
    """
    orig_dir = Path(orig_dir)
    out_dir = Path(out_dir)
    if out_dir.resolve() == orig_dir.resolve():
        raise ValueError("out_dir must differ from orig_dir; originals are read-only")
    ensure_originals(orig_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}

    for name in PROCESSED_COPY_FILES:
        target = out_dir / name
        shutil.copy2(orig_dir / name, target)
        paths[name] = str(target.resolve())

    channels = read_csv(orig_dir / "channels.csv")
    channels_out = pd.DataFrame(
        {
            "channel_id": channels["channel_id"],
            "channel_name": "IFOOD APP",
            "channel_type": "MARKETPLACE",
            "original_channel_name": channels["channel_name"],
        }
    )
    target = out_dir / "channels.csv"
    channels_out.to_csv(target, index=False, encoding="utf-8")
    paths["channels.csv"] = str(target.resolve())

    merged = _store_hub_frame(orig_dir)
    has_store = merged["store_latitude"].notna() & merged["store_longitude"].notna()
    has_hub = merged["hub_latitude"].notna() & merged["hub_longitude"].notna()
    stores_out = merged.drop(columns=["hub_id", "hub_latitude", "hub_longitude"])
    stores_out["store_city"] = merged["hub_city"]
    stores_out["store_state"] = merged["hub_state"]
    stores_out["store_latitude"] = merged["store_latitude"].where(
        has_store, merged["hub_latitude"]
    )
    stores_out["store_longitude"] = merged["store_longitude"].where(
        has_store, merged["hub_longitude"]
    )
    stores_out["coord_source"] = np.select(
        [has_store, has_hub], ["ORIGINAL", "HUB_FILL"], default="MISSING"
    )
    stores_out = stores_out.drop(columns=["hub_city", "hub_state"])
    target = out_dir / "stores.csv"
    stores_out.to_csv(target, index=False, encoding="utf-8")
    paths["stores.csv"] = str(target.resolve())

    drivers = read_csv(orig_dir / "drivers.csv")
    observed = base.loc[
        base["driver_id"].notna()
        & base["modal_source"].isin(["ORIGINAL", "DERIVED_SPEED"]),
        ["driver_id", "driver_modal", "modal_source"],
    ]
    observed = observed.assign(driver_id=observed["driver_id"].astype("int64"))
    observed = observed.drop_duplicates("driver_id").set_index("driver_id")
    fallback = drivers["driver_modal"].str.upper().map(MODAL_MAP)
    drivers_out = drivers.copy()
    drivers_out["driver_modal"] = (
        drivers["driver_id"].map(observed["driver_modal"]).fillna(fallback)
    )
    drivers_out["modal_source"] = (
        drivers["driver_id"].map(observed["modal_source"]).fillna("ORIGINAL")
    )
    target = out_dir / "drivers.csv"
    drivers_out.to_csv(target, index=False, encoding="utf-8")
    paths["drivers.csv"] = str(target.resolve())

    return paths
