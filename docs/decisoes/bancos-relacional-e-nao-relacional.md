---
type: Decision Record
title: Bancos relacional e não relacional da API simulada
description: Quais dados ficam em SQLite (relacional) e quais em TinyDB (documentos), e por quê.
resource: /docs/decisoes/bancos-relacional-e-nao-relacional.md
tags: [backend, banco-de-dados, decisao]
timestamp: 2026-12-10T00:00:00Z
---

# Bancos relacional e não relacional da API simulada

Status: **proposta** (mudança OpenSpec `mock-backend-api`), aguardando revisão.

## Contexto

O frontend do entregador consome 4 contratos OpenAPI (`services/<serviço>/contract/openapi.yaml`). Precisamos de uma API simulada que implemente esses contratos com dados que mudam de verdade: aceitar rota, avançar status, resgatar missão, conversar com o assistente.

O dataset do projeto (`docs/dataset/`) já mostra os dois formatos:

- **Tabelas com chaves e relacionamentos**: `drivers`, `stores`, `orders`, `payments`, `deliveries` (PK/FK no `er_diagram.mmd`).
- **Dados aninhados e em fluxo**: `chat_messages.messages` é uma lista JSON dentro da linha; `gps_events` é uma sequência de eventos por entrega.

## Decisão

Usar **os dois tipos de banco**, cada um para o formato de dado que ele resolve melhor. Sem servidor: tudo roda com um comando.

| Tecnologia | Tipo | Arquivo | Por quê |
|---|---|---|---|
| **SQLite** | Relacional | `data/mock/<serviço>.db` | Já vem no Python; tem chaves primárias e estrangeiras, transações e `JOIN`. |
| **TinyDB** | Não relacional (documentos JSON) | `data/mock/<serviço>_docs.json` | Guarda o documento inteiro (conversa com as mensagens dentro) sem precisar de tabelas extras. Licença MIT. |
| **FastAPI** | API | `services/<serviço>/src/` | Implementa os contratos OpenAPI e valida entrada e saída. |

Cada serviço tem o **próprio banco** (regra do README: um serviço não lê a tabela de outro; fala com ele pela API ou por uma porta da camada de serviço).

## O que vai em cada banco

### Relacional (SQLite): dados com identidade, relacionamento e regra de negócio

| Serviço | Tabela | Chave primária | Chaves estrangeiras | Por que relacional |
|---|---|---|---|---|
| users | `drivers` | `driver_id` | — | Entidade central; a mesma do dataset. |
| users | `score_weeks` | (`driver_id`, `week_start`) composta | `driver_id` → drivers | Histórico semanal do Score; consultas por janela de tempo (13 semanas). |
| delivery | `stores` | `store_id` | — | Igual ao dataset. |
| delivery | `routes` | `route_id` | `driver_id` (pode ser nulo) | O status muda (ACCEPTED → DELIVERED); precisa de transação para evitar que dois entregadores peguem a mesma rota (409). |
| delivery | `route_stops` | (`route_id`, `seq`) composta | `route_id` → routes, `store_id` → stores | Ordem das paradas; `JOIN` com lojas. |
| delivery | `earnings` | `earning_id` | `driver_id`, `route_id` (nulo) | Dinheiro: soma por período e por origem (`SUM ... GROUP BY source`). Valores exigem consistência. |
| delivery | `promotions` | `promotion_id` | — | Filtro por validade (`ends_at`). |
| gamification | `missions` | `mission_id` | `driver_id` | Status com regra (só COMPLETED pode ser resgatada). |
| gamification | `badges` | `badge_id` | — | Catálogo fixo. |
| gamification | `driver_badges` | (`driver_id`, `badge_id`) composta | ambas | Relação muitos-para-muitos clássica. |
| gamification | `ranking_points` | (`city`, `month`, `driver_id`) composta | `driver_id` | Ordenação (`ORDER BY points DESC`) e posição; regra dos prêmios. |

### Não relacional (TinyDB): dados aninhados, sem esquema fixo ou só de leitura em bloco

| Serviço | Coleção | Chave | Por que documento |
|---|---|---|---|
| assistant | `conversations` | `conversation_id` | A conversa é lida e gravada inteira; as mensagens ficam dentro (`messages: [...]`), como em `chat_messages.messages` do dataset. Respostas podem ter campos variáveis (respostas rápidas, ações). |
| delivery | `gps_events` | `event_id` | Fluxo de eventos por entrega, só inserção e leitura por `delivery_id`; formato pode crescer (velocidade, precisão) sem migração. |
| delivery | `delivery_chats` | `conversation_id` | Mesmo formato aninhado do dataset (cliente ↔ entregador). |

**Regra prática:** se o dado tem dinheiro, status com regra, relacionamento ou precisa de ordenação/soma → **relacional**. Se é lido e gravado como um bloco, é aninhado ou o formato muda → **documento**.

## Dados de exemplo (seed)

- **5 registros por tabela e por coleção**, com os nomes de coluna do dataset (`docs/dataset/tables/*.md`) quando a tabela existe lá.
- O motorista de demonstração (`driver_id = 133`, nível Ouro) é o "eu" das telas.
- Os arquivos de seed ficam versionados em `services/<serviço>/database/seed/`; os bancos em `data/mock/` são gerados (gitignored) e recriados com `reset`.

## Complexidade

| Operação | SQLite (índice B-tree) | TinyDB |
|---|---|---|
| Buscar pela chave primária | O(log n) | O(1) pelo `doc_id`; O(n) por outro campo |
| `JOIN` por chave estrangeira | O(log n) por linha | — (dados já embutidos) |
| Listar / filtrar | O(n), ou O(log n + k) com índice | O(n) varredura |
| Ranking (ordenar) | O(n log n), ou índice em `points` | — |

Com 5 registros tudo é instantâneo. Se o dataset real for carregado (4.824 entregadores, cerca de 360 mil entregas), o SQLite continua adequado com índices em `driver_id`, `status` e (`city`, `month`); o TinyDB não é indicado para centenas de milhares de documentos (lê o arquivo inteiro) e seria trocado por MongoDB nesse cenário.

## Alternativas consideradas

- **Postgres + MongoDB (docker)**: mais próximo de produção, mas exige subir servidores. Rejeitado para a simulação.
- **Só SQLite com colunas JSON**: um motor só, mas não é de fato não relacional. Rejeitado.
- **Mock dentro do frontend**: mais simples, mas o estado ficaria no navegador e o backend não teria regras reais. Rejeitado pelo usuário.

## Consequências

- O frontend só troca `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` para usar a API.
- O modo fixture do frontend continua para demonstrações sem backend.
- Trocar SQLite → Postgres ou TinyDB → MongoDB afeta só os adaptadores (`adapters/`), não o domínio.
