# delivery_details

- Layer: synthetic
- File: `data/synthetic/delivery_details.csv`
- Row count: 378,843
- JSON: [delivery_details.json](delivery_details.json)

Simulated delivery details: destination coordinates, address, access type and courier instructions. These are simulated, not observations of real customers.

## Keys and grain

- Grain: One row per delivery (1:1 with deliveries).
- Primary key: `delivery_id` (unique: yes)
- Foreign keys:
  - `delivery_id` -> `deliveries.delivery_id`
- Note: All text and destination coordinates are simulated (Faker pt_BR and templates).

## Columns

Provenance labels: ORIGINAL, DERIVED, IMPUTED, SYNTHETIC (defined in [index.md](index.md)). A label such as ORIGINAL|IMPUTED means the column mixes sources; the row-level source column named in the description says which one applies.

| Column | Type | Provenance | Unit | Nulls | Distinct | Min | Max | Top values or examples | Description |
|---|---|---|---|---:|---:|---|---|---|---|
| `delivery_id` | int64 | DERIVED |  | 0 | 378,843 | 2,174,658 | 3,144,739 | `2,174,658`, `2,174,660`, `2,174,661` | Delivery identifier from deliveries. Unique in this table. |
| `address` | str | SYNTHETIC |  | 0 | 378,841 |  |  | `Condomínio Carvalho, 11 - Goiania, SÃO P`, `Rodovia de da Costa, 849 - Conjunto Jard`, `Estrada Davi Lucca Nunes, 1018 - Vila Tr` | Simulated street, number, neighbourhood, city and state (Faker pt_BR). Not a real address. |
| `complement` | str | SYNTHETIC |  | 0 | 2,691 |  |  | `Apto 162 Bloco E`, `Apto 240 Bloco A`, `Casa 57, fundos` | Template text for the unit or block. |
| `reference` | str | SYNTHETIC |  | 0 | 5 |  |  | `Próximo a farmácia` (76,219), `Próximo a padaria da esquina` (76,028), `Próximo a escola municipal` (75,815), `Próximo a posto de gasolina` (75,462), `Próximo a praça principal` (75,319) | Template text for a landmark reference. |
| `latitude` | float64 | SYNTHETIC | degrees (WGS84) | 0 | 251,470 | -30.210224 | -19.877267 | `-23.603114`, `-22.889487`, `-30.097666` | Simulated destination latitude: the point at the ORIGINAL distance from the store, on a random bearing. |
| `longitude` | float64 | SYNTHETIC | degrees (WGS84) | 0 | 285,090 | -51.448532 | -43.00253 | `-46.736374`, `-43.278801`, `-51.282835` | Simulated destination longitude, same method as latitude. |
| `delivery_instructions` | str | SYNTHETIC |  | 0 | 29 |  |  | `Casa dos fundos.`, `Não tocar a campainha, cachorro bravo.`, `Portão lateral branco.` | Template instruction for the courier. |
| `historical_issues` | str | SYNTHETIC |  | 0 | 2,009 |  |  | `Sem ocorrências.`, `Entregas anteriores demoraram acima do n`, `Entregador já parou a 43 m do endereço; ` | Template history text, chosen with the scenario (for example Sem ocorrencias. when there was no issue). |
| `failure_reason` | str | DERIVED |  | 368,866 | 3 |  |  | `Pedido cancelado pela loja` (9,665), `Cliente ausente` (157), `Endereço não localizado` (155) | Template reason chosen from the original delivery_status and order_status. Empty unless the delivery failed. |
| `access_type` | str | SYNTHETIC |  | 0 | 6 |  |  | `GATE` (63,364), `NO_BELL` (63,309), `DOORMAN` (63,260), `RECEPTION` (63,133), `BACK_HOUSE` (62,976) | Random access type: GATE, NO_BELL, DOORMAN, RECEPTION, BACK_HOUSE or SIDE_ENTRANCE. |
| `is_simulated` | bool | SYNTHETIC |  | 0 | 1 |  |  | `1` (378,843) | Always True. Marks the row as simulated. |

## Join examples

Join `delivery_details.delivery_id` to `deliveries.delivery_id` (one-to-one):

```python
delivery_details = pd.read_csv("data/synthetic/delivery_details.csv")
deliveries = pd.read_csv("data/processed/deliveries.csv")
joined = delivery_details.merge(deliveries, left_on="delivery_id", right_on="delivery_id", how="left")
```
