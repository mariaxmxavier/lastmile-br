---
type: Guide
title: Delivery assistant demo API
description: Run the one-route, in-memory FastAPI demo.
resource: /services/assistant/README.md
tags: [assistant, api, demo]
---

# Delivery assistant demo API

This demo exposes one synthetic delivery route. Its prepared evidence lives in
process memory and resets when the server restarts. Run one process with one
worker so route state and its start lock are shared by both endpoints.

## Install and run

From the repository root, install the pinned API requirements and start Uvicorn:

```powershell
python -m pip install -r requirements-assistant.txt
python -m uvicorn services.assistant.entrypoints.api:app --host 127.0.0.1 --port 8000 --workers 1
```

Open `http://127.0.0.1:8000/docs` for the request and response schemas.

## Endpoints

- `POST /demo/route/start` prepares the fixture and returns the Portuguese
  briefing with `replayed: false`. Later calls return the same briefing with
  `replayed: true`; clients can use this flag to avoid adding a duplicate chat
  message.
- `POST /demo/questions` accepts `{"question":"Qual é a cor do portão?"}` and
  returns a `status` and Portuguese `message`. Questions are limited to 2,000
  characters. Starting the route first makes its evidence available.

The default question workflow uses Qwen3-0.6B only when local Transformers and
PyTorch dependencies and model weights are available. It never downloads model
weights; absent weights or inference failures produce the deterministic
Portuguese fallback. See `requirements-assistant.txt` for the optional pinned
model runtime.
