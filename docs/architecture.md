# Architecture

## 1. Design goals

1. **Modular and maintainable** — data access, analytics, AI, recommendations, reporting and UI are separate layers with one-directional dependencies.
2. **One source of truth for numbers** — the dashboard, the AI assistant tools, the recommendation engine and the report generator all call the same functions in `src/analytics.py` through `src/business_intelligence.py`.
3. **Verified AI** — the language model never computes business figures and never executes SQL. It selects from 24 validated tools and interprets their verified results.
4. **Runs anywhere** — SQLite by default, PostgreSQL-compatible via `DATABASE_URL`; no external service is required, and the assistant works offline in Demo mode.
5. **Demonstration-ready** — polished UI, seeded synthetic data, PDF/CSV exports, authentication, tests, docs and screenshots.

## 2. System context

```mermaid
flowchart TB
    subgraph Client["Browser"]
        UI[Streamlit application]
    end
    subgraph App["Application process (Python 3.12)"]
        AUTH[Authentication & roles]
        PAGES[9 dashboard pages]
        BI[BusinessIntelligence facade]
        AN[Analytics functions]
        REC[Recommendation engine]
        RPT[Report generator]
        ASST[ERPAssistant]
        QE[Intent detection & entities]
        TK[AnalyticsToolkit: 24 validated tools]
        PRE[Preprocessing & CSV import]
        EDA[EDA charts]
    end
    subgraph Data["Data layer"]
        ORM[SQLAlchemy models & queries]
        DB[(SQLite / PostgreSQL)]
    end
    subgraph External["Optional external"]
        LLM[OpenAI-compatible LLM API]
    end
    UI --> AUTH
    UI --> PAGES
    PAGES --> BI
    PAGES --> ASST
    PAGES --> PRE
    PAGES --> RPT
    BI --> AN
    BI --> REC
    RPT --> EDA
    ASST --> QE --> TK
    TK --> BI
    ASST <-->|"function calling + verified context"| LLM
    AN --> ORM
    PRE --> ORM
    ORM --> DB
```

## 3. Layers and responsibilities

### 3.1 Presentation layer (`app.py`, `dashboard/`)

| File | Responsibility |
|---|---|
| `app.py` | `st.set_page_config`, CSS injection, database bootstrap, login, sidebar navigation, deep links (`?page=...`), role check, page routing, error boundary, footer |
| `dashboard/styles.py` | Palette, inline SVG icons, global CSS (sidebar, KPI cards, pills, alerts, tabs, tables, login hero, chat) |
| `dashboard/components.py` | Reusable UI: page header, KPI grid, chart cards, Plotly chart-from-spec, alerts, recommendation cards, insight boxes, date-range selector, table formatting, login/sidebar HTML |
| `dashboard/data.py` | `get_bi()` — cached `BusinessIntelligence` per (database URL, start, end); cache invalidation helper |
| `dashboard/overview.py` | Executive Dashboard: 8 KPIs, 4 charts, alerts, top recommendations, recent activity |
| `dashboard/sales.py` | Sales Management: KPIs, trend, regional/category/product/customer charts and tables, transaction register |
| `dashboard/inventory.py` | Inventory Management: stock KPIs, warehouse/status charts, position tables, restock alerts, movements |
| `dashboard/finance.py` | Financial Management: P&L KPIs and trend, expense analysis, receivables aging, invoices, payments, ledger |
| `dashboard/human_resources.py` | Human Resources: workforce KPIs, department/salary/attendance/recruitment charts and tables, employee directory |
| `dashboard/procurement.py` | Procurement Management: purchase KPIs, spend trend, PO status, supplier scatter/scores, open orders, PO register |
| `dashboard/assistant.py` | AI Business Assistant chat UI, verified-data panel, follow-up suggestions, conversation tools, `?ask=` deep link |
| `dashboard/reports.py` | Report builder: PDF generation/download, executive summary, KPI snapshot, table previews and CSV exports |
| `dashboard/data_management.py` | CSV upload → preview → quality report → validation → import; database status & integrity; regenerate sample data |

Streamlit reruns the script on every interaction. To keep navigation fast, `dashboard/data.py` caches the loaded `BusinessIntelligence` object per (DB URL, start date, end date) with `st.cache_resource(max_entries=32)`. Caches are cleared after imports or database regeneration.

### 3.2 Domain / service layer (`src/`)

| Module | Responsibility |
|---|---|
| `formatting.py` | Currency, number, percentage formatting; period labels; JSON-native conversion |
| `analytics.py` | Pure pandas functions for KPIs, breakdowns, monthly series, stock alerts, receivables aging, HR and procurement metrics, anomaly/decline/overstock detectors; empty-input safe |
| `business_intelligence.py` | Loads all ERP data once (optional period filter), exposes KPIs, alerts, recent activity and recommendations; single reference date and snapshot semantics |
| `preprocessing.py` | Inspection, quality score, cleaning, IQR outliers, import schema registry (`IMPORT_SCHEMAS`), validation (columns, types, business rules, duplicates, foreign keys), transactional import, templates |
| `eda.py` | 18 Plotly figures for the dashboard/assistant, 7 Matplotlib/Seaborn static charts for PDF/notebook, descriptive statistics, EDA summary |
| `query_engine.py` | Natural-language date parsing, entity extraction (region, category, product, supplier, department, limits, metric), 28 ordered intent rules, `IntentMatch`, `ToolResult`, OpenAI tool schemas (`TOOL_DEFINITIONS`) |
| `tools_base.py` | Toolkit registry, metadata caches, `run()` with parameter sanitisation and error handling, `openai_tools()`, `help` tool |
| `tools_sales_inventory.py` | Sales tools: `sales_summary`, `top_products`, `sales_by_region`, `monthly_sales_trend`, `top_customers`; inventory tools: `inventory_summary`, `low_stock_products`, `out_of_stock_products`, `restock_recommendations` |
| `tools_finance_hr.py` | Finance tools: `finance_summary`, `expense_breakdown`, `outstanding_invoices`; HR tools: `hr_summary`, `employees_by_department`, `salary_analysis`, `attendance_summary`, `recruitment_summary` |
| `tools_procurement.py` | Procurement tools: `procurement_summary`, `supplier_performance`, `delayed_purchase_orders`, `pending_purchase_orders`; strategy tools: `business_overview`, `business_recommendations` |
| `tools.py` | `AnalyticsToolkit` — combines the tool mixins with the base registry (24 tools) |
| `prompt_engineering.py` | System prompt with strict rules, Demo/fallback notices, suggested questions, help text, verified-results context builder |
| `llm_assistant.py` | `ERPAssistant`: mode detection, follow-up resolution, offline Demo answers, online function-calling loop (max 4 rounds), result deduplication, failure fallback, `AssistantResponse` |
| `recommendations.py` | 12 rule-based detectors + severity sorting + DataFrame conversion |
| `report_generator.py` | Executive summary (Markdown), department overview, KPI rows/table, department tables, PDF builder (ReportLab), CSV/Markdown export, PDF persistence |
| `logging_config.py` | File + console logging (`data/logs/app.log`) |

### 3.3 Data layer (`database/`)

| File | Responsibility |
|---|---|
| `connection.py` | Cached SQLAlchemy engines keyed by URL, SQLite directory creation and `PRAGMA foreign_keys=ON`, session factory, `session_scope`, `init_db`/`drop_db`, `read_sql` helper, engine disposal |
| `models.py` | 19 declarative ORM models with primary keys, foreign keys, unique constraints, indexes |
| `queries.py` | Static, parameterised read-only SQL returning DataFrames (sales, inventory, movements, expenses, invoices, payments, transactions, employees, attendance, recruitment, suppliers, purchase orders, items), table counts, data bounds, database summary, 10 integrity checks |
| `seed.py` | Deterministic synthetic dataset generator (~125k records), validation dataset with hand-computed KPIs, seeding API, CSV exports, PostgreSQL sequence reset, CLI |
| `security.py` | PBKDF2-HMAC-SHA256 hashing/verification, authentication, role → page permissions |

### 3.4 Configuration (`config/settings.py`)

All environment-specific values are properties read dynamically from environment variables (with `.env` loaded once):

- `APP_NAME`, `COMPANY_NAME`, `AUTH_ENABLED`
- `DATABASE_URL`, `DATA_START`, `DATA_END`, `RANDOM_SEED`, `DATA_DIR`
- `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `LLM_MODEL`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS`, `LLM_TIMEOUT`, `LLM_MODE`
- `LOG_LEVEL`

Because values are properties, tests and scripts can override them with environment variables without reloading modules.

## 4. Database schema

```mermaid
erDiagram
    CUSTOMERS ||--o{ SALES_ORDERS : places
    CUSTOMERS ||--o{ INVOICES : billed
    SALES_ORDERS ||--|{ SALES_ORDER_ITEMS : contains
    PRODUCTS ||--o{ SALES_ORDER_ITEMS : sold_as
    PRODUCTS ||--o{ INVENTORY : stocked_as
    WAREHOUSES ||--o{ INVENTORY : stores
    PRODUCTS ||--o{ STOCK_MOVEMENTS : moves
    WAREHOUSES ||--o{ STOCK_MOVEMENTS : records
    SUPPLIERS ||--o{ PRODUCTS : supplies
    SUPPLIERS ||--o{ PURCHASE_ORDERS : receives
    PURCHASE_ORDERS ||--|{ PURCHASE_ORDER_ITEMS : contains
    PRODUCTS ||--o{ PURCHASE_ORDER_ITEMS : purchased_as
    INVOICES ||--o{ PAYMENTS : settled_by
    SALES_ORDERS ||--o| INVOICES : invoiced_as
    DEPARTMENTS ||--o{ EMPLOYEES : employs
    DEPARTMENTS ||--o{ EXPENSES : incurs
    DEPARTMENTS ||--o{ RECRUITMENT : recruits
    EMPLOYEES ||--o{ ATTENDANCE : attends
    EMPLOYEES ||--o{ SALES_ORDERS : sells
    EMPLOYEES ||--o{ RECRUITMENT : hired_from
    EMPLOYEES ||--o{ EMPLOYEES : manages
```

### Table summary

| Domain | Tables |
|---|---|
| Access | `users` |
| Sales | `customers`, `sales_orders`, `sales_order_items` |
| Inventory | `products`, `warehouses`, `inventory`, `stock_movements` |
| Finance | `expenses`, `invoices`, `payments`, `financial_transactions` |
| HR | `departments`, `employees`, `attendance`, `recruitment` |
| Procurement | `suppliers`, `purchase_orders`, `purchase_order_items` |

Indexes are defined on date columns, foreign keys and status fields used by filters and joins. `inventory(product_id, warehouse_id)` and `attendance(employee_id, date)` are unique.

### Snapshot vs period semantics

| Metric group | Behaviour |
|---|---|
| Sales, expenses, purchase orders | Filtered by the selected period (`order_date` / `expense_date`) |
| Inventory, employees, attendance, recruitment | Current snapshot (date filter not applied) |
| Receivables, overdue, aging | All open invoices as of today (date filter not applied) |
| Growth | Always computed on the full sales history around the reference date (period end or latest sales date) |
| Delayed / pending purchase orders | Current open orders across all periods |

These rules are applied identically in the dashboard and the assistant tools.

## 5. Request flows

### 5.1 Dashboard page request

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Streamlit app.py
    participant D as dashboard page
    participant BI as BusinessIntelligence
    participant Q as queries.py
    participant DB as Database
    B->>S: click navigation / change filter
    S->>S: auth + role check, deep-link handling
    S->>D: render()
    D->>D: date range selector / filters
    D->>BI: get_bi(start, end) (cached)
    BI->>Q: load DataFrames
    Q->>DB: parameterised SQL
    DB-->>Q: rows
    Q-->>BI: DataFrames
    BI-->>D: KPIs, tables, alerts, recommendations
    D-->>B: HTML cards, Plotly charts, Streamlit tables
```

### 5.2 AI assistant — offline Demo mode

```mermaid
sequenceDiagram
    participant U as User
    participant A as assistant.py
    participant E as ERPAssistant
    participant QE as query_engine
    participant TK as AnalyticsToolkit
    participant BI as BusinessIntelligence
    U->>A: question
    A->>E: ask(question, history)
    E->>QE: detect_intent(question, toolkit)
    QE-->>E: IntentMatch(tool, params, confidence)
    E->>TK: run(tool, params)
    TK->>BI: load + compute
    BI-->>TK: verified result
    TK-->>E: ToolResult(narrative, summary, table, chart, sources)
    E-->>A: AssistantResponse(mode="demo", results=[...], notice=DEMO_NOTICE)
    A-->>U: answer + "Verified data" panel + follow-ups
```

### 5.3 AI assistant — online function calling

```mermaid
sequenceDiagram
    participant E as ERPAssistant
    participant TK as AnalyticsToolkit
    participant L as LLM (OpenAI-compatible)
    E->>TK: pre-run matched tool (verified results)
    E->>L: system prompt + history + verified results + 24 tool schemas + question
    loop max 4 tool rounds
        L-->>E: tool_calls (e.g. top_products)
        E->>TK: run(tool, arguments)
        TK-->>E: ToolResult
        E->>L: tool message (JSON payload)
    end
    L-->>E: final answer (text)
    E-->>E: attach results, sources, suggestions
    Note over E,L: On any exception → verified Demo answer with fallback notice
```

## 6. AI tool registry

| # | Tool | Module | Key inputs | Returns |
|---:|---|---|---|---|
| 1 | `sales_summary` | Sales | dates, region, category, product | revenue, orders, units, AOV, gross profit, growth, top product/region, monthly table |
| 2 | `top_products` | Sales | dates, region, category, metric, limit | product ranking with revenue share and margin |
| 3 | `sales_by_region` | Sales | dates, category | revenue, orders, customers, margin by region |
| 4 | `monthly_sales_trend` | Sales | dates, months, region, category | monthly series, change, peak/trough, average |
| 5 | `top_customers` | Sales | dates, region, limit | customer ranking, AOV, revenue share |
| 6 | `inventory_summary` | Inventory | category | units, value at cost/retail, low/out counts, turnover, value by warehouse |
| 7 | `low_stock_products` | Inventory | category, limit | low-stock records with reorder suggestions |
| 8 | `out_of_stock_products` | Inventory | category, limit | zero-stock products with suggested orders |
| 9 | `restock_recommendations` | Inventory | category, limit | combined restock list, priorities, total cost |
| 10 | `finance_summary` | Finance | dates | revenue, COGS, gross profit, opex, net profit, margins, receivables, monthly P&L |
| 11 | `expense_breakdown` | Finance | dates, department, limit | expense categories with amounts, share, entries |
| 12 | `outstanding_invoices` | Finance | limit | outstanding/overdue totals, oldest item, largest balances, aging chart |
| 13 | `hr_summary` | HR | department | headcount, salary, payroll, attendance, recruitment, recent hires |
| 14 | `employees_by_department` | HR | department | headcount, avg salary, attendance by department |
| 15 | `salary_analysis` | HR | department | average/median/min/max salary, payroll by department |
| 16 | `attendance_summary` | HR | department | rate, status split, hours, department comparison |
| 17 | `recruitment_summary` | HR | department | campaigns, candidates, interviews, offers, hires, time to close |
| 18 | `procurement_summary` | Procurement | dates, supplier | purchase value, counts, pending, delayed, on-time, lead time, top supplier |
| 19 | `supplier_performance` | Procurement | supplier, limit | scorecard: rating, spend, on-time, delays, score, grade |
| 20 | `delayed_purchase_orders` | Procurement | supplier, limit | currently delayed orders with days late |
| 21 | `pending_purchase_orders` | Procurement | supplier, limit | pending/approved orders with expected dates |
| 22 | `business_overview` | Strategy | dates | cross-module KPIs, alerts, top recommendations |
| 23 | `business_recommendations` | Strategy | limit, module | prioritised recommendations with issue, evidence, impact, action |
| 24 | `help` | General | greeting | capabilities and example questions |

Every tool returns a `ToolResult` containing a Markdown narrative, a structured summary, an optional DataFrame, an optional chart specification, source tables and follow-up suggestions. `to_llm_payload()` produces the JSON sent to the model (summary + first 12 table rows + sources).

## 7. Natural-language understanding

- **Normalisation:** lowercase, curly-apostrophe normalisation, whitespace collapse.
- **Date parsing:** rolling windows ("last 6 months", "last 30 days", "trailing 2 quarters"), calendar periods ("this year", "last year", "this/last quarter", "this/last month", "YTD"), explicit periods ("in 2025", "since 2024", "between 2024 and 2025", "Q1 2025", "first quarter of 2025"). Relative periods are anchored to the latest sales date in the database.
- **Entities:** region (5 values + synonyms), product category (6 values), product (exact or unique keyword match), supplier (full name or unique first token), department (names + HR/support aliases; "IT" requires explicit casing or "IT department"), result limit ("top 3", "5 best"), metric ("units" vs "revenue").
- **Intent rules:** 28 ordered rule groups (specific → general), each with regex patterns and a confidence. Examples: out-of-stock before inventory; supplier performance before procurement; salary/attendance/recruitment/headcount before generic finance; monthly sales before generic sales.
- **Fallback:** unmatched questions return the capabilities message; if conversation history exists, the previous user question is combined with the follow-up and re-matched ("and by region?").

## 8. Security architecture

| Concern | Control |
|---|---|
| Secrets | `.env` ignored by Git; `.env.example` placeholders only; API key never logged or rendered |
| Passwords | PBKDF2-HMAC-SHA256, 120,000 iterations, 16-byte random salt per user, constant-time comparison |
| Sessions | Streamlit server-side session state; sign-out clears auth, chat, report and import state |
| Authorisation | Role → page allow-list (`admin` 9 pages, `manager` 8, `analyst` 7) enforced before rendering and in the sidebar |
| SQL injection | No user text reaches SQL. Queries are static SQL with bound parameters; imports go through SQLAlchemy ORM models |
| LLM tool abuse | Only tools in the registry can run; arguments are filtered by each tool's signature; unknown tools return an error result; raw SQL tools do not exist |
| Input validation | CSV schema/type/range/FK/duplicate checks; 10 MB upload limit; question length limit (2,000 characters); limit clamping (1–20) |
| Error handling | Page-level try/except with generic message and logged traceback; assistant fallback; import rollback; empty-state handling |
| Logging | `data/logs/app.log` (rotated externally), masked database URLs in logs |

## 9. Deployment and extension

### Local / server deployment

```bash
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

For a shared deployment, put Streamlit behind a reverse proxy with HTTPS and set `AUTH_ENABLED=true`, replace the demo accounts, and provide `OPENAI_API_KEY` through environment variables or a secret manager.

### PostgreSQL

```dotenv
DATABASE_URL=postgresql+psycopg://erp_user:password@db-host:5432/erp
```

Install `psycopg[binary]`, run `python -m database.seed --force` once. The seed inserts explicit primary keys and then resets sequences; models, queries and analytics use SQLAlchemy/pandas and are dialect-neutral. SQLite-specific code is limited to directory creation and the foreign-key pragma.

### Adding a new analytics tool

1. Implement the computation in `src/analytics.py` (pure pandas, empty-safe).
2. Add a tool method to the appropriate mixin in `src/tools_*.py` returning a `ToolResult`.
3. Add its schema to `TOOL_DEFINITIONS` in `src/query_engine.py`.
4. Add an intent rule (or extend an existing one) in `INTENT_RULES`.
5. Add tests in `tests/test_assistant.py` and `tests/test_analytics.py`.

The tool is then automatically available to the LLM function-calling loop, the offline Demo mode and the "Verified data" panel.

### Extending to RAG (unstructured documents)

Structured ERP questions are better served by deterministic tools than by text retrieval. For documents (contracts, supplier emails, policies), add a document ingestion pipeline (chunk → embed → vector store) and a `search_documents` tool that returns cited passages; the assistant's tool-calling loop would treat it like any other tool while keeping numerical answers in the validated analytics layer.

## 10. Performance characteristics

Measured on the delivered environment (SQLite, seed 42, 125,222 records):

| Operation | Approximate time |
|---|---|
| Full database seeding | 5–7 s |
| Loading `BusinessIntelligence` (all tables) | 1.0–1.3 s (cached per period in the UI) |
| Dashboard page rerun (cached BI) | 0.1–0.9 s |
| Offline assistant answer | 0.9–1.6 s |
| Executive PDF report with charts | 3–5 s |
| Test suite (160 tests) | ~28 s |

The main cost is loading 44k sales lines and 13.7k invoices into pandas; the Streamlit cache avoids repeating this on every rerun.
