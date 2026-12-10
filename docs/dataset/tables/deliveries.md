# deliveries

- Layer: processed
- File: `data/processed/deliveries.csv`
- Row count: 378,843
- JSON: [deliveries.json](deliveries.json)

Deliveries as recorded by the source system. This is an unchanged copy of the original file and the base of every synthetic table.

## Keys and grain

- Grain: One row per delivery.
- Primary key: `delivery_id` (unique: yes)
- Foreign keys:
  - `delivery_order_id` -> `orders.delivery_order_id`
  - `driver_id` -> `drivers.driver_id`
- Referenced by:
  - `delivery_details.delivery_id` (one-to-one)
  - `gps_events.delivery_id` (many-to-one)
  - `chat_messages.delivery_id` (one-to-one)
  - `delivery_features.delivery_id` (one-to-one)
- Note: delivery_order_id repeats in this table; it is unique in orders. Each order can have several delivery rows.
- Note: driver_id is empty when no courier is assigned. In delivery_features, driver_modal is then a sampled value.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `delivery_id` | int64 | ORIGINAL |  | 0 | 378,843 | 2,174,658 | 3,144,739 | `2,174,658`, `2,174,660`, `2,174,661` | Delivery identifier. Unique. Keys delivery_details, gps_events, chat_messages and delivery_features. |
| `delivery_order_id` | int64 | ORIGINAL |  | 0 | 358,654 | 68,409,030 | 93,139,817 | `68,413,340`, `68,414,309`, `68,416,230` | Order identifier. Joins to orders.delivery_order_id. |
| `driver_id` | float64 | ORIGINAL |  | 15,886 | 4,583 | 133 | 66,459 | `8,378`, `2,473`, `7,615` | Courier identifier. Empty when no courier was assigned. Joins to drivers.driver_id. |
| `delivery_distance_meters` | float64 | ORIGINAL | meters | 73 | 16,477 | 0 | 7,251,291 | `5,199`, `410`, `3,784` | Distance from the source system, unchanged. Invalid values are imputed only in delivery_features (see distance_source there). |
| `delivery_status` | str | ORIGINAL |  | 0 | 3 |  |  | `DELIVERED` (371,367), `CANCELLED` (7,253), `DELIVERING` (223) | Delivery outcome from the source: DELIVERED, CANCELLED or DELIVERING. |

## Join examples

Join `deliveries.delivery_order_id` to `orders.delivery_order_id` (many-to-one):

```python
deliveries = pd.read_csv("data/processed/deliveries.csv")
orders = pd.read_csv("data/processed/orders.csv")
joined = deliveries.merge(orders, left_on="delivery_order_id", right_on="delivery_order_id", how="left")
```

Join `deliveries.driver_id` to `drivers.driver_id` (many-to-one):

```python
deliveries = pd.read_csv("data/processed/deliveries.csv")
drivers = pd.read_csv("data/processed/drivers.csv")
joined = deliveries.merge(drivers, left_on="driver_id", right_on="driver_id", how="left")
```

Join `delivery_details.delivery_id` to `deliveries.delivery_id` (one-to-one):

```python
delivery_details = pd.read_csv("data/synthetic/delivery_details.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = delivery_details.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```

Join `gps_events.delivery_id` to `deliveries.delivery_id` (many-to-one):

```python
gps_events = pd.read_csv("data/synthetic/gps_events.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = gps_events.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```

Join `chat_messages.delivery_id` to `deliveries.delivery_id` (one-to-one):

```python
chat_messages = pd.read_csv("data/synthetic/chat_messages.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = chat_messages.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```

Join `delivery_features.delivery_id` to `deliveries.delivery_id` (one-to-one):

```python
delivery_features = pd.read_csv("data/synthetic/delivery_features.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = delivery_features.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```
