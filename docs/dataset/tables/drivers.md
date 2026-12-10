# drivers

- Layer: processed
- File: `data/processed/drivers.csv`
- Row count: 4,824
- JSON: [drivers.json](drivers.json)

Couriers with the lowercase vehicle category used by the pipeline. The category is an empirical rule, not a measured vehicle type.

## Keys and grain

- Grain: One row per courier.
- Primary key: `driver_id` (unique: yes)
- Referenced by:
  - `deliveries.driver_id` (many-to-one)
- Note: driver_modal electric_bike is set by a speed rule: a BIKER whose median delivery speed is above the 75th percentile of BIKER medians.
- Note: Couriers with no observed delivery keep the direct mapping and are labelled ORIGINAL.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `driver_id` | int64 | ORIGINAL |  | 0 | 4,824 | 133 | 66,494 | `133`, `138`, `140` | Courier identifier. Unique. Referenced by deliveries.driver_id. |
| `driver_modal` | str | DERIVED |  | 0 | 3 |  |  | `motoboy` (3,222), `bike` (1,207), `electric_bike` (395) | Lowercase category: motoboy (from MOTOBOY), bike (from BIKER), or electric_bike (BIKER with the speed rule). |
| `driver_type` | str | ORIGINAL |  | 0 | 2 |  |  | `FREELANCE` (3,939), `LOGISTIC OPERATOR` (885) | Driver type from the source, for example LOGISTIC OPERATOR or FREELANCE. |
| `modal_source` | str | DERIVED |  | 0 | 2 |  |  | `ORIGINAL` (4,429), `DERIVED_SPEED` (395) | Rule that produced driver_modal: ORIGINAL (direct mapping) or DERIVED_SPEED (electric_bike speed rule). |

## Join examples

Join `deliveries.driver_id` to `drivers.driver_id` (many-to-one):

```python
deliveries = pd.read_csv("data/processed/deliveries.csv")
drivers = pd.read_csv("data/processed/drivers.csv")
joined = deliveries.merge(drivers, left_on="driver_id", right_on="driver_id", how="left")
```
