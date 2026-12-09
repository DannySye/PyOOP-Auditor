# PyOOP-Auditor

### Static Architecture Governance and the Problem of Structural Decay

**Author:** Mwiine Daniel  
**Course:** CSC8101: Object-Oriented Programming  
**Registration Number:** S26M25/001  
**Access Number:** B41130  
**Repository:** [https://github.com/DannySye/PyOOP-Auditor](https://github.com/DannySye/PyOOP-Auditor)

---

## 1. Introduction

Maintaining architectural integrity across a growing codebase is seldom simple. **PyOOP-Auditor** addresses how software development teams and academic evaluators can enforce rigorous Object-Oriented Programming (OOP) standards in Python projects where rapid iteration frequently leads to structural decay.

PyOOP-Auditor evaluates Python source code systematically at the Abstract Syntax Tree (`ast`) level—providing an interactive static analysis CLI and architecture visualization dashboard that quantifies OOP adherence, maps class hierarchies, and guides refactoring **without ever executing untrusted code**.

---

## 2. Problem Identification

### 2.1 The Limits of Conventional Linters

Modern Python development relies heavily on automated static analysis, yet standard inspection tools address only part of the software quality problem:

- **Formatting & Syntax Linters** (`Flake8`, `Pylint`, `Black`) focus on surface-level formatting errors, unused imports, and PEP-8 style rules rather than object-oriented architecture.
- **Basic Complexity Scanners** count lines of code or branching depth while leaving structural relationships between classes unexamined.

Neither approach answers the deeper architectural question: whether a codebase genuinely honours **encapsulation, inheritance, polymorphism, and abstraction**—and whether its underlying object model will hold up as the system scales.

### 2.2 The Case for an AST-Driven OOP Auditor

PyOOP-Auditor bridges this gap around three foundational premises:

1. **Static Structural Extraction:** Architectural design quality can be extracted deterministically from Python's built-in Abstract Syntax Tree (`ast`).
2. **Quantified OOP Governance:** Core OOP pillars can be formalized into measurable, weighted evaluation rules.
3. **Visual Diagnostics:** Mapping class hierarchies alongside actionable findings turns abstract design theory into concrete engineering decisions.

---

## 3. OOP Architecture & Design Principles

Merging the modular design and algorithmic principles of **CSC8101** with practical Python engineering from the **Cisco NetAcad** curriculum, PyOOP-Auditor is strictly object-oriented in both the problem it solves and the architecture it employs. Rather than relying on procedural scripts, every source directory, syntax node, evaluation rule, and audit report is modeled as an independent object with bounded responsibilities.

### Alignment with the Four Pillars of OOP

| OOP Pillar | Implementation in PyOOP-Auditor |
| :--- | :--- |
| **Abstraction** | Enforced via Python's `abc` module (`BaseIngestor` for source retrieval and `BaseAuditRule` for metric evaluation), establishing strict method contracts while hiding low-level traversal details. |
| **Inheritance** | Concrete auditors (`EncapsulationAuditor`, `InheritanceDepthAuditor`, `PolymorphismAuditor`, `DocstringAuditor`, `ExceptionHandlingAuditor`) inherit shared `normalize_score()`, `estimate_impact()`, `create_insight()`, and `create_finding()` utilities from `BaseAuditRule`. `LocalDirectoryIngestor` extends `BaseIngestor`, and all domain errors inherit from `PyOOPAuditorError`. |
| **Polymorphism** | `AuditEngine.evaluate()` iterates uniformly over any collection of `BaseAuditRule` objects and invokes `.evaluate(project)` polymorphically across structurally distinct heuristics. |
| **Encapsulation** | Domain models (`CodebaseProject`, `AuditScore`, `RuleResult`, `RuleFinding`, `CodebaseInsight`, and AST metadata classes) guard internal state via private `_` attributes, immutable tuple views, and validated `@property` getters/setters raising `InvalidScoreError` on out-of-bounds mutations (including `estimated_impact >= 0.0` and capped `potential_score_gain`). |

### Weighted Evaluation Pillars

| Pillar / Rule Class | Weight | Static AST Heuristics |
| :--- | :---: | :--- |
| **Encapsulation** (`EncapsulationAuditor`) | 25% | Inspects `self.*` instance attributes; rewards `_protected` / `__private` state backed by `@property` accessors and penalizes exposed public mutable state. |
| **Polymorphism** (`PolymorphismAuditor`) | 25% | Detects `ABC` / `@abstractmethod` contracts, flags unimplemented abstract methods in concrete subclasses, and checks Liskov-compatible override signatures. |
| **Inheritance** (`InheritanceDepthAuditor`) | 20% | Constructs a cross-module inheritance graph; flags cycles, deep inheritance chains (`depth > 3`), and complex non-ABC concrete multiple inheritance. |
| **Docstrings** (`DocstringAuditor`) | 15% | Computes documentation coverage across parsed modules, classes, and public methods/functions. |
| **Exception Handling** (`ExceptionHandlingAuditor`) | 15% | Inspects `ast.ExceptHandler` nodes; penalizes bare `except:` clauses, silently swallowed exceptions (`pass`/`...`), and un-reraised broad handlers. |

---

## 4. Project Scope, Capabilities & Security Boundary

### Core Functional Capabilities

1. **Local Directory Ingestion (`LocalDirectoryIngestor`)**: Recursively discovers `.py` files while pruning `.git`, `__pycache__`, `venv`, `.venv`, `env`, `node_modules`, `build`, and `dist`.
2. **Static AST Parsing (`ASTCodebaseVisitor` & `parse_project`)**: Traverses module ASTs to extract classes, bases, decorators, parameter signatures, attribute visibilities, docstrings, and `try/except` blocks. Broken syntax or encoding issues are caught per file as non-fatal `ModuleParseError` warnings so auditing continues uninterrupted.
3. **Weighted Scoring, Health Insights & Refactoring Wins (`AuditEngine`)**: Aggregates rule results into a validated `0–100` `AuditScore` (with letter grade `A`–`F`), synthesizes executive **"What's Good"** (`strengths`) vs. **"What's Bad"** (`weaknesses`) insights, ranks the **Top 5 Refactoring Wins** (`top_wins` and capped `potential_score_gain`), and attaches 100% static, offline **AST-generated Before / After refactoring snippets** to every finding.
4. **Interactive Architecture Dashboard (`FastAPI` + `Cytoscape.js` + `Chart.js` + `Mermaid.js`, 100% Offline)**: Tabbed workspace (**Overview**, **Architecture**, **Findings**) backed by locally vendored JavaScript libraries (zero external CDN requests). Includes an animated SVG score gauge, tone-coded pillar cards & bar/radar views, **Top Refactoring Wins** with **Jump to Fix**, 2-column **Codebase Health Summary**, an interactive `Cytoscape.js + dagre` class hierarchy explorer (package grouping, UML edges, search/filters, lineage focus mode, and a **Class Inspector** side panel) alongside a pan/zoom Mermaid UML fallback, sortable/groupable diagnostics with syntax-highlighted **Before / After** drawers, and one-click report exports (**JSON**, **Markdown**, **PNG**, **Mermaid**).

### Static-Only Security Boundary

To ensure deterministic execution and eliminate the security risks of running untrusted third-party code, **PyOOP-Auditor strictly prohibits `import`, `eval()`, or `exec()` on target codebases**. All inspection uses `ast.parse()` exclusively; dynamic runtime profiling and runtime duck-typing analysis are intentionally out of scope.

---

## 5. Repository Structure

```text
PyOOP-Auditor/
├── .gitignore                      # Ignores .venv/, node_modules/, caches; keeps output.css tracked
├── Makefile                        # install, vendor, build-css, check-css, test, self-audit, run targets
├── README.md
├── pyproject.toml                  # Python 3.11+ package & CLI entry point definition
├── package.json                    # Local Tailwind CSS v3.4 & offline JS vendoring scripts
├── scripts/
│   └── vendor.mjs                  # Copies Chart.js, Mermaid, Cytoscape, and Dagre bundles locally
├── tailwind.config.js
├── assets/
│   └── css/
│       └── input.css               # Tailwind directives & custom base components
├── src/
│   └── pyoop_auditor/
│       ├── __init__.py
│       ├── cli.py                  # CLI entry point (`audit` and `serve` commands)
│       ├── exceptions.py           # PyOOPAuditorError custom exception hierarchy
│       ├── engine.py               # AuditEngine polymorphic orchestrator
│       ├── models/
│       │   ├── __init__.py
│       │   ├── metadata.py         # AttributeMetadata, MethodMetadata, ClassMetadata, ParsedModule
│       │   ├── project.py          # CodebaseProject (private state + validated properties)
│       │   └── score.py            # CodebaseInsight, RuleFinding, RuleResult, AuditScore (0–100 validation)
│       ├── ingestion/
│       │   ├── __init__.py
│       │   ├── base.py             # BaseIngestor (ABC)
│       │   └── local.py            # LocalDirectoryIngestor
│       ├── parser/
│       │   ├── __init__.py
│       │   └── visitor.py          # ASTCodebaseVisitor & parse_project
│       ├── rules/
│       │   ├── __init__.py
│       │   ├── base.py             # BaseAuditRule (ABC)
│       │   ├── encapsulation.py    # EncapsulationAuditor
│       │   ├── inheritance.py      # InheritanceDepthAuditor
│       │   ├── polymorphism.py     # PolymorphismAuditor
│       │   ├── docstring.py        # DocstringAuditor
│       │   └── exceptions_rule.py  # ExceptionHandlingAuditor
│       ├── reporting/
│       │   ├── __init__.py
│       │   └── graph_builder.py    # Mermaid classDiagram & JSON graph builder
│       └── web/
│           ├── __init__.py
│           ├── app.py              # FastAPI server & REST endpoints
│           ├── static/
│           │   ├── css/output.css  # Precompiled local Tailwind CSS bundle (tracked in Git)
│           │   ├── js/
│           │   │   ├── class_graph.js  # Interactive Cytoscape.js + dagre class explorer & inspector
│           │   │   └── dashboard.js    # Tabs, score gauge, pillar charts, wins & Findings v2
│           │   └── vendor/         # Locally vendored Chart.js, Mermaid, Cytoscape & Dagre (zero-CDN)
│           └── templates/
│               ├── base.html
│               └── dashboard.html
└── tests/
    ├── fixtures/
    │   ├── clean_oop/              # Exemplary ABC hierarchy & encapsulated state
    │   ├── anti_pattern/           # God class, deep inheritance, bare excepts, missing docstrings
    │   └── broken_syntax/          # Valid module + intentionally malformed Python file
    ├── test_css_freshness.py       # Guard ensuring compiled output.css matches UI classes
    ├── test_models.py
    ├── test_ingestion_parser.py
    ├── test_rules_engine.py
    └── test_web.py
```

---

## 6. Installation & Usage

### Python-Only Quickstart (Zero-CDN Web UI Included)

Because the compiled Tailwind stylesheet (`src/pyoop_auditor/web/static/css/output.css`) is tracked in Git, anyone cloning the repository needs **only Python 3.11+**:

```bash
git clone https://github.com/DannySye/PyOOP-Auditor.git
cd PyOOP-Auditor

python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

### CLI Usage

```bash
# Audit any local Python project (formatted terminal report)
.venv/bin/pyoop-auditor audit /path/to/python/project

# Emit full JSON report to stdout or a file
.venv/bin/pyoop-auditor audit src/pyoop_auditor --json --output audit-report.json

# Launch the interactive FastAPI web dashboard at http://127.0.0.1:8000
.venv/bin/pyoop-auditor serve
```

### Web Dashboard & REST Endpoints

- `GET /`: Interactive dashboard with directory selector, **Self-Audit This App** demo button, Chart.js radar/bar view, **What's Good / What's Bad** health summary, **Top Refactoring Wins** banner, Mermaid.js class diagram, and filterable diagnostics table with expandable **Before / After** code drawers.
- `POST /api/audit`: Accepts `{"project_path": "<local_path>"}` and returns the complete JSON audit report (scores, `strengths`, `weaknesses`, `top_wins`, `potential_score_gain`, findings with `estimated_impact` and `before_snippet`/`after_snippet`, parse warnings, Mermaid diagram, and JSON graph).
- `GET /api/self-audit`: Runs PyOOP-Auditor against its own `src/pyoop_auditor` package.

### Frontend CSS & Asset Vendoring (Optional)

If you modify templates or dashboard JavaScript and want to refresh vendored browser libraries or rebuild the local Tailwind CSS bundle:

```bash
npm install
npm run vendor       # Copy Chart.js, Mermaid, Cytoscape & Dagre into web/static/vendor/
npm run build:css    # Minified build -> src/pyoop_auditor/web/static/css/output.css
npm run watch:css    # Watch mode during UI development
```

### Makefile Shortcuts

```bash
make install      # Create .venv, install Python package + dev deps, install npm deps
make vendor       # Refresh locally vendored JS bundles under static/vendor/
make build-css    # Compile minified Tailwind CSS bundle
make check-css    # Rebuild CSS and verify output.css has no uncommitted drift
make test         # Run pytest -v
make self-audit   # Run CLI audit on src/pyoop_auditor
make run          # Start Uvicorn server with auto-reload
```

---

## 7. Testing & Self-Audit Verification

Run the automated test suite covering domain model validation (including `CodebaseInsight` and `estimated_impact`), directory ingestion, broken-syntax resilience, rule heuristics, `strengths`/`weaknesses`, ranked `top_wins`, AST-generated Before/After snippets, Mermaid graph generation, and FastAPI endpoints:

```bash
.venv/bin/pytest -v
```

### Self-Audit Benchmark

PyOOP-Auditor is designed to pass its own architectural governance audit. Running `.venv/bin/pyoop-auditor audit src/pyoop_auditor` verifies all 26 source modules and 31 classes:

- **Overall Score:** `100.00 / 100.00` (**Grade A**)
- **Encapsulation (25%):** `100.00 / 100` (0 findings)
- **Polymorphism (25%):** `100.00 / 100` (0 findings)
- **Inheritance (20%):** `100.00 / 100` (0 findings)
- **Docstrings (15%):** `100.00 / 100` (0 findings)
- **Exception Handling (15%):** `100.00 / 100` (0 findings)
- **Automated Tests:** Covers `tests/test_models.py`, `tests/test_ingestion_parser.py`, `tests/test_rules_engine.py`, and `tests/test_web.py` (including `CodebaseInsight`, `estimated_impact`, `strengths`/`weaknesses`, ranked `top_wins`, and Before/After snippet assertions).

---

## 8. Contemporary Significance

Automated architectural governance has practical significance beyond academic assessment, particularly within Uganda's expanding technology ecosystem. Across local software teams, university computing departments, and cloud engineering environments, tight delivery schedules frequently pressure developers to trade clean modular design for short-term functionality. By offering a transparent, deterministic way to measure OOP adherence early in the development lifecycle, PyOOP-Auditor helps teams counter technical debt while demonstrating principle-driven object-oriented software engineering in Python.

---

## 9. AI Usage Disclosure

### Runtime Behaviour (Zero AI / 100% Deterministic)

PyOOP-Auditor performs **no runtime AI, LLM, or external API calls**. All source ingestion, AST traversal (`ast.parse()`), OOP scoring heuristics, Codebase Health Summaries ("What's Good" / "What's Bad"), Top Refactoring Wins ranking, Mermaid diagram generation, and Before/After refactoring snippets execute deterministically and offline in pure Python.

### Development-Time AI Assistance

During the software engineering and documentation lifecycle of this project, an AI coding assistant (**Antigravity / Gemini**) was used under the author's supervision in the following areas:

- **Repository & Tooling Scaffolding:** Generating `pyproject.toml`, `Makefile`, the local Tailwind CSS v3.4 build pipeline (`package.json`, `tailwind.config.js`, `assets/css/input.css`), FastAPI routes, Jinja2 templates, and `dashboard.js` UI interactivity.
- **Core Module Implementation & Iteration:** Drafting the encapsulated domain models (`models/`), `ASTCodebaseVisitor`, the five `BaseAuditRule` auditors, `GraphBuilder`, `AuditEngine`, CLI (`cli.py`), and AST-derived Before/After snippet generators according to the author's architectural specifications.
- **Testing & Synthetic Fixtures:** Creating the `tests/fixtures/` (`clean_oop`, `anti_pattern`, `broken_syntax`) sample codebases and `pytest` unit/integration test suites.
- **Documentation Organization:** Structuring and updating `README.md` to align with the CSC8101 project proposal.

**Claude** (Anthropic) was also used to check the final report against the code and to correct it, including drafting its revised AI disclosure and added significance paragraph, and to update this README.

### Author Ownership & Verification

The underlying problem statement, CSC8101 project proposal, architectural constraints, OOP design decisions, feature requirements, and final verification remain directed and owned by the author (**Mwiine Daniel**, `S26M25/001`).
