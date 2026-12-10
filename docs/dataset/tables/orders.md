# orders

- Layer: processed
- File: `data/processed/orders.csv`
- Row count: 368,999
- JSON: [orders.json](orders.json)

Marketplace orders with amounts, creation time, stage timestamps and stage metrics. This is an unchanged copy of the original file.

## Keys and grain

- Grain: One row per order.
- Primary key: `order_id` (unique: yes)
- Foreign keys:
  - `store_id` -> `stores.store_id`
  - `channel_id` -> `channels.channel_id`
- Referenced by:
  - `deliveries.delivery_order_id` (many-to-one)
  - `payments.payment_order_id` (many-to-one)
- Note: The order_metric_* columns are in minutes. This was verified against the order_moment_* timestamps: each metric equals the difference of one timestamp pair, with a median absolute difference of 0.0033 min (about 0.2 s). The matching pair is given in each column description. The pipeline uses order_metric_transit_time as duration_min.
- Note: Timestamp columns are text in M/D/YYYY h:mm:ss AM/PM format. The catalog parses them for min and max.
- Note: Currency is not stated in the repository; amounts are assumed to be BRL.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `order_id` | int64 | ORIGINAL |  | 0 | 368,999 | 68,405,119 | 93,139,817 | `68,405,119`, `68,405,123`, `68,405,206` | Order identifier. Unique. |
| `store_id` | int64 | ORIGINAL |  | 0 | 951 | 3 | 4,679 | `3,512`, `3,401`, `786` | Store that received the order. Joins to stores.store_id. |
| `channel_id` | int64 | ORIGINAL |  | 0 | 39 | 1 | 49 | `5`, `35`, `13` | Channel of the order. Joins to channels.channel_id. |
| `payment_order_id` | int64 | ORIGINAL |  | 0 | 368,999 | 68,405,119 | 93,139,817 | `68,405,119`, `68,405,123`, `68,405,206` | Payment order identifier. Unique in this table. Referenced by payments.payment_order_id. |
| `delivery_order_id` | int64 | ORIGINAL |  | 0 | 368,999 | 68,405,119 | 93,139,817 | `68,405,119`, `68,405,123`, `68,405,206` | Delivery order identifier. Unique in this table. Referenced by deliveries.delivery_order_id, which can repeat. |
| `order_status` | str | ORIGINAL |  | 0 | 2 |  |  | `FINISHED` (352,020), `CANCELED` (16,979) | Order status from the source: FINISHED or CANCELED. |
| `order_amount` | float64 | ORIGINAL | BRL (assumed) | 0 | 17,444 | 0 | 1,788,306.11 | `62.7`, `115.5`, `55.9` | Order amount from the source. |
| `order_delivery_fee` | float64 | ORIGINAL | BRL (assumed) | 0 | 520 | 0 | 990.11 | `0`, `9.9`, `0.01` | Delivery fee charged to the customer. |
| `order_delivery_cost` | float64 | ORIGINAL | BRL (assumed) | 7,205 | 3,155 | 0 | 156 | `0`, `6`, `10.93` | Delivery cost for the marketplace. Empty in some rows. |
| `order_created_hour` | int64 | ORIGINAL | hour | 0 | 24 | 0 | 23 | `0`, `1`, `2` | Hour of creation (0-23), as in the source. |
| `order_created_minute` | int64 | ORIGINAL | minute | 0 | 60 | 0 | 59 | `1`, `4`, `13` | Minute of creation, as in the source. |
| `order_created_day` | int64 | ORIGINAL | day of month | 0 | 31 | 1 | 31 | `1`, `2`, `3` | Day of creation, as in the source. |
| `order_created_month` | int64 | ORIGINAL | month | 0 | 4 | 1 | 4 | `3` (112,223), `4` (108,834), `1` (75,027), `2` (72,915) | Month of creation, as in the source. |
| `order_created_year` | int64 | ORIGINAL | year | 0 | 1 | 2,021 | 2,021 | `2,021` (368,999) | Year of creation, as in the source. |
| `order_moment_created` | datetime | ORIGINAL | datetime | 0 | 340,934 | 2021-01-01T00:01:36 | 2021-04-30T23:59:48 | `2021-01-01T00:01:36`, `2021-01-01T00:04:26`, `2021-01-01T00:13:07` | Time the order was created. Base for the start_ts imputation in delivery_features. |
| `order_moment_accepted` | datetime | ORIGINAL | datetime | 9,461 | 343,900 | 2021-01-01T01:57:00 | 2021-05-03T14:31:20 | `2021-01-01T01:57:00`, `2021-01-01T02:33:00`, `2021-01-01T14:12:17` | Time the store accepted the order. |
| `order_moment_ready` | datetime | ORIGINAL | datetime | 25,106 | 328,458 | 2021-01-01T14:29:28 | 2021-05-05T19:03:50 | `2021-01-02T18:24:06`, `2021-01-01T14:38:15`, `2021-01-01T14:29:28` | Time the order was ready. |
| `order_moment_collected` | datetime | ORIGINAL | datetime | 42,894 | 313,259 | 2021-01-01T14:36:30 | 2021-05-05T15:34:43 | `2021-01-02T18:30:44`, `2021-01-01T14:38:31`, `2021-01-01T14:36:30` | Time the order was collected from the store. |
| `order_moment_in_expedition` | datetime | ORIGINAL | datetime | 67,429 | 290,327 | 2021-01-01T14:39:02 | 2021-05-05T15:36:09 | `2021-01-02T18:31:15`, `2021-01-01T14:39:05`, `2021-01-01T14:39:02` | Time the order entered expedition (dispatch). |
| `order_moment_delivering` | datetime | ORIGINAL | datetime | 25,316 | 328,727 | 2021-01-01T14:42:08 | 2021-05-05T16:20:59 | `2021-01-02T18:35:49`, `2021-01-01T14:49:18`, `2021-01-01T14:42:08` | Time the delivery started. Used as start_ts in delivery_features when present. |
| `order_moment_delivered` | datetime | ORIGINAL | datetime | 349,398 | 19,523 | 2021-01-01T15:56:45 | 2021-05-07T23:03:05 | `2021-01-01T16:22:19`, `2021-01-01T15:56:45`, `2021-01-01T18:01:30` | Time the order was delivered. |
| `order_moment_finished` | datetime | ORIGINAL | datetime | 15,599 | 336,815 | 2021-01-01T14:50:20 | 2021-05-07T23:10:17 | `2021-01-02T18:57:34`, `2021-01-01T16:12:36`, `2021-01-01T15:31:54` | Time the order was finished in the system. |
| `order_metric_collected_time` | float64 | ORIGINAL | minutes | 51,492 | 2,590 | -1.47 | 2,050.4 | `6.63`, `0.27`, `7.03` | Verified: order_moment_collected minus order_moment_ready (median abs diff 0.0033 min; 100% of 317,507 rows within 0.5 min). |
| `order_metric_paused_time` | float64 | ORIGINAL | minutes | 71,405 | 7,653 | -2,728.35 | 11,712.28 | `4.55`, `10.22`, `3.1` | Verified: order_moment_delivering minus order_moment_in_expedition (median abs diff 0.0033 min; 100% of 297,594 rows within 0.5 min). |
| `order_metric_production_time` | float64 | ORIGINAL | minutes | 25,107 | 14,918 | 0 | 85,662.03 | `2,391.25`, `26.07`, `14.62` | Verified: order_moment_ready minus order_moment_created (median abs diff 0.0033 min; 100% of 343,892 rows within 0.5 min). |
| `order_metric_walking_time` | float64 | ORIGINAL | minutes | 74,056 | 3,107 | -1.42 | 2,735.52 | `7.17`, `0.83`, `9.57` | Verified: order_moment_in_expedition minus order_moment_ready (median abs diff 0.0033 min; 100% of 294,943 rows within 0.5 min). |
| `order_metric_expediton_speed_time` | float64 | ORIGINAL | minutes | 34,582 | 13,259 | -0.82 | 11,718.2 | `11.72`, `11.05`, `12.67` | Verified: order_moment_delivering minus order_moment_ready (median abs diff 0.0033 min; 100% of 334,417 rows within 0.5 min). Column name spelled as in the source. |
| `order_metric_transit_time` | float64 | ORIGINAL | minutes | 25,857 | 12,594 | -4.1 | 154,261.1 | `21.75`, `83.3`, `49.78` | Verified: order_moment_delivered minus order_moment_delivering when delivered is present (100% of 18,684 rows); otherwise order_moment_finished minus order_moment_delivering (100% of 324,458 rows). The pipeline uses it as duration_min. |
| `order_metric_cycle_time` | float64 | ORIGINAL | minutes | 15,619 | 27,544 | 0.33 | 154,277.32 | `2,424.72`, `120.42`, `77.05` | Verified: order_moment_delivered minus order_moment_created when delivered is present (100% of 19,601 rows); otherwise order_moment_finished minus order_moment_created (100% of 333,779 rows). |

## Join examples

Join `deliveries.delivery_order_id` to `orders.delivery_order_id` (many-to-one):

```python
deliveries = pd.read_csv("data/processed/deliveries.csv")
orders = pd.read_csv("data/processed/orders.csv")
joined = deliveries.merge(orders, left_on="delivery_order_id", right_on="delivery_order_id", how="left")
```

Join `orders.store_id` to `stores.store_id` (many-to-one):

```python
orders = pd.read_csv("data/processed/orders.csv")
stores = pd.read_csv("data/processed/stores.csv")
joined = orders.merge(stores, left_on="store_id", right_on="store_id", how="left")
```

Join `orders.channel_id` to `channels.channel_id` (many-to-one):

```python
orders = pd.read_csv("data/processed/orders.csv")
channels = pd.read_csv("data/processed/channels.csv")
joined = orders.merge(channels, left_on="channel_id", right_on="channel_id", how="left")
```

Join `payments.payment_order_id` to `orders.payment_order_id` (many-to-one):

```python
payments = pd.read_csv("data/processed/payments.csv")
orders = pd.read_csv("data/processed/orders.csv")
joined = payments.merge(orders, left_on="payment_order_id", right_on="payment_order_id", how="left")
```
