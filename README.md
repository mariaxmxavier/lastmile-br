# LastMile BR

AI-powered courier assistance and gamification for Brazilian last-mile delivery.

## Architecture

The project is organized by delivery domain, with each service owning its own
data and exposing capabilities through an API:

```text
User → Frontend → APIs → Services → Databases
```

```text
lastmile-br/
├── frontend/
├── services/
│   ├── users/
│   ├── delivery/
│   ├── assistant/
│   └── gamification/
├── data/
│   ├── original/
│   └── synthetic/
├── pipelines/
├── docs/
├── LICENSE
├── README.md
└── THIRD_PARTY_LICENSES.md
```

Each service follows the same small, domain-oriented layout:

```text
service/
├── domain/
├── service_layer/
├── adapters/
├── entrypoints/
└── database/
```

- `domain/` contains business rules and domain types, independent of frameworks
  and infrastructure.
- `service_layer/` coordinates use cases and depends on the domain.
- `adapters/` translates between the service and external systems.
- `entrypoints/` exposes the service to callers, such as through an API.
- `database/` owns that service's schema, migrations, and persistence setup.

Dependencies point inward toward the domain. A service accesses only its own
database; other services use its API rather than querying its tables directly.
Keep this boundary explicit without adding infrastructure until an actual
service needs it.

## Run the demo

One command installs what is missing and starts the mock API (`:8000`) and the
courier app (`:3000`) wired together; Ctrl+C stops both:

```bash
python main.py                # API + app
python main.py --no-api       # app only, on contract fixtures
python main.py --api-only     # API only
python main.py --api-port 8100 --app-port 3100  # choose loopback ports
```

Quick tunnels require `cloudflared` on PATH or in its standard Windows MSI
installation directory. The launcher prints the public HTTPS
URL after it responds, and the frontend routes demo API calls through the same URL.
Reset from the public app reseeds the shared demo data for everyone using that run.

O assistente de rota consulta os dados simulados da entrega em andamento.
Pergunte, por exemplo, “Qual é a cor do portão?” ou “Por onde fica a entrada?”.
A seleção de fatos funciona sem baixar um modelo. Com PyTorch, Transformers e o
Qwen3-0.6B já instalados no ambiente do backend, defina
`LASTMILE_ASSISTANT_QWEN=1` para ativar a seleção pelo modelo local.
Cloudflare provisioning 429s are retried twice, after 5 and 15 seconds. If the
tunnel remains unavailable, the launcher keeps the local demo running.

Each launcher run writes a gitignored session folder to `src/output/<session-id>/`.
`events.jsonl` contains allowlisted lifecycle, recovery, and request metadata;
each API request also gets a standalone report under
`requests/<request-id>/request.html`. These files contain no request bodies,
credentials, query strings, or conversation text.

## Mock backend

The simulated backend implements the four courier contracts (`users`,
`delivery`, `assistant`, `gamification`) on SQLite and TinyDB, seeded with five
records per table or collection. The frontend runs on fixtures without it.

Install once, from the repository root:

```bash
python -m venv services/.venv
services/.venv/Scripts/python -m pip install -r services/requirements.txt
```

Run the API on `http://localhost:8000` (the stores reset on every start; set
`LASTMILE_KEEP_DATA=1` to keep them):

```bash
services/.venv/Scripts/python -m uvicorn mock_api.app:app --app-dir services/mock_api/src --port 8000
```

Run the frontend against it by setting `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
(see `frontend/.env.example`). Run the tests with
`services/.venv/Scripts/python -m pytest services -q`. Details are in
[`services/mock_api/README.md`](services/mock_api/README.md).

## Development and licensing

Original project code is licensed under the MIT License in [`LICENSE`](LICENSE).
Prefer established open-source libraries when a concrete need arises; do not add
dependencies speculatively. Record every third-party library, model, asset, or
dataset and its license, source, and required attribution in
[`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md). Review license terms before
including or distributing third-party material.

Each service keeps its code under `services/<name>/src/<name>/` (the `domain`,
`service_layer`, `adapters` and `entrypoints` layers), its contract under
`services/<name>/contract/` and its store definitions and seeds under
`services/<name>/database/`. The Python dependencies are pinned in
`services/requirements.txt`.
