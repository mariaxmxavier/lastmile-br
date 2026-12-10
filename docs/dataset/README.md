# Brazil delivery dataset: methodology and provenance

Status: this describes the published v2 dataset. It has two parts. `data/processed/` holds copies of
the original tables, normalised. `data/synthetic/` holds simulated tables derived from them.
The run instructions are at the end of this file.

## Sources

- **Original data:** Kaggle `nosbielcs/brazilian-delivery-center`, seven CSVs (`channels`,
  `deliveries`, `drivers`, `hubs`, `orders`, `payments`, `stores`). They sit unmodified in
  `data/original/` (git-ignored) and are only read. `stores.csv` is latin-1; every CSV is read as
  UTF-8 with a latin-1 fallback.
- **Method reference:** ReActV, DOI [10.1145/3795513.3810458](https://doi.org/10.1145/3795513.3810458),
  Sections 2 and 3.1, adapted as described below.
- **Extensions beyond the source:** simulated destinations and courier stop points, two GPS events per
  delivery, chat dialogues and delivery details. These are simulated. They are not observations of real
  couriers or customers.

## Provenance labels

- **ORIGINAL:** copied from an original CSV, with no change to the value.
- **DERIVED:** computed deterministically from original values, such as a mapping, a join, a sum or a
  quantile.
- **IMPUTED:** an original value was missing or invalid and was replaced by a sample from an empirical
  distribution (seed 42). Each imputed field has a `*_source` column that is set to `IMPUTED`.
- **SYNTHETIC:** produced with randomness or templates. It is not an observation.

## Method

1. **Processed copies.** `deliveries`, `orders` and `payments` are copied unchanged. There is no hubs
   table in the processed set. Each store gets `store_city` and `store_state` from its hub. A store
   with no coordinates takes its hub's coordinates, and `coord_source` records `ORIGINAL` or `HUB_FILL`.
   `channels` keeps `channel_id`, sets `channel_name` to `IFOOD APP` and `channel_type` to
   `MARKETPLACE`, and keeps the source name in `original_channel_name`.
2. **Driver modal.** `driver_modal` is lowercase and takes one of three values: `motoboy`, `bike` or
   `electric_bike`. `MOTOBOY` maps to `motoboy`. `BIKER` maps to `bike`, except that a BIKER driver whose
   median delivery speed is above the 75th percentile of BIKER medians maps to `electric_bike`. This is an
   empirical rule, not a measured vehicle type. `modal_source` is `ORIGINAL` or `DERIVED_SPEED`.
3. **Base frame (one row per `delivery_id`).** Deliveries are joined to orders on `delivery_order_id`,
   orders to stores on `store_id`, stores to hubs on `hub_id`, and deliveries to drivers on `driver_id`.
   The origin is the store position, or the hub position when the store has none.
4. **Missing values, imputed.** Every delivery is eligible.
   - No driver: `driver_modal` is sampled from the modal mix of the same store (overall mix as fallback).
     `modal_source` is `IMPUTED`.
   - `duration_min` is missing or <= 0: it is sampled from the empirical duration distribution of the same
     category. `duration_source` is `IMPUTED` when this happens.
   - `start_ts` is missing: it is `order_moment_created` plus the category median lag from created to
     delivering. `start_ts_source` is `IMPUTED` when this happens.
   - Distance is <= 0 or above the category P99: it is sampled from the category distance distribution.
     `distance_source` is `IMPUTED` when this happens.
   - `category` equals `driver_modal`, which has three values. There is no `UNKNOWN` value.
5. **Profiles.** Profiles are computed on ORIGINAL-observed values only, never on imputed values. Per
   category they hold: volume; duration P25, P50, P75 and P95; the top three peak hours; and speed P50 and
   P99 (`speed_kmh = distance / duration`). They also hold distance percentiles per `driver_modal` and the
   status distribution. Profiles are written to `profiles.json`.
6. **Anomalies and scenarios.** `anomaly_flag` is set only on rows with original duration and distance.
   Thresholds are computed per category on those same rows. `IMPLAUSIBLE_SPEED` means speed > category P99
   speed (`speed_kmh = distance / duration`). `LONG_DURATION` means duration > category P95 duration.
   Precedence is `IMPLAUSIBLE_SPEED` over `LONG_DURATION`: a row that meets both rules is flagged
   `IMPLAUSIBLE_SPEED`. Otherwise the flag is `NONE`. Scenario precedence is FAILED, then ANOMALOUS, then
   AMBIGUOUS, then SUCCESS. FAILED means `delivery_status != DELIVERED` or `order_status = CANCELED`.
   ANOMALOUS means an anomaly flag is set. AMBIGUOUS is a SUCCESS row whose simulated arrival offset is
   above the category P75.
7. **Simulated geography.** The destination is the great-circle point at `delivery_distance_meters` from
   the origin, with a uniform random bearing. The arrival point is the destination plus a Gaussian offset
   (SD 15 m by default, scaled by category). This models where the courier stops.
8. **Simulated GPS events.** Each delivery has exactly two events, with no route or path between them.
   `DEPARTURE` is at the origin store at `start_ts`. The closing event is at the simulated arrival point at
   `start_ts + duration_min`. It is `ARRIVAL`, or `STOPPED` for FAILED deliveries. `distance_km` is the
   great-circle distance from origin to arrival. `expected_duration_min` is the category P50 duration scaled
   by `delivery_distance_meters / category P50 distance`. This scaling is an assumption. `actual_duration_min`
   is 0 for `DEPARTURE` and `duration_min` for the closing event.
9. **Chats.** Each delivery has one conversation. Its messages are stored as a nested JSON list in
   `messages`. Each message has `message_id` (1 to n within the conversation), `timestamp`, `sender_role`
   and `message_text`. Messages use Portuguese (pt_BR) templates from `Faker("pt_BR")`. A conversation has 2
   to 4 messages, and its outcome matches `delivery_status`. No language model is used.
10. **Delivery details and features.** `delivery_details` has one row per delivery, with the simulated
    address and access type. `delivery_features` has one row per delivery, with the derived features
    (category, start, duration, distance, the four `*_source` labels and scenario).
11. **Verification tools.** Seven plain functions run on each row: `identify_entrance`, `get_access_code`,
    `check_restrictions`, `get_delivery_history`, `verify_location`, `verify_timing` and `confirm_delivery`.
    `run_tools` runs all seven. They are used in `notebooks/dataset_examples.ipynb`. Their outputs are not
    written to any file.
12. **Determinism.** Seed 42 is used for `numpy.random.default_rng` and `Faker.seed`.

## Output tables

Tables are CSV unless stated. Every table row carries provenance through the column named in the tables
below. The notebook `notebooks/dataset_examples.ipynb` loads these tables and shows one example per
scenario.

### `data/processed/` (copies of the originals)

| Table | Rows | Provenance notes |
|---|---|---|
| `channels.csv` | one per channel | `channel_name` is DERIVED (constant `IFOOD APP`); `original_channel_name` is ORIGINAL |
| `deliveries.csv` | one per delivery | ORIGINAL, copied unchanged |
| `drivers.csv` | one per driver | `driver_modal` is DERIVED; `modal_source` is ORIGINAL or DERIVED_SPEED |
| `orders.csv` | one per order | ORIGINAL, copied unchanged |
| `payments.csv` | one per payment | ORIGINAL, copied unchanged |
| `stores.csv` | one per store row | `store_city` and `store_state` are ORIGINAL (from hubs); `store_latitude` and `store_longitude` are ORIGINAL or HUB_FILL, given by `coord_source` |

No `hubs.csv` is published. The hub columns are folded into `stores.csv`.

### `data/synthetic/` (simulated)

**`delivery_details.csv`** (one row per delivery, 1:1)

| Column | Provenance | Basis |
|---|---|---|
| delivery_id | DERIVED | key from `deliveries.csv` |
| address | SYNTHETIC | Faker pt_BR street and number, with bairro; `store_city` and `store_state` are ORIGINAL |
| complement | SYNTHETIC | template |
| reference | SYNTHETIC | template |
| latitude, longitude | SYNTHETIC | destination from ORIGINAL distance and origin, random bearing |
| delivery_instructions | SYNTHETIC | template |
| historical_issues | SYNTHETIC | template conditioned on the DERIVED scenario |
| failure_reason | DERIVED | template chosen from ORIGINAL `delivery_status` and `order_status` |
| access_type | SYNTHETIC | random choice from six types |
| is_simulated | SYNTHETIC | constant `True` |

**`gps_events.csv`** (two rows per delivery)

| Column | Provenance | Basis |
|---|---|---|
| event_id | DERIVED | sequence number from 1 |
| delivery_id | DERIVED | key from `deliveries.csv` |
| timestamp | DERIVED | `start_ts` (DEPARTURE) and `start_ts + duration_min` (closing event) |
| latitude, longitude | DERIVED origin, SYNTHETIC arrival | origin from ORIGINAL store position; arrival is simulated |
| event_type | DERIVED | `DEPARTURE`, then `ARRIVAL`, or `STOPPED` for FAILED |
| distance_km | DERIVED | great-circle distance from origin to arrival, 3 dp; 0 for DEPARTURE |
| expected_duration_min | DERIVED | category P50 duration scaled by distance, 1 dp (assumption) |
| actual_duration_min | DERIVED | `duration_min` on the closing event (ORIGINAL, or IMPUTED per `duration_source`); 0 for DEPARTURE |
| is_simulated | SYNTHETIC | constant `True` |

**`chat_messages.csv`** (one row per delivery, 1:1, nested JSON)

| Column | Provenance | Basis |
|---|---|---|
| conversation_id | DERIVED | sequence number from 1 |
| delivery_id | DERIVED | key from `deliveries.csv` |
| n_messages | DERIVED | count of entries in `messages` |
| messages | SYNTHETIC | JSON list of `{message_id, timestamp, sender_role, message_text}`, `ensure_ascii=False`; `message_text` matches the ORIGINAL `delivery_status` |
| is_simulated | SYNTHETIC | constant `True` |

**`delivery_features.csv`** (one row per delivery, 1:1, derived features)

| Column | Provenance | Basis |
|---|---|---|
| delivery_id | DERIVED | key from `deliveries.csv` |
| category | DERIVED | `driver_modal` |
| modal_source | DERIVED or IMPUTED | rule behind `driver_modal`: ORIGINAL, DERIVED_SPEED, or IMPUTED when `driver_id` is empty |
| start_ts, start_ts_source | DERIVED or IMPUTED | `order_moment_delivering`, or created plus category median lag |
| duration_min, duration_source | DERIVED or IMPUTED | `order_metric_transit_time` (minutes; `order_moment_delivered` or `finished` minus `order_moment_delivering`), or sampled from category |
| distance_source | DERIVED or IMPUTED | `delivery_distance_meters`, or sampled from category |
| scenario | DERIVED | rule in Method step 6; AMBIGUOUS from the simulated arrival offset |

**`profiles.json`** holds the profiles in Method step 5. It is ORIGINAL-observed only.

**All GPS coordinates, chat text and delivery text are SIMULATED.** They are not observations.

## Integrity checks

`checks.py` writes the results to `checks.json`. It runs these checks:

- SHA-256 of each original file is unchanged after the run (`manifest_sha256.json`).
- Primary keys are unique: `delivery_details.delivery_id`, `gps_events.event_id`,
  `chat_messages.conversation_id`.
- Every `delivery_id` in `deliveries.csv` has one row in `delivery_details.csv` (full coverage).
- Every `delivery_id` in the synthetic tables exists in `deliveries.csv`.
- Required columns have no missing values.
- Latitude is within [-34, 6] and longitude within [-74, -34].
- Each delivery has two GPS events, and `ARRIVAL` or `STOPPED` is not before `DEPARTURE`.
- Every chat's `messages` parses as JSON, and each message has the keys `message_id`, `timestamp`,
  `sender_role` and `message_text`.
- No chat claims a delivery for a delivery that is not DELIVERED.
- `driver_modal` and `category` have no `UNKNOWN` value, and `driver_modal` is one of `motoboy`, `bike` or
  `electric_bike`.
- `data/processed/hubs.csv` is absent, and every `channel_name` is `IFOOD APP`.
- `is_simulated` is `True` on every row of the synthetic tables.

## Data notes (checked read-only against the original CSVs)

- `deliveries`: 378,843 rows. `delivery_status`: DELIVERED 371,367, CANCELLED 7,253, DELIVERING 223.
  `driver_id` is missing in 15,886 rows.
- `orders`: 368,999 rows. `order_id`, `delivery_order_id` and `payment_order_id` are each unique.
- Keys that repeat, and so give many-to-one or many-to-many joins:
  - `deliveries.delivery_order_id`: 358,654 distinct values over 378,843 rows.
  - `payments.payment_order_id`: 350,334 distinct values over 400,834 rows.
  - `stores.store_id`: unique (951 stores).

## Diagrams

The diagrams show the published tables and their lineage. They are not exhaustive: the ER diagram
shows key and join columns only, and the lineage diagram shows the main stages only.

- **ER diagram** of the published tables: [`er_diagram.mmd`](er_diagram.mmd), rendered as
  [`er_diagram.svg`](er_diagram.svg).
- **Lineage flowchart** from original to processed, features and imputation, profiles, and synthetic
  tables, with provenance labels: [`lineage.mmd`](lineage.mmd), rendered as [`lineage.svg`](lineage.svg).

## Data catalog

For people and agents: one Markdown and one JSON file per published table, with keys, joins, column
provenance and computed column statistics. Start at [`tables/index.md`](tables/index.md). Regenerate
with `python -m pipelines.brazil_delivery.catalog`. The pipeline also rebuilds it as its last stage.

## Examples notebook

`notebooks/dataset_examples.ipynb` loads `data/processed/` and `data/synthetic/` with pandas. It shows
the overview counts, the profiles, one delivery per scenario (SUCCESS, FAILED, AMBIGUOUS and ANOMALOUS),
the parsed chat messages, the ReActV tool outputs, a duration histogram by modal, and the provenance table.
The notebook is written by hand. The pipeline does not generate it.

## Run

```sh
pip install -r requirements.txt
python -m pipelines.brazil_delivery.run
```

Run from the repository root. Python 3.14 is the target version in the spec.
If the original zip is absent, `kagglehub` downloads the dataset, which may need Kaggle credentials.

| Option | Default | Meaning |
|---|---|---|
| `--limit N` | none | process the first N deliveries (quick runs) |
| `--seed` | 42 | seed for NumPy and Faker |
| `--offset-sd` | 15.0 | arrival offset SD in metres |
| `--examples` | 2 | samples printed per stage |

Outputs are written to `data/processed/` (the copies) and `data/synthetic/` (`delivery_details.csv`,
`gps_events.csv`, `chat_messages.csv`, `delivery_features.csv`, `profiles.json`, `manifest_sha256.json`
and `checks.json`).
