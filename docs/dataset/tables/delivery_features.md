# delivery_features

- Layer: synthetic
- File: `data/synthetic/delivery_features.csv`
- Row count: 378,843
- JSON: [delivery_features.json](delivery_features.json)

Per-delivery analysis features: courier category, start time, duration, distance, speed, anomaly flag, scenario and the source labels that say which values were imputed.

## Keys and grain

- Grain: One row per delivery (1:1 with deliveries).
- Primary key: `delivery_id` (unique: yes)
- Foreign keys:
  - `delivery_id` -> `deliveries.delivery_id`
- Note: driver_modal and category hold the same value. For deliveries with empty driver_id the value is sampled from the store's modal mix (IMPUTED). modal_source gives the rule behind driver_modal: ORIGINAL, DERIVED_SPEED or IMPUTED.
- Note: anomaly_flag precedence: IMPLAUSIBLE_SPEED is checked before LONG_DURATION. A row gets IMPLAUSIBLE_SPEED when its speed is above the category P99 speed, otherwise LONG_DURATION when its duration is above the category P95 duration. Thresholds and flags use only rows with original duration and distance.
- Note: scenario precedence: FAILED, then ANOMALOUS, then AMBIGUOUS, then SUCCESS. AMBIGUOUS is a SUCCESS row whose gps_offset_m is above the category P75.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `delivery_id` | int64 | DERIVED |  | 0 | 378,843 | 2,174,658 | 3,144,739 | `2,174,658`, `2,174,660`, `2,174,661` | Delivery identifier from deliveries. Unique in this table. |
| `driver_modal` | str | DERIVED|IMPUTED |  | 0 | 3 |  |  | `motoboy` (278,004), `bike` (81,401), `electric_bike` (19,438) | Courier category (motoboy, bike, electric_bike). IMPUTED when driver_id is empty. |
| `category` | str | DERIVED |  | 0 | 3 |  |  | `motoboy` (278,004), `bike` (81,401), `electric_bike` (19,438) | Same value as driver_modal. Category key used by the profiles. |
| `modal_source` | str | DERIVED|IMPUTED |  | 0 | 3 |  |  | `ORIGINAL` (344,414), `DERIVED_SPEED` (18,543), `IMPUTED` (15,886) | Rule that produced driver_modal: ORIGINAL (direct mapping), DERIVED_SPEED (electric_bike speed rule), or IMPUTED (driver_id empty; sampled from the store's modal mix). |
| `duration_min` | float64 | ORIGINAL|IMPUTED | minutes | 0 | 12,562 | 0.02 | 154,261.1 | `49.78`, `6.73`, `9.52` | order_metric_transit_time (ORIGINAL), or a value sampled from the category when missing or <= 0 (IMPUTED). See duration_source. |
| `duration_source` | str | DERIVED |  | 0 | 2 |  |  | `ORIGINAL` (360,921), `IMPUTED` (17,922) | ORIGINAL when duration_min came from the source, IMPUTED otherwise. |
| `start_ts` | datetime | ORIGINAL|IMPUTED | datetime (local, ISO 8601) | 0 | 342,792 | 2021-01-01T02:19:54 | 2021-05-05T16:20:59 | `2021-01-01T14:42:08`, `2021-01-01T14:43:36`, `2021-01-01T14:48:05` | order_moment_delivering (ORIGINAL), or order_moment_created plus the category median lag (IMPUTED). See start_ts_source. |
| `start_ts_source` | str | DERIVED |  | 0 | 2 |  |  | `ORIGINAL` (362,957), `IMPUTED` (15,886) | ORIGINAL when start_ts came from order_moment_delivering, IMPUTED otherwise. |
| `distance_source` | str | DERIVED |  | 0 | 2 |  |  | `ORIGINAL` (374,973), `IMPUTED` (3,870) | ORIGINAL when delivery_distance_meters was valid, IMPUTED when it was <= 0 or above the category P99. |
| `delivery_distance_meters` | float64 | ORIGINAL|IMPUTED | meters | 0 | 14,577 | 3 | 20,995 | `5,199`, `410`, `3,784` | Source distance (ORIGINAL), or a value sampled from the category P5-P95 band (IMPUTED). See distance_source. |
| `delivery_hour` | int64 | DERIVED | hour (0-23) | 0 | 24 | 0 | 23 | `14`, `15`, `16` | Hour of start_ts. |
| `speed_kmh` | float64 | DERIVED | km/h | 0 | 339,729 | 0.000551 | 60,990 | `6.266372`, `3.655275`, `23.848739` | delivery_distance_meters divided by duration_min, in km/h. |
| `anomaly_flag` | str | DERIVED |  | 0 | 3 |  |  | `NONE` (357,315), `LONG_DURATION` (17,938), `IMPLAUSIBLE_SPEED` (3,590) | NONE; LONG_DURATION (duration above the category P95); or IMPLAUSIBLE_SPEED (speed above the category P99). |
| `scenario` | str | DERIVED |  | 0 | 4 |  |  | `SUCCESS` (261,024), `AMBIGUOUS` (86,804), `ANOMALOUS` (21,038), `FAILED` (9,977) | FAILED, ANOMALOUS, AMBIGUOUS or SUCCESS. Precedence as described in notes. |
| `duration_stratum` | str | DERIVED |  | 0 | 5 |  |  | `Q5` (75,769), `Q1` (75,769), `Q3` (75,769), `Q2` (75,768), `Q4` (75,768) | Quintile of duration_min over all rows, Q1 (shortest) to Q5 (longest). |
| `gps_offset_m` | float64 | SYNTHETIC | meters | 0 | 378,843 | 0.035302 | 74.707989 | `22.57278`, `13.922818`, `18.355726` | Simulated distance between the destination and the arrival point (Gaussian, SD 15 m by default, scaled by category). |

## Join examples

Join `delivery_features.delivery_id` to `deliveries.delivery_id` (one-to-one):

```python
delivery_features = pd.read_csv("data/synthetic/delivery_features.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = delivery_features.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```
