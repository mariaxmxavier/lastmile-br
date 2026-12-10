---
type: Guide
title: Delivery assistant demo verification
description: Run deterministic scenarios and a real local Qwen end-to-end check.
resource: /services/assistant/evaluation/README.md
tags: [assistant, evaluation, demo]
---

# Delivery assistant demo verification

Run the deterministic end-to-end scenarios from the repository root:

```powershell
pytest -q tests/assistant/test_demo_scenarios.py
```

The scenario test uses a deterministic selector to verify that the opening
mentions the doorman, a follow-up retrieves the gate color from prepared route
memory, an unsupported question receives the Portuguese fallback, repeated
starts replay the same briefing, and fixture preparation happens once.

## Real local Qwen3-0.6B end-to-end check

Install the pinned assistant runtime and local inference dependencies, then
cache the public Qwen3-0.6B model once:

```powershell
python -m pip install -r requirements-assistant.txt torch==2.15.0 transformers==5.27.0
hf download Qwen/Qwen3-0.6B
```

Run the route-start and question endpoints with the real local model. This
checks a supported question, an unsupported question, and replay behavior in
one API session:

```powershell
python -X utf8 -c "import json; from fastapi.testclient import TestClient; from services.assistant.adapters.qwen.local_model import QwenLocalModel; from services.assistant.entrypoints.api import create_app; client=TestClient(create_app(model=QwenLocalModel(timeout_seconds=120))); opening=client.post('/demo/route/start').json(); supported=client.post('/demo/questions', json={'question':'Qual é a cor do portão?'}).json(); unsupported=client.post('/demo/questions', json={'question':'Qual é o horário da farmácia?'}).json(); replay=client.post('/demo/route/start').json(); result={'opening':opening,'supported_question':supported,'unsupported_question':unsupported,'replay':replay}; print(json.dumps(result, ensure_ascii=False)); assert 'porteiro' in opening['message'].casefold(); assert 'azul' not in opening['message'].casefold(); assert supported['status']=='answered' and 'azul' in supported['message'].casefold(); assert unsupported['status']=='unknown'; assert replay['message']==opening['message'] and replay['replayed'] is True"
```

### Recorded real run

- Python `3.11.15`, PyTorch `2.15.0+cpu`, Transformers `5.27.0`.
- Model: `Qwen/Qwen3-0.6B`, cached revision `c1899de289a04d12100db370d81485cdf75e47ca`.
- The model selected the supported `gate_color` fact and the API replied `🚪 O portão é *azul*.`.
- The unsupported question used the Portuguese fallback; repeated route start returned the same briefing with `replayed: true`.
- The end-to-end command exited `0`. The deterministic fallback was not counted as model inference for the supported question.
