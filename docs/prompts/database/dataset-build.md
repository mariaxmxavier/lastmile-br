# Task — Brazilian Last-Mile Delivery Dataset

Use **Superpowers** to extend the Brazilian Delivery Center dataset by adapting the ReActV synthetic data generation methodology to Brazilian delivery scenarios.

## 1. Sources

- Dataset: https://www.kaggle.com/datasets/nosbielcs/brazilian-delivery-center
- Data model: https://raw.githubusercontent.com/nosbielcs/verao_usp_2017/master/exploratoria/data_model.png
- Methodology: https://doi.org/10.1145/3795513.3810458

MUST read the complete ReActV paper before implementation, particularly Sections 2 and 3.1.

## 2. Original Datasets

MUST preserve all original CSV files, schemas, records, values and relationships:

- `channels.csv`
- `deliveries.csv`
- `drivers.csv`
- `hubs.csv`
- `orders.csv`
- `payments.csv`
- `stores.csv`

MUST NOT modify any original data.

## 3. Additional Datasets

### `delivery_details.csv`

- `delivery_id` (PK, FK)
- `address`
- `complement`
- `reference`
- `latitude`
- `longitude`
- `delivery_instructions`
- `historical_issues`
- `failure_reason`

### `gps_events.csv`

- `event_id` (PK)
- `delivery_id` (FK)
- `timestamp`
- `latitude`
- `longitude`
- `event_type`

### `chat_messages.csv`

- `message_id` (PK)
- `delivery_id` (FK)
- `timestamp`
- `sender_role`
- `message_text`

## 4. Synthetic Data Generation Methodology

### 4.1. Operational Feature Extraction

Following ReActV, derive:

- Delivery duration.
- Delivery hour.
- GPS offset, where observable.
- Duration anomaly flags.
- Historical delivery patterns.

Adapt these features to the available Brazilian Delivery Center attributes: delivery distance, status, driver modality, store coordinates and order lifecycle timestamps.

### 4.2. Statistical Profiling

Compute empirical profiles:

- Delivery volume.
- Duration percentiles: P25, P50, P75 and P95.
- GPS offset percentiles, when supported.
- Peak delivery hours.
- Distance distributions.
- Delivery status distributions.

MUST use empirical distributions rather than arbitrary thresholds.

MUST NOT assign semantic meanings to anonymized categories without evidence.

### 4.3. Scenario Construction

Follow the ReActV template-based approach:

- Construct category-independent templates.
- Parameterize templates using operational features.
- Generate customer instructions and historical delivery issues consistent with each scenario.
- Use duration-based stratification and random seed `42` for reproducibility.
- Generate synthetic data for all eligible delivery records.

### 4.4. Brazilian GPS Simulation

Extend the original methodology:

- Use store or hub coordinates as geographic anchors.
- Generate synthetic destinations consistent with delivery distances.
- Simulate trajectories according to delivery duration and driver modality.
- Use approximately 20-second GPS intervals.
- Introduce configurable GPS noise and destination offsets.
- Preserve chronological and geographic consistency.

MUST NOT represent simulated GPS data as real observations.

### 4.5. Brazilian Instructions and Dialogue Generation

Generate realistic Brazilian Portuguese content conditioned on each delivery scenario:

- Addresses and complements.
- Reference points.
- Building access instructions.
- Customer delivery preferences.
- Historical delivery issues.
- Failure reasons.
- Direct customer–driver conversations.

Example instructions:

- "Pode jogar por cima do portão."
- "Entrar pela lateral."
- "Deixar na portaria."
- "Casa dos fundos."
- "Não tocar a campainha."

Chat generation is an extension of ReActV.

### 4.6. ReActV Verification

Reuse or adapt the original tool interfaces where applicable:

**Action tools:**

- `identify_entrance`
- `get_access_code`
- `check_restrictions`
- `get_delivery_history`

**Verification tools:**

- `verify_location`
- `verify_timing`
- `confirm_delivery`

Ground these tools in the generated scenario attributes and statistical profiles.

## 5. Implementation Constraints

- MUST reuse existing libraries, repositories, implementations and pretrained models whenever possible.
- MUST research existing solutions before implementing custom functionality.
- MUST prefer established libraries over custom algorithms.
- MUST use simple, modular Python scripts.
- MUST NOT reinvent existing functionality.
- MUST NOT create or execute unit, integration, end-to-end or benchmark tests.
- MUST NOT introduce unnecessary abstractions, dependencies or infrastructure.
- MUST limit verification to lightweight runtime data integrity checks.

Prefer existing tools such as:

| Purpose                   | Library / Tool      |
| ------------------------- | ------------------- |
| Dataset download          | KaggleHub           |
| Data processing           | Polars / Pandas     |
| Statistical profiling     | NumPy / SciPy       |
| Brazilian synthetic data  | Faker (`pt_BR`)     |
| Geographic operations     | GeoPandas / Shapely |
| Road networks and routing | OSMnx / NetworkX    |
| Structured LLM generation | DSPy                |
| Progress indicators       | Rich / tqdm         |
| CSV preservation          | shutil / hashlib    |

Select only the libraries actually required.

## 6. Pipeline

MUST provide a single entry point executing the complete pipeline:

1. Download original datasets.
2. Preserve original CSV files.
3. Inspect schemas and relationships.
4. Extract operational features.
5. Compute statistical profiles.
6. Generate synthetic delivery destinations.
7. Generate GPS trajectories.
8. Generate delivery instructions and historical issues.
9. Generate customer–driver conversations.
10. Perform lightweight consistency checks.
11. Export additional CSV datasets.
12. Generate documentation.

### 6.1. Pipeline Observability

MUST display real-time execution progress using Rich or tqdm.

For each stage, display:

- Current stage and operation.
- Processed and total records.
- Progress percentage.
- Processing rate.
- Elapsed time.
- Errors and skipped records.
- Output file location.

### 6.2. Input → Output Traceability

Every data generation stage MUST display representative examples of:

**Original Data → Premises → Transformation → Generated Data**

For each example, display:

- Original dataset, record ID and source columns.
- Original values used as input.
- Statistical profiles and assumptions applied.
- Generation method, template, library or model used.
- Generated values.
- Data provenance: `ORIGINAL`, `DERIVED` or `SYNTHETIC`.

MUST distinguish observed premises from synthetic assumptions.

MUST use actual source records during execution. The following values are illustrative only.

### 6.3. Example Terminal Output

    [06/12] GENERATING DELIVERY DESTINATIONS

    ORIGINAL DATA
      source: deliveries.csv + orders.csv + stores.csv
      delivery_id: 12345
      distance: 2800 m
      duration: 18 min
      store_coordinates: -23.5505, -46.6333

    PREMISES
      origin: original store coordinates
      target_distance: 2800 m
      driver_modality: motorcycle
      destination_type: simulated residential location
      locale: pt_BR

    TRANSFORMATION
      Geographic sampling + road-network routing

    GENERATED DATA
      latitude: -23.5620
      longitude: -46.6490
      address: Rua Exemplo, 120
      complement: Casa 2, fundos
      provenance: SYNTHETIC

    [07/12] GENERATING GPS EVENTS

    ORIGINAL DATA
      delivery_id: 12345
      distance: 2800 m
      duration: 18 min

    PREMISES
      sampling_interval: 20 s
      average_speed: 9.33 km/h
      trajectory: simulated road network route

    TRANSFORMATION
      Route interpolation + configurable GPS noise

    GENERATED DATA
      14:00:00 | -23.5505 | -46.6333 | DEPARTURE
      14:00:20 | -23.5508 | -46.6337 | IN_TRANSIT
      ...
      14:18:00 | -23.5620 | -46.6490 | ARRIVAL

      generated_events: 55
      provenance: SYNTHETIC

    [08/12] GENERATING DELIVERY INSTRUCTIONS

    ORIGINAL DATA
      delivery_id: 12345
      delivery_status: DELIVERED

    PREMISES
      simulated_destination: residential property
      simulated_access_type: gate
      scenario: successful unattended delivery
      language: pt_BR

    TRANSFORMATION
      ReActV parameterized instruction template

    GENERATED DATA
      delivery_instructions:
        "Casa dos fundos. Pode deixar pelo portão azul."

      historical_issues:
        "Entrada principal confundida com acesso lateral."

      failure_reason: null
      provenance: SYNTHETIC

    [09/12] GENERATING CHAT MESSAGES

    ORIGINAL DATA
      delivery_id: 12345
      delivery_status: DELIVERED

    GENERATED CONTEXT
      complement: Casa 2, fundos
      delivery_instructions: Deixar pelo portão azul.

    PREMISES
      scenario: entrance clarification
      participants: CUSTOMER, DRIVER
      outcome: consistent with original delivery status

    TRANSFORMATION
      Context-conditioned dialogue generation

    GENERATED DATA
      DRIVER: "É o portão azul da lateral?"
      CUSTOMER: "Isso, pode deixar por cima dele."
      DRIVER: "Deixei a encomenda. Obrigado!"

      provenance: SYNTHETIC

### 6.4. Generation Audit

MUST export representative input-to-output examples to `generation_examples.jsonl`, including:

- `delivery_id`
- `stage`
- `source_records`
- `original_values`
- `derived_features`
- `assumptions`
- `generation_method`
- `generated_values`
- `provenance`

MUST include successful, failed, ambiguous and anomalous delivery scenarios where supported.

MUST expose generation premises and data lineage, not merely final results.

MUST limit terminal examples to configurable samples to avoid excessive logging.

## 7. Data Integrity

Perform lightweight runtime checks for:

- Original CSV preservation using SHA-256.
- Primary and foreign key integrity.
- Geographic and temporal consistency.
- Missing and duplicate records.
- Compatibility with original delivery statuses.
- Explicit synthetic data provenance.

MUST NOT create a dedicated testing framework.

## 8. Deliverables

- Seven original CSV datasets, unchanged.
- Three additional synthetic CSV datasets.
- `generation_examples.jsonl`.
- Reproducible Python pipeline with real-time progress.
- Updated entity-relationship diagram.
- Minimal methodology and provenance documentation.
- Dependency file and execution instructions.

Prioritize correctness, simplicity, execution speed, reproducibility, traceability and reuse of existing implementations.

## 9. Agent Workflow and Implementation Rules

MUST use Superpowers to orchestrate the complete workflow.

| Responsibility                                         | Model | Effort |
| ------------------------------------------------------ | ----- | ------ |
| Orchestration, planning, decisions and task delegation | Opus  | Low    |
| All code implementation and modifications              | Haiku | Medium |

### 9.1. Workflow

Research → Plan → Decompose → Parallel Implementation → Integrate → Runtime Integrity Checks → Document

- MUST use Opus on low effort for orchestration and all architectural and implementation decisions.
- MUST always delegate code implementation and modifications to Haiku on medium effort.
- MUST maximize parallel execution of independent tasks while respecting dependencies.
- MUST define task boundaries, inputs, outputs and file ownership before delegation.
- MUST avoid redundant work, conflicting edits and unnecessary agent interactions.
- MUST restrict validation to the lightweight runtime checks defined in Section 7.
- MUST NOT create or execute tests.

### 9.2. Minimal Code

- MUST write the minimum code necessary to satisfy all requirements.
- MUST prioritize simple functions, short modular Python scripts and direct data transformations.
- MUST reuse existing libraries and implementations instead of writing equivalent custom code.
- MUST NOT introduce unnecessary classes, wrappers, interfaces, abstractions, configuration layers or dependencies.
- MUST NOT implement features outside the specified scope.
- MUST preserve correctness, reproducibility, traceability and data integrity while minimizing code and token consumption.
