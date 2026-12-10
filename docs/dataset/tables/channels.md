# channels

- Layer: processed
- File: `data/processed/channels.csv`
- Row count: 40
- JSON: [channels.json](channels.json)

Sales channels of the marketplace. The source channel name is kept in original_channel_name; channel_name and channel_type are constants in this published copy.

## Keys and grain

- Grain: One row per channel.
- Primary key: `channel_id` (unique: yes)
- Referenced by:
  - `orders.channel_id` (many-to-one)
- Note: channel_name is the constant IFOOD APP for every row. The source name is only in original_channel_name.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `channel_id` | int64 | ORIGINAL |  | 0 | 40 | 1 | 49 | `1`, `2`, `3` | Channel identifier from the source channels table. Referenced by orders.channel_id. |
| `channel_name` | str | DERIVED |  | 0 | 1 |  |  | `IFOOD APP` (40) | Constant IFOOD APP for every row. |
| `channel_type` | str | DERIVED |  | 0 | 1 |  |  | `MARKETPLACE` (40) | Constant MARKETPLACE for every row. |
| `original_channel_name` | str | ORIGINAL |  | 0 | 40 |  |  | `OTHER PLACE`, `PHONE PLACE`, `WHATS PLACE` | Channel name as in the source channels.csv (for example OTHER PLACE, PHONE PLACE). |

## Join examples

Join `orders.channel_id` to `channels.channel_id` (many-to-one):

```python
orders = pd.read_csv("data/processed/orders.csv")
channels = pd.read_csv("data/processed/channels.csv")
joined = orders.merge(channels, left_on="channel_id", right_on="channel_id", how="left")
```
