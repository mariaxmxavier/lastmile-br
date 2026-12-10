# payments

- Layer: processed
- File: `data/processed/payments.csv`
- Row count: 400,834
- JSON: [payments.json](payments.json)

Payments made for orders. This is an unchanged copy of the original file.

## Keys and grain

- Grain: One row per payment. An order can have several payments.
- Primary key: `payment_id` (unique: yes)
- Foreign keys:
  - `payment_order_id` -> `orders.payment_order_id`
- Note: payment_order_id repeats: one order can have several payment rows.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `payment_id` | int64 | ORIGINAL |  | 0 | 400,834 | 4,427,917 | 5,540,806 | `4,427,917`, `4,427,918`, `4,427,941` | Payment identifier. Unique. |
| `payment_order_id` | int64 | ORIGINAL |  | 0 | 350,334 | 68,410,055 | 93,139,817 | `68,410,055`, `68,412,721`, `68,413,340` | Order the payment belongs to. Joins to orders.payment_order_id. |
| `payment_amount` | float64 | ORIGINAL | BRL (assumed) | 0 | 20,306 | 0 | 100,000.11 | `118.44`, `394.81`, `206.95` | Payment amount. |
| `payment_fee` | float64 | ORIGINAL | BRL (assumed) | 175 | 2,271 | 0 | 2,000 | `0`, `7.9`, `5.59` | Fee on the payment. |
| `payment_method` | str | ORIGINAL |  | 0 | 15 |  |  | `ONLINE` (312,377), `VOUCHER` (48,570), `DEBIT` (12,347), `MEAL_BENEFIT` (6,687), `STORE_DIRECT_PAYMENT` (6,574) | Payment method from the source, for example ONLINE, VOUCHER or DEBIT. |
| `payment_status` | str | ORIGINAL |  | 0 | 3 |  |  | `PAID` (400,381), `CHARGEBACK` (438), `AWAITING` (15) | Payment status from the source: PAID, CHARGEBACK or AWAITING. |

## Join examples

Join `payments.payment_order_id` to `orders.payment_order_id` (many-to-one):

```python
payments = pd.read_csv("data/processed/payments.csv")
orders = pd.read_csv("data/processed/orders.csv")
joined = payments.merge(orders, left_on="payment_order_id", right_on="payment_order_id", how="left")
```
