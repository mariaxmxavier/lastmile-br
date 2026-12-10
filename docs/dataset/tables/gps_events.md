# gps_events

- Layer: synthetic
- File: `data/synthetic/gps_events.csv`
- Row count: 757,686
- JSON: [gps_events.json](gps_events.json)

Two simulated GPS-like points per delivery: a departure at the store and a closing point. There is no route between them. These are simulated, not real GPS traces.

## Keys and grain

- Grain: Two rows per delivery: DEPARTURE, then ARRIVAL or STOPPED.
- Primary key: `event_id` (unique: yes)
- Foreign keys:
  - `delivery_id` -> `deliveries.delivery_id`
- Note: DEPARTURE is at the store position; the closing point is at the simulated arrival. STOPPED is the closing event of FAILED deliveries.
- Note: expected_duration_min assumes travel time scales with distance. It is an assumption, not a measurement.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `event_id` | int64 | DERIVED |  | 0 | 757,686 | 1 | 757,686 | `1`, `2`, `3` | Sequence number from 1. Unique. |
| `delivery_id` | int64 | DERIVED |  | 0 | 378,843 | 2,174,658 | 3,144,739 | `2,174,658`, `2,174,660`, `2,174,661` | Delivery the event belongs to. Joins to deliveries.delivery_id. Two rows per delivery. |
| `timestamp` | datetime | DERIVED | datetime (local, ISO 8601) | 0 | 659,604 | 2021-01-01T02:19:54 | 2021-05-07T23:03:06 | `2021-01-01T14:42:08`, `2021-01-01T15:31:55`, `2021-01-01T14:43:36` | DEPARTURE is at start_ts; the closing event is at start_ts plus duration_min. Inherits IMPUTED values (see delivery_features). |
| `latitude` | float64 | DERIVED|SYNTHETIC | degrees (WGS84) | 0 | 251,644 | -30.210521 | -19.875356 | `-23.595775`, `-23.603168`, `-22.88582` | DEPARTURE uses the ORIGINAL store position (DERIVED). The closing point is simulated (SYNTHETIC). |
| `longitude` | float64 | DERIVED|SYNTHETIC | degrees (WGS84) | 0 | 285,007 | -51.448423 | -43.002066 | `-46.685984`, `-46.736588`, `-43.279218` | Same as latitude. |
| `event_type` | str | DERIVED |  | 0 | 3 |  |  | `DEPARTURE` (378,843), `ARRIVAL` (368,866), `STOPPED` (9,977) | DEPARTURE, ARRIVAL, or STOPPED (closing event of FAILED deliveries). |
| `distance_km` | float64 | DERIVED | km | 0 | 15,602 | 0 | 21.016 | `0`, `5.221`, `0.399` | Great-circle distance from the store to this point, 3 decimals. 0 for DEPARTURE. |
| `expected_duration_min` | float64 | DERIVED | minutes | 0 | 1,393 | 0 | 139.2 | `34.5`, `7`, `25.1` | Category P50 duration scaled by delivery distance over category P50 distance. Assumption. |
| `actual_duration_min` | float64 | DERIVED | minutes | 0 | 4,992 | 0 | 154,261.1 | `0`, `49.8`, `6.7` | 0 for DEPARTURE; duration_min of the delivery for the closing event (ORIGINAL or IMPUTED, see delivery_features). |
| `is_simulated` | bool | SYNTHETIC |  | 0 | 1 |  |  | `1` (757,686) | Always True. |

## Join examples

Join `gps_events.delivery_id` to `deliveries.delivery_id` (many-to-one):

```python
gps_events = pd.read_csv("data/synthetic/gps_events.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = gps_events.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```
