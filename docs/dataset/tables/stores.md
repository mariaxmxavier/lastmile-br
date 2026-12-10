# stores

- Layer: processed
- File: `data/processed/stores.csv`
- Row count: 951
- JSON: [stores.json](stores.json)

Stores with segment, coordinates and the city and state of their hub. Coordinates come from the store, or from its hub when the store has none.

## Keys and grain

- Grain: One row per store.
- Primary key: `store_id` (unique: yes)
- Referenced by:
  - `orders.store_id` (many-to-one)
- Note: hubs.csv is not published. store_city and store_state come from each store's hub.
- Note: coord_source HUB_FILL marks rows whose coordinates were copied from the hub.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `store_id` | int64 | ORIGINAL |  | 0 | 951 | 3 | 4,679 | `3`, `6`, `8` | Store identifier. Unique. Referenced by orders.store_id. |
| `store_name` | str | ORIGINAL |  | 0 | 480 |  |  | `CUMIURI`, `PIMGUCIS DA VIVA `, `RASMUR S ` | Store name from the source. Some names have trailing spaces. |
| `store_segment` | str | ORIGINAL |  | 0 | 2 |  |  | `GOOD` (567), `FOOD` (384) | Store segment from the source, for example FOOD or GOOD. |
| `store_plan_price` | float64 | ORIGINAL | BRL (assumed) | 115 | 10 | 0 | 49.9 | `29` (252), `29.9` (177), `49` (173), `49.9` (159), `0` (62) | Plan price of the store from the source. |
| `store_latitude` | float64 | ORIGINAL|DERIVED | degrees (WGS84) | 0 | 97 | -30.085743 | -19.875356 | `-30.047415`, `-30.037415`, `-22.921475` | Store latitude. For coord_source HUB_FILL rows it is the hub latitude (DERIVED). |
| `store_longitude` | float64 | ORIGINAL|DERIVED | degrees (WGS84) | 0 | 91 | -51.245997 | -43.176536 | `-51.21351`, `-51.20352`, `-43.234822` | Store longitude. For coord_source HUB_FILL rows it is the hub longitude (DERIVED). |
| `store_city` | str | ORIGINAL |  | 0 | 4 |  |  | `SÃO PAULO` (460), `RIO DE JANEIRO` (326), `CURITIBA` (117), `PORTO ALEGRE` (48) | City of the store's hub (from hubs.csv). |
| `store_state` | str | ORIGINAL |  | 0 | 4 |  |  | `SP` (460), `RJ` (326), `PR` (117), `RS` (48) | State of the store's hub (from hubs.csv). |
| `coord_source` | str | DERIVED |  | 0 | 2 |  |  | `ORIGINAL` (935), `HUB_FILL` (16) | ORIGINAL when the store had coordinates; HUB_FILL when they were taken from its hub. |

## Join examples

Join `orders.store_id` to `stores.store_id` (many-to-one):

```python
orders = pd.read_csv("data/processed/orders.csv")
stores = pd.read_csv("data/processed/stores.csv")
joined = orders.merge(stores, left_on="store_id", right_on="store_id", how="left")
```
