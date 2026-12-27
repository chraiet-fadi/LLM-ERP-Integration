# NexusERP Intelligence

### LLM Integration into ERP Systems — An Intelligent Business Intelligence and Decision Support Platform

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.69-FF4B4B?logo=streamlit&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.1-D71F00)
![LLM](https://img.shields.io/badge/LLM-OpenAI--compatible-412991)
![Tests](https://img.shields.io/badge/tests-160%20passed-2E7D32)
![Data](https://img.shields.io/badge/dataset-synthetic-6B7280)

An enterprise-grade, Master's-level web application that unifies five ERP departments — **Sales, Inventory, Finance, Human Resources and Procurement** — behind a modern analytics workspace and a natural-language **AI Business Assistant**.

Managers ask questions in plain English ("Which products need restocking?", "What is the company's net profit?"). The assistant maps the question to **validated analytical tools**, retrieves real database records, computes every figure in Python/SQL, and then — when an LLM API key is configured — lets the language model interpret the verified results. When no key is available, the same verified answers are produced by a transparent **offline Demo mode**. The LLM never invents numbers and never executes SQL.

![Executive Dashboard](assets/screenshots/overview.png)

---

## Table of contents

1. [Features](#features)
2. [Screenshots](#screenshots)
3. [Architecture](#architecture)
4. [Quick start](#quick-start)
5. [Demo accounts](#demo-accounts)
6. [LLM configuration](#llm-configuration)
7. [The AI assistant workflow](#the-ai-assistant-workflow)
8. [Dataset](#dataset)
9. [Business rules and KPIs](#business-rules-and-kpis)
10. [Reports and exports](#reports-and-exports)
11. [Testing](#testing)
12. [Security and reliability](#security-and-reliability)
13. [Project structure](#project-structure)
14. [Documentation](#documentation)
15. [Academic deliverables](#academic-deliverables)
16. [Team collaboration](#team-collaboration)
17. [Limitations and honest notes](#limitations-and-honest-notes)

---

## Features

### Five ERP modules with real analytics

| Module | Highlights |
|---|---|
| **Sales** | Revenue, orders, AOV, units, gross profit, 12-month growth, monthly trend, top products, regional and category mix, top customers, searchable transaction register, CSV export |
| **Inventory** | Stock units, valuation at cost/retail, low-stock and out-of-stock alerts, restock recommendations with estimated cost, warehouse/category position, movement history |
| **Finance** | Revenue, COGS, gross profit, operating expenses, net profit and margins, monthly P&L, expense analysis, invoice status, receivables aging, payments and cash ledger |
| **Human Resources** | Headcount, departments, average/median salary, payroll, attendance rate, department comparisons, recruitment pipeline, employee directory |
| **Procurement** | Purchase value, order status, pending deliveries, delayed orders, on-time delivery, lead time, supplier scorecard, supplier scatter plot, purchase-order register |

### AI Business Assistant (core feature)

- Natural-language questions across all five modules and cross-module strategy questions.
- **Intent detection** + **entity extraction** (region, category, product, supplier, department, dates such as "last 6 months", "Q1 2025", "in 2025").
- **24 predefined, validated analytical tools** — no free-form SQL from the model.
- **OpenAI-compatible function calling** (OpenAI, Azure, OpenRouter, Groq, Ollama, … via `OPENAI_BASE_URL`).
- **Verified-data panel** under each answer showing the tables, calculations and source tables.
- **Transparent offline Demo mode** when no API key is set; answers are clearly labelled and assembled from the same verified tool results.
- Automatic fallback to the verified Demo answer if the LLM provider fails.
- Suggested follow-up questions, conversation history (session), export to Markdown.
- Guardrails: the model receives only verified results; unknown tool calls (e.g. `DROP TABLE`) are rejected; all figures come from Python/SQL.

### Intelligence, reporting and administration

- **Recommendation engine** — 12 detectors producing recommendations with *identified issue, supporting data, business impact and suggested action* (restocking, overdue receivables, delayed POs, expense spikes, thin margins, declining products, low-margin products, underperforming suppliers, supplier concentration, excess stock, attendance, long-running recruitment).
- **Executive dashboard** with KPI cards, revenue/profit trend, regional mix, category mix, inventory health, business alerts, top recommendations and recent activity.
- **Reports & Exports** — polished PDF reports per department (title block, KPI table, charts, data tables, recommendations, methodology), executive summary (Markdown), and CSV exports of every analytical table.
- **Data Management** — CSV upload with preview, quality report (missing values, duplicates, outliers, quality score), schema/type/foreign-key validation, duplicate-safe import, database status and integrity checks, one-click regeneration of the sample database.
- **Authentication & roles** — admin / manager / analyst with PBKDF2-hashed passwords and page-level permissions.
- **Data visualisation** — Plotly interactive charts (dashboard) and Matplotlib/Seaborn static charts (PDF reports, notebook).
- **Dataset** — deterministic synthetic ERP database (~125k records) with deliberate business scenarios, plus a small hand-verified validation dataset for tests.

---

## Screenshots

| Login | AI Business Assistant |
|---|---|
| ![Login](assets/screenshots/login.png) | ![AI Assistant](assets/screenshots/assistant.png) |

| Sales Management | Inventory Management |
|---|---|
| ![Sales](assets/screenshots/sales.png) | ![Inventory](assets/screenshots/inventory.png) |

| Financial Management | Human Resources |
|---|---|
| ![Finance](assets/screenshots/finance.png) | ![HR](assets/screenshots/hr.png) |

| Procurement Management | Reports & Exports |
|---|---|
| ![Procurement](assets/screenshots/procurement.png) | ![Reports](assets/screenshots/reports.png) |

| Data Management |
|---|
| ![Data Management](assets/screenshots/data_management.png) |

All screenshots are real captures of the running application (synthetic dataset, seed 42). See [`docs/screenshots.md`](docs/screenshots.md) for the capture procedure.

---

## Architecture

```mermaid
flowchart LR
    U[Manager / Analyst] -->|Browser| UI[Streamlit UI<br/>app.py + dashboard/*]
    UI --> AUTH[Auth & roles<br/>database/security.py]
    UI --> BI[Business Intelligence<br/>src/business_intelligence.py]
    UI --> ASST[AI Assistant<br/>src/llm_assistant.py]
    ASST --> QE[Intent detection<br/>src/query_engine.py]
    QE --> TK[Validated analytics toolkit<br/>24 tools · src/tools*.py]
    ASST -->|verified results + tools| LLM[(OpenAI-compatible LLM<br/>optional)]
    LLM -->|function call / answer| ASST
    TK --> AN[Analytics & KPIs<br/>src/analytics.py]
    BI --> AN
    AN --> Q[Parameterised queries<br/>database/queries.py]
    Q --> DB[(SQLite / PostgreSQL<br/>SQLAlchemy models)]
    BI --> EDA[EDA & charts<br/>src/eda.py]
    BI --> REC[Recommendation engine<br/>src/recommendations.py]
    BI --> RPT[Reports: PDF / CSV / summary<br/>src/report_generator.py]
    DM[Data Management<br/>CSV validation & import] --> DB
```

**Key principle:** the dashboard, the AI assistant tools, the recommendation engine and the report generator all consume the same `BusinessIntelligence` / `src.analytics` functions, so every surface of the application reports identical numbers (asserted in tests).

See [`docs/architecture.md`](docs/architecture.md) for the detailed architecture, request flows, tool registry and database ER diagram.

---

## Quick start

**Prerequisites:** Python 3.10+ (tested on 3.12), pip, Git. No Node.js or external services are required.

```bash
# 1. Clone / enter the project
cd LLM-ERP-Integration

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your environment file (never commit .env)
cp .env.example .env

# 5. (Optional) Build the synthetic ERP database explicitly.
#    The application also does this automatically on first launch (~6 seconds).
python -m database.seed --force

# 6. Launch the application
streamlit run app.py
```

Open **http://localhost:8501** and sign in with a demo account (below).

**Useful commands**

```bash
python -m database.seed --force          # rebuild the full synthetic dataset
python -m database.seed --validation     # tiny validation dataset with known KPIs
python -m database.seed --export         # export key tables to data/processed/*.csv
python -m pytest                         # run the automated test suite
python scripts/capture_screenshots.py    # regenerate documentation screenshots (optional)
```

The database file is created at `data/erp.db` (SQLite by default). If `DATABASE_URL` is not set, the app uses this file and seeds it automatically when it is empty. To reset everything, either delete `data/erp.db` or use **Data Management → Sample data → Regenerate sample database**.

---

## Demo accounts

| Username | Password | Role | Access |
|---|---|---|---|
| `admin` | `admin123` | Administrator | All pages including Data Management |
| `manager` | `manager123` | Business Manager | All pages except Data Management |
| `analyst` | `analyst123` | Business Analyst | Dashboards and AI Assistant only |

The accounts are seeded for academic demonstration; passwords are stored as salted PBKDF2-HMAC-SHA256 hashes. Set `AUTH_ENABLED=false` in `.env` to bypass the login screen for local testing. **Change or remove these demo accounts before any real deployment.**

---

## LLM configuration

The assistant works **without any API key** in Demo mode. To enable LLM interpretation, edit `.env`:

```dotenv
OPENAI_API_KEY=sk-...
# Optional: any OpenAI-compatible endpoint
# OPENAI_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=900
LLM_TIMEOUT=45
# auto = use the LLM when a key is present, otherwise Demo mode
# offline = always use the deterministic Demo mode (no network calls)
LLM_MODE=auto
```

Restart Streamlit after changing `.env`. The sidebar and assistant page show the active mode (`LLM online - model` or `Demo mode - no LLM API key`).

**What changes when a key is configured?**

1. The assistant detects the intent and **pre-runs the matching validated tool** so verified results are available.
2. It sends the question, recent history, the verified results and the tool schemas to the LLM (function calling enabled).
3. The model may request additional tools; each call is executed locally against the database through the validated toolkit and the result is returned to the model.
4. The model writes the final answer **using only the supplied figures**, following strict prompt rules (no invented numbers, no SQL, conditional wording for recommendations, source line).
5. The verified tables and sources remain visible in the "Verified data & calculations" panel.
6. Any API/network error falls back to the verified Demo answer with a visible notice.

No API key is required for evaluation, and no key is stored in the repository.

---

## The AI assistant workflow

```
User question
   ↓
Natural-language understanding (normalisation, date parsing, entity extraction)
   ↓
Intent detection → ERP module + validated tool selection
   ↓
Validated analytics tool (read-only Python + SQLAlchemy queries)
   ↓
Actual database retrieval → KPIs / tables computed by pandas
   ↓
[Optional] LLM contextual interpretation (function calling, verified context)
   ↓
Answer + verified data panel + data sources
   ↓
Recommendations and follow-up questions
```

**Example questions and verified results (synthetic dataset, seed 42)**

| Question | Tool | Verified result (full period) |
|---|---|---|
| What are the total sales? | `sales_summary` | $48,174,579 revenue · 13,673 orders · AOV $3,523 · growth +7.2% vs prior 12 months |
| Which product generates the highest revenue? | `top_products` | ERP Core License — $4,583,964 (9.5% of revenue, 48.7% margin) |
| Compare sales between regions. | `sales_by_region` | Europe $14,560,999 (30.2%) · North America $13,692,695 (28.4%) · Middle East $9,631,285 |
| Show monthly sales growth. | `monthly_sales_trend` | Monthly revenue from $X to $Y with peak month and average margin |
| Which products have low stock? | `low_stock_products` | 6 products below reorder level (4K Monitor 27", A4 Copy Paper (500), Hydraulic Valve, …) |
| Which products are out of stock? | `out_of_stock_products` | 3 products: Noise-Cancelling Headset, Portable SSD 1TB, Shipping Labels Roll |
| What is the total inventory value? | `inventory_summary` | $1,084,478 at cost · 26,815 units · 54 SKUs · 5 warehouses · turnover 6.57x |
| Which products need restocking? | `restock_recommendations` | 9 records (3 critical) · estimated cost $93,081 |
| What is the company's net profit? | `finance_summary` | $3,498,528 net profit · 7.3% net margin on $48,174,579 revenue |
| What are the highest expenses? | `expense_breakdown` | Payroll is the largest category; Professional Services spike $53,188 in 2025-03 |
| Show outstanding payments. | `outstanding_invoices` | $2,014,030 outstanding across 872 invoices; $1,742,473 overdue (799 invoices) |
| How many employees work in each department? | `employees_by_department` | Sales 13 · Operations 10 · Customer Support 8 · Finance 7 · IT 7 · Marketing 6 · HR 5 · Procurement 5 |
| What is the average salary? | `salary_analysis` | $68,574 average · $348,583 monthly payroll · 61 employees |
| Which supplier has the best performance? | `supplier_performance` | CedarCraft Interiors — 87/100 (grade A), 100% on-time, $314,727 spend |
| What are the total procurement costs? | `procurement_summary` | $2,410,794 purchase value · 339 orders · on-time 73.1% |
| Which purchase orders are delayed? | `delayed_purchase_orders` | 2 orders worth $24,051: PO-2026-0057 (120 days), PO-2026-0064 (87 days) |
| What are the biggest business problems? | `business_recommendations` | Prioritised list: restock out-of-stock items, collect overdue invoices, review underperforming suppliers, … |
| Generate an executive summary. | `business_overview` | Cross-module overview with KPIs, alerts and top 3 priorities |

Relative dates ("last 6 months", "this year") are anchored to the latest data date. Growth compares the latest 12 months with the previous 12 months.

---

## Dataset

> **All records are synthetic.** The dataset is generated locally and deterministically by `database/seed.py` (seed 42). It is not copied from Odoo, SAP or any real company.

| Aspect | Value |
|---|---|
| Simulation window | 2023-01-01 → 2026-11-30 (47 months) |
| Total records | 125,222 across 19 tables (~13 MB SQLite) |
| Sales orders / lines | 14,408 orders · 44,786 lines · 13,673 valid invoices |
| Master data | 72 customers · 54 products · 18 suppliers · 5 warehouses · 8 departments · 64 employees |
| Operations | 351 purchase orders · 568 expense entries · 13,093 stock movements · 5,209 attendance records · 26 recruitment campaigns |
| Deliberate scenarios | Out-of-stock/low-stock/overstocked products, overdue invoices, delayed POs, expense spikes, declining and low-margin products, long-running open roles |

- Data dictionary, generation logic and import formats: [`data/README.md`](data/README.md)
- CSV exports: `data/processed/` · import templates: `data/templates/`
- Validation dataset (hand-computed KPIs for tests): `python -m database.seed --validation`

---

## Business rules and KPIs

| KPI | Definition |
|---|---|
| Revenue | Sum of `line_total` on sales order lines **excluding cancelled orders** |
| COGS | Sum of `quantity × product.unit_cost` for valid sales lines |
| Gross profit / margin | Revenue − COGS; gross profit ÷ revenue |
| Operating expenses | Sum of `expenses.amount` in the selected period |
| Net profit / margin | Revenue − COGS − operating expenses; net profit ÷ revenue |
| Growth | Latest 12 months revenue vs previous 12 months (reference date = period end or latest sales date) |
| Average order value | Revenue ÷ distinct valid orders |
| Inventory value | Σ `quantity_on_hand × unit_cost` (current snapshot); retail value at `unit_price` |
| Stock turnover | Latest 12 months COGS ÷ inventory value at cost |
| Low / out of stock | `quantity_on_hand ≤ reorder_level` / `quantity_on_hand ≤ 0` (per product-warehouse) |
| Outstanding receivables | Σ (`amount − paid_amount`) for invoices not fully paid, as of today |
| Overdue | Open invoice with `due_date < today`; days overdue = today − due date |
| On-time delivery | Received purchase orders delivered on or before the expected date ÷ received orders |
| Delayed PO | Purchase order with status `Delayed` (currently late); "late received" counts historical late receipts separately |
| Attendance rate | (Present + Remote) ÷ all attendance records (last 120 days) |
| Supplier score | 60% quality rating (rating ÷ 5 × 100) + 40% on-time delivery; rating only if no receipts |
| Collection rate | Total payments received ÷ total invoiced |

Full formulas and methodology: [`docs/methodology.md`](docs/methodology.md).

---

## Reports and exports

- **PDF reports** for Executive, Sales, Inventory, Finance, Human Resources and Procurement: branded title block, period, KPI table, Matplotlib/Seaborn charts, data tables, rule-based recommendations, methodology note, page numbers. Saved to `data/reports/`.
- **Executive summary** (Markdown) generated from verified KPIs, alerts and recommendations; downloadable.
- **CSV exports** of every analytical table, transactions, inventory, invoices, employees, purchase orders, supplier scorecard, KPI snapshot and conversation transcript.

---

## Testing

```bash
python -m pytest
# 160 passed in ~28s (Python 3.12.3, SQLite)
```

The suite covers:

- **Database** (`tests/test_database.py`) — schema, foreign keys, seeding, idempotency, integrity checks, authentication, role permissions.
- **Preprocessing** (`tests/test_preprocessing.py`) — inspection, outliers, cleaning, quality score, validation errors, FK checks, duplicate-safe imports, flat sales/PO import, CSV helpers.
- **Analytics** (`tests/test_analytics.py`) — exact KPIs on the hand-computed validation dataset, breakdowns, monthly series, alerts, edge cases, full-dataset sanity and reconciliation.
- **Assistant** (`tests/test_assistant.py`) — 29 routing cases, entity/date extraction, 22 answer checks with verified numbers, unknown questions, follow-ups, tool safety, fake-client function calling, failure fallback.
- **Recommendations** (`tests/test_recommendations.py`) — structure, data-backed restock/overdue/delayed/margin cases, ordering, full-dataset scenario coverage.
- **Reports** (`tests/test_reports.py`) — executive summary, KPI tables, department tables, CSV/Markdown, PDF for every department, full-dataset PDF.
- **Application** (`tests/test_app.py`) — Streamlit `AppTest`: all 9 pages render without exceptions, assistant chat, report generation, deep link, login and role-based navigation.

The LLM integration is tested with a **fake OpenAI-compatible client** (no network): it verifies tool schemas are sent, tool calls are executed, results are returned as tool messages, unknown tools are blocked, and provider failures fall back to verified Demo answers. No live provider call is made in the test suite. See [`docs/evaluation.md`](docs/evaluation.md) for the detailed results.

---

## Security and reliability

- **Secrets** — `.env` is git-ignored; `.env.example` contains placeholders only. API keys are never logged or displayed.
- **Authentication** — PBKDF2-HMAC-SHA256 (120k iterations, per-user salt), constant-time comparison, role-based page permissions.
- **Read-only AI tools** — the assistant can only call 24 predefined Python/SQL tools. It never executes LLM-generated SQL; unknown tool names (e.g. `run_sql`) are rejected and tested.
- **Input validation** — CSV schema/type/FK validation, row limits, question length limits, parameter sanitisation for tool calls.
- **Database** — SQLAlchemy ORM/models, parameterised queries, foreign keys enabled in SQLite, transactional imports with rollback, integrity checks.
- **Error handling** — page-level error boundary, graceful empty states, assistant fallback to verified Demo mode, logging to `data/logs/app.log`.
- **Data provenance** — all demo data is synthetic; the UI, reports and README state this explicitly.

---

## Project structure

```
LLM-ERP-Integration/
├── app.py                       # Streamlit entry point: auth, sidebar, routing, error boundary
├── requirements.txt
├── README.md
├── .env.example                 # configuration template (no secrets)
├── .gitignore
├── pytest.ini
├── config/
│   └── settings.py              # env-driven settings (DB, LLM, auth, dataset window)
├── database/
│   ├── connection.py            # engine/session management, SQLite pragmas
│   ├── models.py                # 19 SQLAlchemy ORM tables
│   ├── queries.py               # parameterised read-only queries + integrity checks
│   ├── seed.py                  # synthetic dataset, validation dataset, CSV export, CLI
│   └── security.py              # PBKDF2 hashing, authentication, role permissions
├── src/
│   ├── analytics.py             # reusable KPI/analytics functions (pandas)
│   ├── business_intelligence.py # BI facade: KPIs, alerts, activity, recommendations
│   ├── preprocessing.py         # data quality, validation, CSV import pipeline
│   ├── eda.py                   # Plotly + Matplotlib/Seaborn charts, EDA summary
│   ├── query_engine.py          # date/entity extraction, intent rules, tool schemas
│   ├── tools_base.py            # toolkit registry, execution, metadata, help
│   ├── tools_sales_inventory.py # sales + inventory tools
│   ├── tools_finance_hr.py      # finance + HR tools
│   ├── tools_procurement.py     # procurement + strategy tools
│   ├── tools.py                 # combined AnalyticsToolkit (24 tools)
│   ├── prompt_engineering.py    # system prompt, context builder, suggested questions
│   ├── llm_assistant.py         # ERPAssistant: demo mode, function calling, fallback
│   ├── recommendations.py       # 12 rule-based recommendation detectors
│   ├── report_generator.py      # PDF, CSV, Markdown, executive summary
│   ├── formatting.py            # currency/percent formatting helpers
│   └── logging_config.py
├── dashboard/
│   ├── styles.py                # design system: palette, SVG icons, CSS
│   ├── components.py            # KPI cards, charts, alerts, tables, date filter, login/sidebar
│   ├── data.py                  # cached BusinessIntelligence access
│   ├── overview.py              # Executive Dashboard
│   ├── sales.py                 # Sales Management
│   ├── inventory.py             # Inventory Management
│   ├── finance.py               # Financial Management
│   ├── human_resources.py       # Human Resources
│   ├── procurement.py           # Procurement Management
│   ├── assistant.py             # AI Business Assistant
│   ├── reports.py               # Reports & Exports
│   └── data_management.py       # CSV import, database status, sample data
├── tests/                       # 160 tests (database, preprocessing, analytics, assistant, recommendations, reports, app)
├── scripts/
│   └── capture_screenshots.py   # CDP screenshot capture via headless Brave (optional)
├── data/
│   ├── README.md                # dataset documentation
│   ├── processed/               # CSV exports of the synthetic dataset
│   ├── templates/               # CSV import templates
│   ├── raw/ · reports/ · logs/  # runtime folders
├── assets/
│   ├── favicon.svg
│   └── screenshots/             # real application screenshots
├── docs/
│   ├── architecture.md
│   ├── methodology.md
│   ├── evaluation.md
│   ├── academic_report.md
│   ├── demo_scenarios.md
│   └── screenshots.md
├── notebooks/
│   └── exploratory_analysis.ipynb
└── .streamlit/
    └── config.toml              # theme and server configuration
```

---

## Documentation

| Document | Contents |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | Layers, components, request flows, tool registry, ER diagram, security, deployment |
| [`docs/methodology.md`](docs/methodology.md) | Data generation, preprocessing, KPI formulas, AI workflow, prompt engineering, RAG discussion, recommendation logic, evaluation design |
| [`docs/evaluation.md`](docs/evaluation.md) | Environment, test results, validation dataset expected vs actual, functional verification, LLM integration tests, performance, limitations |
| [`docs/academic_report.md`](docs/academic_report.md) | 6–10 page academic report (abstract → conclusion, references) |
| [`docs/demo_scenarios.md`](docs/demo_scenarios.md) | 10–12 minute presentation script with exact questions and expected answers |
| [`docs/screenshots.md`](docs/screenshots.md) | Screenshot catalogue and recapture instructions |
| [`data/README.md`](data/README.md) | Data provenance, generation logic, schema, counts, CSV formats, validation dataset |
| [`notebooks/exploratory_analysis.ipynb`](notebooks/exploratory_analysis.ipynb) | Executable EDA notebook |

---

## Academic deliverables

| Deliverable | Where |
|---|---|
| Working web application | `app.py` + `dashboard/` |
| Complete Python source code | `config/`, `database/`, `src/`, `dashboard/`, `scripts/` |
| ERP database | `data/erp.db` (generated) / `database/seed.py` |
| Dataset & documentation | `data/processed/`, `data/templates/`, `data/README.md` |
| Preprocessing pipeline | `src/preprocessing.py` |
| EDA & visualisations | `src/eda.py`, `notebooks/exploratory_analysis.ipynb` |
| Business Intelligence engine | `src/analytics.py`, `src/business_intelligence.py` |
| LLM-powered assistant | `src/llm_assistant.py`, `src/query_engine.py`, `src/tools*.py`, `src/prompt_engineering.py` |
| Recommendation engine | `src/recommendations.py` |
| Interactive dashboards | `dashboard/overview.py`, `sales.py`, `inventory.py`, `finance.py`, `human_resources.py`, `procurement.py` |
| PDF & CSV export | `src/report_generator.py`, `dashboard/reports.py` |
| Automated tests | `tests/` — 160 passing |
| README & installation guide | this file |
| Architecture diagram | `docs/architecture.md`, diagram above |
| Methodology documentation | `docs/methodology.md` |
| Testing & evaluation results | `docs/evaluation.md` |
| Screenshots | `assets/screenshots/` |
| Academic report structure | `docs/academic_report.md` |
| Presentation demo scenarios | `docs/demo_scenarios.md` |

---

## Team collaboration

The project follows a feature-branch workflow suitable for two students:

```bash
git checkout main && git pull
git checkout -b feature/<short-topic>
# ... make focused changes ...
git add <files>
git commit -m "feat(module): concise description"
git push -u origin feature/<short-topic>
# open a pull request and review before merging to main
```

- `main` stays stable; work happens on `feature/*` branches and is reviewed/merged via pull requests.
- Keep `.env` and secrets out of Git (already ignored).
- Avoid editing the same files simultaneously; agree on module ownership (e.g. one student on data/AI, one on UI/docs) and rebase/merge `main` regularly.
- Suggested commit types: `feat`, `fix`, `test`, `docs`, `refactor`, `chore`.
- The local repository was initialised with a feature-branch history; add your GitHub remote with `git remote add origin <url>` and push.

---

## Limitations and honest notes

- **Synthetic data.** All business records are fabricated for academic demonstration. The methodology transfers to a real ERP by pointing `DATABASE_URL` at a real database and importing records, but the current numbers do not describe a real company.
- **LLM evaluation.** The evaluation environment had no LLM API key, so all tests and screenshots use the verified Demo mode; the OpenAI-compatible function-calling path is covered by fake-client tests. Configure a key to use a live model.
- **No RAG / vector store.** The ERP questions in scope are structured and answered exactly with validated tools, which is more accurate than document retrieval. RAG would be the natural extension for unstructured documents (contracts, policies, supplier emails) — see `docs/methodology.md`.
- **Snapshot vs period.** Inventory, workforce and receivables are current snapshots (as of today); sales, expenses and procurement follow the selected period. This is stated in the UI.
- **Single-node SQLite by default.** PostgreSQL is supported via `DATABASE_URL` and the models/queries/seed are compatible, but the delivered demonstration and tests ran on SQLite.
- **Demo accounts.** The seeded credentials and the login hints are for academic demonstration only.
- **Screenshots** were captured with headless Brave (Flatpak) over Chrome DevTools Protocol via `scripts/capture_screenshots.py`; the model that authored the project cannot visually inspect images, so screenshot content was verified programmatically (rendered DOM readiness, file sizes, pixel statistics).
- **Synthetic quirks.** A few legacy invoices remain partially unpaid for a long time, producing old small residual balances in the "90+ days" aging bucket; this is intentional to exercise the receivables-aging logic.

---

## License and academic use

Developed as a Master's-level academic project. The code and synthetic dataset may be used for educational and research purposes. Third-party libraries retain their own licences. "NexusERP" is a fictional name used for the demonstration company and product.
