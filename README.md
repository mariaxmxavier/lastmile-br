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

## Development and licensing

Original project code is licensed under the MIT License in [`LICENSE`](LICENSE).
Prefer established open-source libraries when a concrete need arises; do not add
dependencies speculatively. Record every third-party library, model, asset, or
dataset and its license, source, and required attribution in
[`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md). Review license terms before
including or distributing third-party material.

The service directories are architectural placeholders; no application
dependencies or runtime commands are defined yet.
