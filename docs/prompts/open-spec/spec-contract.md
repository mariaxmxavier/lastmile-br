# **Project Rules**

## **1. Agent Orchestration**

- MUST use [Superpowers](https://github.com/obra/superpowers?utm_source=chatgpt.com).
- MUST enforce model routing:

| Role                    | Codex | Claude Code | Effort   |
| ----------------------- | ----- | ----------- | -------- |
| Orchestration           | Sol   | Opus        | `low`    |
| Architectural decisions | Sol   | Opus        | `low`    |
| Implementation          | Luna  | Haiku       | `medium` |
| Bug fixes               | Luna  | Haiku       | `medium` |
| Test implementation     | Luna  | Haiku       | `medium` |
| Final review            | Sol   | Opus        | `low`    |

- MUST delegate ALL code modifications to subagents.
- MUST NOT implement code directly from the orchestrator.
- MUST NOT silently substitute models or effort levels.
- MUST NOT use Ruflo or Orca.

### **1.1. Workflow**

Research → Specification → Design → Tasks → Parallel Implementation → Validation → Integration.

- Orchestrator:
  - Research.
  - Decisions.
  - Specification.
  - Task decomposition.
  - Delegation.
  - Integration.
- Subagents:
  - Implementation.
  - Refactoring.
  - Bug fixes.
  - Tests.
  - Review

### **1.2. Parallel Execution**

- MUST maximize independent parallel execution.
  - Independent tasks → parallel.
  - Dependent tasks → sequential.
  - One task → one owner.
  - Explicit file ownership.
  - Isolated worktrees when necessary.
- MUST NOT:
  - Duplicate workers.
  - Duplicate tasks.
  - Modify overlapping files concurrently.
  - Create competing task queues.
  - Use polling loops.

## **2. OpenSpec**

- MUST use [OpenSpec](https://github.com/Fission-AI/OpenSpec?utm_source=chatgpt.com).
- Schema: `spec-driven`.
- Configure:
  - Project context.
  - Artifact rules.
  - Operation instructions.
- Preserve native OpenSpec conventions.
- Specification → Tasks → Apply → Validate → Archive.
- MUST minimize specification overhead.
- MUST NOT implement unspecified requirements.

## **3. Architecture**

### **3.1. Principles**

- Hierarchical Modular Architecture.
- Feature-Based Modularization.
- Clean Architecture.
- Clean Code.
- [Cosmic Python](https://github.com/cosmicpython/book?utm_source=chatgpt.com).

### **3.2. System Boundaries**

- User:
  - Interface.
  - Interactions.
- API:
  - Application services.
  - Business logic.
  - External integrations.
- Database:
  - Persistence.
  - Data access.

\#chatgpt-mermaid-\_r_mc\_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(13, 13, 13);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-\_r_mc\_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_mc\_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_mc\_ .error-icon{fill:rgb(243, 243, 243);}#chatgpt-mermaid-\_r_mc\_ .error-text{fill:rgb(13, 13, 13);stroke:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-\_r_mc\_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-\_r_mc\_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-\_r_mc\_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-\_r_mc\_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-\_r_mc\_ .marker{fill:rgb(143, 143, 143);stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_mc\_ .marker.cross{stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_mc\_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-\_r_mc\_ p{margin:0;}#chatgpt-mermaid-\_r_mc\_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ .cluster-label text{fill:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ .cluster-label span{color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-\_r_mc\_ .label text,#chatgpt-mermaid-\_r_mc\_ span{fill:rgb(13, 13, 13);color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ .node rect,#chatgpt-mermaid-\_r_mc\_ .node circle,#chatgpt-mermaid-\_r_mc\_ .node ellipse,#chatgpt-mermaid-\_r_mc\_ .node polygon,#chatgpt-mermaid-\_r_mc\_ .node path{fill:rgb(222, 234, 251);stroke:rgb(83, 154, 248);stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .rough-node .label text,#chatgpt-mermaid-\_r_mc\_ .node .label text,#chatgpt-mermaid-\_r_mc\_ .image-shape .label,#chatgpt-mermaid-\_r_mc\_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-\_r_mc\_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .rough-node .label,#chatgpt-mermaid-\_r_mc\_ .node .label,#chatgpt-mermaid-\_r_mc\_ .image-shape .label,#chatgpt-mermaid-\_r_mc\_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-\_r_mc\_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-\_r_mc\_ .root .anchor path{fill:rgb(143, 143, 143)!important;stroke-width:0;stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_mc\_ .arrowheadPath{fill:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_mc\_ .edgePath .path{stroke:rgb(143, 143, 143);stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .flowchart-link{stroke:rgb(143, 143, 143);fill:none;}#chatgpt-mermaid-\_r_mc\_ .edgeLabel{background-color:rgb(252, 252, 252);text-align:center;}#chatgpt-mermaid-\_r_mc\_ .edgeLabel p{background-color:rgb(252, 252, 252);}#chatgpt-mermaid-\_r_mc\_ .edgeLabel rect{opacity:0.5;background-color:rgb(252, 252, 252);fill:rgb(252, 252, 252);}#chatgpt-mermaid-\_r_mc\_ .labelBkg{background-color:rgba(252, 252, 252, 0.5);}#chatgpt-mermaid-\_r_mc\_ .cluster rect{fill:rgb(243, 243, 243);stroke:rgba(0, 0, 0, 0.1);stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .cluster text{fill:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ .cluster span{color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(243, 243, 243);border:1px solid rgba(0, 0, 0, 0.1);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-\_r_mc\_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_mc\_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-\_r_mc\_ .icon-shape,#chatgpt-mermaid-\_r_mc\_ .image-shape{background-color:rgb(252, 252, 252);text-align:center;}#chatgpt-mermaid-\_r_mc\_ .icon-shape p,#chatgpt-mermaid-\_r_mc\_ .image-shape p{background-color:rgb(252, 252, 252);padding:2px;}#chatgpt-mermaid-\_r_mc\_ .icon-shape .label rect,#chatgpt-mermaid-\_r_mc\_ .image-shape .label rect{opacity:0.5;background-color:rgb(252, 252, 252);fill:rgb(252, 252, 252);}#chatgpt-mermaid-\_r_mc\_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-\_r_mc\_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-\_r_mc\_ .node .neo-node{stroke:rgb(83, 154, 248);}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node rect,#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].cluster rect,#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-\_r_mc\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-\_r_mc\_-gradient);stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node .neo-line path{stroke:rgb(83, 154, 248);filter:none;}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-\_r_mc\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-\_r_mc\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_mc\_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-\_r_mc\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_mc\_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(0, 79, 153);}#chatgpt-mermaid-\_r_mc\_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(0, 79, 153);}#chatgpt-mermaid-\_r_mc\_ .node tspan[font-weight="normal"],#chatgpt-mermaid-\_r_mc\_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-\_r_mc\_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(245, 250, 255);stroke:rgb(206, 219, 229);stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .node rect,#chatgpt-mermaid-\_r_mc\_ .node circle,#chatgpt-mermaid-\_r_mc\_ .node ellipse,#chatgpt-mermaid-\_r_mc\_ .node polygon,#chatgpt-mermaid-\_r_mc\_ .node path{fill:rgb(229, 243, 255);stroke:rgba(0, 0, 0, 0.1);stroke-width:1px;}#chatgpt-mermaid-\_r_mc\_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-\_r_mc\_ .mermaid-decision .label-container{fill:rgb(245, 250, 255);stroke:rgb(206, 219, 229);stroke-dasharray:2,2;}#chatgpt-mermaid-\_r_mc\_ .edgePaths .flowchart-link{stroke:rgb(143, 143, 143);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-\_r_mc\_ .marker{fill:rgb(143, 143, 143);stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_mc\_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}UserAPIDatabase

### **3.3. Modularization**

- Module → Submodule → Feature → Responsibility.
- Recursive decomposition where necessary.
- High cohesion.
- Low coupling.
- Explicit interfaces.
- Independent business logic.
- Feature ownership.
- No circular dependencies.

### **3.4. Cosmic Python**

- Domain model.
- Service layer.
- Repository pattern.
- Ports and adapters.
- Composition root.
- Dependency inversion.
- Unit of Work, when necessary.
- Domain events, when necessary.
- Dependency direction:
  - Infrastructure → Application → Domain.
- MUST NOT introduce patterns without concrete requirements.

## **4. Clean Code**

- MUST write minimum necessary code.
- MUST follow:
  - KISS.
  - YAGNI.
  - DRY.
  - SOLID, where applicable.
  - Single Responsibility Principle.
- MUST prefer:
  - Existing implementations.
  - Standard libraries.
  - Established dependencies.
  - Explicit naming.
  - Small, cohesive functions.
  - Composition over inheritance.
  - Functions over unnecessary classes.
- MUST NOT introduce:
  - Premature abstractions.
  - Premature optimization.
  - Redundant wrappers.
  - Dead code.
  - God classes.
  - Monolithic files.
  - Speculative functionality.
  - Unnecessary dependencies.

## **5. Agent Infrastructure**


### **5.2. RTK**

- MUST use [RTK — Rust Token Killer](https://github.com/rtk-ai/rtk?utm_source=chatgpt.com).
- Apply to supported CLI operations:
  - Git.
  - File reading.
  - File searching.
  - Build commands.
  - Test commands.
  - Dependency management.
- MUST minimize terminal output.
- MUST preserve relevant errors and execution evidence.
- MUST use unfiltered output when necessary for correctness.
- MUST NOT truncate critical information.



## **6. Documentation**

### **6.1. Writing Style**

- MUST use [Caveman](https://github.com/JuliusBrussee/caveman?utm_source=chatgpt.com).
- MUST activate for orchestrators and subagents.
- MUST use:
  - Topics.
  - Nested subtopics.
  - Short statements.
  - Checklists.
  - Symbols and arrows.
  - Directory trees.
- MUST preserve technical precision.
- MUST NOT use:
  - Long paragraphs.
  - Repeated context.
  - Verbose reports.
  - Decorative formatting.
  - Redundant documentation.

### **6.2. File Documentation**

- MUST respect applicable `okf-docs` requirements.
- Document only:
  - Responsibility.
  - Inputs.
  - Outputs.
  - Dependencies.
  - Invariants.
- MUST NOT duplicate source code.

### **6.3. Python**

- Google-style docstrings.
- Black formatting.
- Type hints where appropriate.
- Short comments.
- Explicit naming.
- Minimum necessary code.
- Explain decisions, not obvious implementation details.

## **7. Diagrams**

- MUST use `mermaid-graph` skill.
- MUST use `.mmd` files.
- Required:
  - `architecture.mmd`: general architecture.
  - `feature.mmd`: major feature architecture.
- MUST validate using existing Mermaid hooks.

### **7.1. Visual Rules**

- Simple.
- Direct.
- Geometric.
- Rectangular components.
- Straight or orthogonal connections.
- Short labels.
- Explicit flow direction.
- Minimum nodes.
- No decorative elements.
- No unnecessary colors.

### **7.2. Example**

\#chatgpt-mermaid-\_r_ml\_{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;fill:rgb(13, 13, 13);}@keyframes edge-animation-frame{from{stroke-dashoffset:0;}}@keyframes dash{to{stroke-dashoffset:0;}}#chatgpt-mermaid-\_r_ml\_ .edge-animation-slow{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 50s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_ml\_ .edge-animation-fast{stroke-dasharray:9,5!important;stroke-dashoffset:900;animation:dash 20s linear infinite;stroke-linecap:round;}#chatgpt-mermaid-\_r_ml\_ .error-icon{fill:rgb(243, 243, 243);}#chatgpt-mermaid-\_r_ml\_ .error-text{fill:rgb(13, 13, 13);stroke:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ .edge-thickness-normal{stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .edge-thickness-thick{stroke-width:3.5px;}#chatgpt-mermaid-\_r_ml\_ .edge-pattern-solid{stroke-dasharray:0;}#chatgpt-mermaid-\_r_ml\_ .edge-thickness-invisible{stroke-width:0;fill:none;}#chatgpt-mermaid-\_r_ml\_ .edge-pattern-dashed{stroke-dasharray:3;}#chatgpt-mermaid-\_r_ml\_ .edge-pattern-dotted{stroke-dasharray:2;}#chatgpt-mermaid-\_r_ml\_ .marker{fill:rgb(143, 143, 143);stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_ml\_ .marker.cross{stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_ml\_ svg{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:16px;}#chatgpt-mermaid-\_r_ml\_ p{margin:0;}#chatgpt-mermaid-\_r_ml\_ .label{font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ .cluster-label text{fill:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ .cluster-label span{color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ .cluster-label span p{background-color:transparent;}#chatgpt-mermaid-\_r_ml\_ .label text,#chatgpt-mermaid-\_r_ml\_ span{fill:rgb(13, 13, 13);color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ .node rect,#chatgpt-mermaid-\_r_ml\_ .node circle,#chatgpt-mermaid-\_r_ml\_ .node ellipse,#chatgpt-mermaid-\_r_ml\_ .node polygon,#chatgpt-mermaid-\_r_ml\_ .node path{fill:rgb(222, 234, 251);stroke:rgb(83, 154, 248);stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .rough-node .label text,#chatgpt-mermaid-\_r_ml\_ .node .label text,#chatgpt-mermaid-\_r_ml\_ .image-shape .label,#chatgpt-mermaid-\_r_ml\_ .icon-shape .label{text-anchor:middle;}#chatgpt-mermaid-\_r_ml\_ .node .katex path{fill:#000;stroke:#000;stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .rough-node .label,#chatgpt-mermaid-\_r_ml\_ .node .label,#chatgpt-mermaid-\_r_ml\_ .image-shape .label,#chatgpt-mermaid-\_r_ml\_ .icon-shape .label{text-align:center;}#chatgpt-mermaid-\_r_ml\_ .node.clickable{cursor:pointer;}#chatgpt-mermaid-\_r_ml\_ .root .anchor path{fill:rgb(143, 143, 143)!important;stroke-width:0;stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_ml\_ .arrowheadPath{fill:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_ml\_ .edgePath .path{stroke:rgb(143, 143, 143);stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .flowchart-link{stroke:rgb(143, 143, 143);fill:none;}#chatgpt-mermaid-\_r_ml\_ .edgeLabel{background-color:rgb(252, 252, 252);text-align:center;}#chatgpt-mermaid-\_r_ml\_ .edgeLabel p{background-color:rgb(252, 252, 252);}#chatgpt-mermaid-\_r_ml\_ .edgeLabel rect{opacity:0.5;background-color:rgb(252, 252, 252);fill:rgb(252, 252, 252);}#chatgpt-mermaid-\_r_ml\_ .labelBkg{background-color:rgba(252, 252, 252, 0.5);}#chatgpt-mermaid-\_r_ml\_ .cluster rect{fill:rgb(243, 243, 243);stroke:rgba(0, 0, 0, 0.1);stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .cluster text{fill:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ .cluster span{color:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ div.mermaidTooltip{position:absolute;text-align:center;max-width:200px;padding:2px;font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";font-size:12px;background:rgb(243, 243, 243);border:1px solid rgba(0, 0, 0, 0.1);border-radius:2px;pointer-events:none;z-index:100;}#chatgpt-mermaid-\_r_ml\_ .flowchartTitleText{text-anchor:middle;font-size:18px;fill:rgb(13, 13, 13);}#chatgpt-mermaid-\_r_ml\_ rect.text{fill:none;stroke-width:0;}#chatgpt-mermaid-\_r_ml\_ .icon-shape,#chatgpt-mermaid-\_r_ml\_ .image-shape{background-color:rgb(252, 252, 252);text-align:center;}#chatgpt-mermaid-\_r_ml\_ .icon-shape p,#chatgpt-mermaid-\_r_ml\_ .image-shape p{background-color:rgb(252, 252, 252);padding:2px;}#chatgpt-mermaid-\_r_ml\_ .icon-shape .label rect,#chatgpt-mermaid-\_r_ml\_ .image-shape .label rect{opacity:0.5;background-color:rgb(252, 252, 252);fill:rgb(252, 252, 252);}#chatgpt-mermaid-\_r_ml\_ .label-icon{display:inline-block;height:1em;overflow:visible;vertical-align:-0.125em;}#chatgpt-mermaid-\_r_ml\_ .node .label-icon path{fill:currentColor;stroke:revert;stroke-width:revert;}#chatgpt-mermaid-\_r_ml\_ .node .neo-node{stroke:rgb(83, 154, 248);}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node rect,#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].cluster rect,#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node polygon{stroke:url(#chatgpt-mermaid-\_r_ml\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].swimlane.cluster rect{filter:none;}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node path{stroke:url(#chatgpt-mermaid-\_r_ml\_-gradient);stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node .outer-path{filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node .neo-line path{stroke:rgb(83, 154, 248);filter:none;}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node circle{stroke:url(#chatgpt-mermaid-\_r_ml\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].node circle .state-start{fill:#000000;}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].icon-shape .icon{fill:url(#chatgpt-mermaid-\_r_ml\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_ml\_ [data-look="neo"].icon-shape .icon-neo path{stroke:url(#chatgpt-mermaid-\_r_ml\_-gradient);filter:drop-shadow( 1px 2px 2px rgba(185,185,185,1));}#chatgpt-mermaid-\_r_ml\_ .node text{font-size:14px;font-weight:600;letter-spacing:normal;fill:rgb(0, 79, 153);}#chatgpt-mermaid-\_r_ml\_ .edgeLabels text{font-size:13px;font-weight:600;letter-spacing:-0.08px;fill:rgb(0, 79, 153);}#chatgpt-mermaid-\_r_ml\_ .node tspan[font-weight="normal"],#chatgpt-mermaid-\_r_ml\_ .edgeLabels tspan[font-weight="normal"]{font-weight:600;}#chatgpt-mermaid-\_r_ml\_ .edgeLabel .label rect{opacity:1;rx:13px;ry:13px;fill:rgb(245, 250, 255);stroke:rgb(206, 219, 229);stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .node rect,#chatgpt-mermaid-\_r_ml\_ .node circle,#chatgpt-mermaid-\_r_ml\_ .node ellipse,#chatgpt-mermaid-\_r_ml\_ .node polygon,#chatgpt-mermaid-\_r_ml\_ .node path{fill:rgb(229, 243, 255);stroke:rgba(0, 0, 0, 0.1);stroke-width:1px;}#chatgpt-mermaid-\_r_ml\_ .node rect{rx:16px;ry:16px;}#chatgpt-mermaid-\_r_ml\_ .mermaid-decision .label-container{fill:rgb(245, 250, 255);stroke:rgb(206, 219, 229);stroke-dasharray:2,2;}#chatgpt-mermaid-\_r_ml\_ .edgePaths .flowchart-link{stroke:rgb(143, 143, 143);stroke-width:1px;stroke-linecap:round;stroke-linejoin:round;}#chatgpt-mermaid-\_r_ml\_ .marker{fill:rgb(143, 143, 143);stroke:rgb(143, 143, 143);}#chatgpt-mermaid-\_r_ml\_ :root{--mermaid-font-family:-apple-system-body,ui-sans-serif,-apple-system,system-ui,"Segoe UI",Helvetica,"Apple Color Emoji",Arial,sans-serif,"Segoe UI Emoji","Segoe UI Symbol";}UserAPIDatabase

## **8. Hierarchical Task Organization**

- MUST maintain canonical OpenSpec `tasks.md`.
- MUST decompose tasks recursively:
  - Task → Folder.
  - Subtask → Subfolder.
  - Each folder → `task.md`.
- MUST reference nested tasks from `tasks.md`.
- MUST NOT duplicate specifications.

### **8.1. Structure**

```
openspec/
├── config.yaml
├── specs/
└── changes/
    └── <change>/
        ├── proposal.md
        ├── design.md
        ├── specs/
        ├── architecture.mmd
        ├── tasks.md
        └── tasks/
            ├── 01-feature/
            │   ├── task.md
            │   ├── feature.mmd
            │   ├── 01-subtask/
            │   │   └── task.md
            │   └── 02-subtask/
            │       └── task.md
            └── 02-feature/
                └── task.md
```

### **8.2.&#x20;**`task.md`

- Objective.
- Dependencies.
- Affected files.
- Input/output contracts.
- Implementation checklist.
- Acceptance criteria.
- Tests:
  - Purpose.
  - Input.
  - Expected output.
  - Execution command.

### **8.3. Execution**

- One task → one owner.
- Independent tasks → parallel.
- Dependent tasks → dependency order.
- Completion → verified acceptance criteria.
- MUST NOT mark incomplete tasks as complete.

## **9. Testing**

- MUST implement minimum necessary tests.
- MUST define tests in the corresponding `task.md` before implementation.
- MUST prioritize:
  - Critical business rules.
  - Interface contracts.
  - Data integrity.
  - Critical execution paths.
  - Regression prevention.
- MUST reuse existing testing infrastructure.
- MUST NOT introduce:
  - Redundant tests.
  - Excessive mocking.
  - Unnecessary fixtures.
  - Arbitrary coverage targets.
  - Trivial implementation tests.
  - Unnecessary testing frameworks.
- Explicit project testing restrictions take precedence.
- MUST NOT claim successful execution without evidence.

## **10. Dependencies and Licensing**

- MUST research existing solutions before custom implementation.
- MUST reuse existing libraries, repositories, skills and tools.
- MUST prefer permissive licenses:
  - MIT.
  - Apache-2.0.
  - BSD.
- MUST verify license compatibility.
- MUST preserve upstream licenses and notices.
- MUST maintain reproducible dependency versions.
- MUST NOT introduce unnecessary dependencies.

## **11. Execution Constraints**

- MUST preserve existing requirements.
- MUST preserve user modifications.
- MUST use repository-defined commands.
- MUST review final diffs.
- MUST NOT:
  - Expose credentials.
  - Reset, clean or overwrite unrelated files.
  - Commit, push, merge or deploy without authorization.
  - Silently change scope.
  - Silently substitute models.
  - Use unsupported model identifiers.
  - Use Ruflo or Orca.