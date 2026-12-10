---
type: Database Collections
title: Assistant document store
description: TinyDB collection of courier help conversations, its key, shape and seed.
resource: /services/assistant/database/collections.md
timestamp: 2026-12-10T00:00:00Z
---

# Assistant document store

The assistant service has no relational tables. Its only store is the TinyDB file `data/mock/assistant_docs.json`, created by `assistant.bootstrap.seed`.

## Collection `conversations`

| Field | Type | Key | Notes |
|---|---|---|---|
| `conversation_id` | string | primary key | `conv_` plus 8 hex characters, for example `conv_7f3a9c21`. |
| `driver_id` | integer | owner | Courier that owns the conversation (`133` in the demo). |
| `created_at` | string | | ISO 8601 with the São Paulo offset (`-03:00`). |
| `messages` | array | | Whole ordered list, stored inside the document. |

Each message has `role` (`courier` or `assistant`), `text`, `at` (ISO 8601), and `quickReplies` (array, assistant messages only). The reply id returned by the API (`msg_0001`, `msg_0002`...) is the count of assistant messages in the conversation, so it is not stored.

Each POST appends two messages (the courier text and the reply) and rewrites the whole document.

## Seed

`database/seed/conversations.json` holds 5 conversations, one per help topic, all for driver `133`. `conv_7f3a9c21` holds one turn (the courier message "Cliente não atende" and its reply `msg_0001`), so the follow-up "Já toquei em Cheguei" returns `msg_0002`, as in the contract examples.
