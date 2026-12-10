# chat_messages

- Layer: synthetic
- File: `data/synthetic/chat_messages.csv`
- Row count: 378,843
- JSON: [chat_messages.json](chat_messages.json)

Simulated courier and customer chat for each delivery, in pt_BR from templates. No language model was used. The messages column is a nested JSON list.

## Keys and grain

- Grain: One row per conversation. Each delivery has one conversation (1:1 with deliveries).
- Primary key: `conversation_id` (unique: yes)
- Foreign keys:
  - `delivery_id` -> `deliveries.delivery_id`
- Note: The chat outcome matches the original delivery_status. No chat claims a delivery for a delivery that was not DELIVERED.
- Note: Each conversation has 2 to 4 messages (n_messages), set by the dialogue templates in text_gen.py.

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `conversation_id` | int64 | DERIVED |  | 0 | 378,843 | 1 | 378,843 | `1`, `2`, `3` | Sequence number from 1. Unique. |
| `delivery_id` | int64 | DERIVED |  | 0 | 378,843 | 2,174,658 | 3,144,739 | `2,174,658`, `2,174,660`, `2,174,661` | Delivery the conversation belongs to. Joins to deliveries.delivery_id. Unique in this table. |
| `n_messages` | int64 | DERIVED | count | 0 | 3 | 2 | 4 | `3` (288,318), `4` (86,860), `2` (3,665) | Number of entries in messages. |
| `messages` | str | SYNTHETIC | JSON | 0 | 376,742 |  |  | `[{"message_id": 1, "timestamp": "2021-01`, `[{"message_id": 1, "timestamp": "2021-01`, `[{"message_id": 1, "timestamp": "2021-01` | Nested JSON list of messages. Schema in the nested_json section. |
| `is_simulated` | bool | SYNTHETIC |  | 0 | 1 |  |  | `1` (378,843) | Always True. |

## Nested JSON: `messages`

JSON list of message objects, UTF-8, written with ensure_ascii=False.

- Total messages: 1,219,724
- Messages per row: 2 (3,665 rows), 3 (288,318 rows), 4 (86,860 rows)
- Parse errors: 0
- message_id runs 1..n in every row: yes

| Field | Observed JSON types | Description | Observed values or distinct count |
|---|---|---|---|
| `message_id` | int | Position of the message in the conversation, from 1 to n. |  |
| `timestamp` | str | Local time of the message, ISO 8601 without time zone. |  |
| `sender_role` | str | Who sent the message. | `DRIVER` (754,021), `CUSTOMER` (465,703) |
| `message_text` | str | Message text in Brazilian Portuguese, from templates. | 3,956 distinct texts |

Example element:

```json
[
  {
    "message_id": 1,
    "timestamp": "2021-01-01T14:47:07",
    "sender_role": "DRIVER",
    "message_text": "(text)"
  }
]
```

## Join examples

Join `chat_messages.delivery_id` to `deliveries.delivery_id` (one-to-one):

```python
chat_messages = pd.read_csv("data/synthetic/chat_messages.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = chat_messages.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```
