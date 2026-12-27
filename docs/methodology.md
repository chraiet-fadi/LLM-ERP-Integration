# Methodology

## 1. Research approach

The project addresses a practical problem: ERP systems hold rich, interrelated business data, but extracting insight usually requires SQL knowledge or navigating many reports. Large Language Models can lower that barrier, yet directly asking an LLM about a database is unsafe — models hallucinate numbers, and letting them generate SQL creates security and correctness risks.

The project therefore follows a **tool-augmented (function-calling) architecture**:

> natural-language question → intent detection → validated analytical tool → real database retrieval → verified figures → LLM interpretation (optional) → answer with recommendations and sources.

This combines three disciplines required by the brief: **data analytics** (pandas/SQL KPIs and EDA), **business intelligence** (KPI engine, dashboards, recommendations, reporting) and **LLM engineering** (prompt engineering, tool calling, guardrails, offline fallback).

The work follows a design-science loop: requirements → architecture → implementation → validation with known-answer tests → evaluation → documented limitations.

## 2. Data strategy

### 2.1 Why synthetic data

Public ERP datasets (Odoo/SAP demo databases) were considered but not used:

- **Reproducibility** — a deterministic generator (seed 42) produces the same dataset on any machine, which is essential for testing and for the numbers quoted in the report.
- **Completeness and consistency** — the AI assistant needs five integrated modules with valid foreign keys, coherent dates and realistic cross-module behaviour (orders → invoices → payments → ledger; purchase orders → stock; employees → attendance).
- **Deliberate scenarios** — real demo data rarely contains simultaneous stockouts, overdue receivables, delayed suppliers, expense spikes and declining products, all needed to demonstrate the recommendation engine.
- **Licensing and privacy** — no real customer, employee or supplier data is involved.

The dataset is explicitly labelled **synthetic** in the UI, README, data documentation, reports and assistant responses.

### 2.2 Generator design (`database/seed.py`)

The generator uses `numpy.random.default_rng(42)` for numeric draws and `random.Random(42)` for choices; both are seeded. It produces 19 tables in dependency order using explicit primary keys.

| Element | Design |
|---|---|
| Time window | 2023-01-01 → 2026-11-30 (47 months) |
| Sales volume | 240 orders/month base × (1 + 1.05% per month) × seasonality × noise; average ~300 orders/month, 14,408 total |
| Seasonality | Nov 1.18, Dec 1.12, Oct 1.08, Jun 1.04, Sep 1.05, Aug 0.95 … |
| Products | 54 products in 6 categories with category-specific price ranges, popularity weights, cost factors (38–56% of price, 88% for three low-margin items) |
| Trends | 4 declining products lose weight over time (`1 − 2.2%/month`, floor 0.18); 4 growth products gain (`1 + 1.6%/month`) |
| Order composition | 1–7 lines (mean ~3.1); bulk quantities for Office Supplies/Industrial/Accessories; discounts 0–20% |
| Statuses | Depends on order age: recent orders more Pending/Shipped; older mostly Completed; ~5% Cancelled |
| Invoices | One per valid order; payment behaviour depends on invoice age (recent: unpaid/partial; mid-age: mostly paid, some overdue/partial; old: almost all paid with small partial residuals) |
| Payments | One or two instalments per paid invoice; partial payments; methods Bank Transfer/Credit Card/Check; each payment creates an Income ledger transaction |
| Expenses | 12 monthly categories; payroll scales with employees hired to date; 4 explicit one-off spikes |
| Inventory | Per product-warehouse quantity derived from 90-day demand; 6 products forced below reorder level, 3 to zero, 3 overstocked (4.5–6× demand) |
| Stock movements | Out for last 12 months of sales, In for received POs, cycle-count adjustments for low/out products |
| Purchase orders | 6–9 per month; lead time 7–28 days; received orders sometimes late; a few current orders marked Delayed |
| Attendance | Last 120 weekdays; Present 85%, Remote 8%, Absent 4%, Leave 3%; On Leave employees mostly Leave |
| Recruitment | 26 campaigns 2024–2026; statuses, candidates, interviews, offers, hires linked to actual hires |

### 2.3 Validation dataset

`seed_validation_dataset()` creates a tiny dataset with hand-computed KPIs (`VALIDATION_EXPECTED`):

| Metric | Expected |
|---|---:|
| Valid revenue | 820.00 |
| Orders / units | 3 / 27 |
| AOV | 273.33 |
| COGS / gross profit | 550.00 / 270.00 |
| Growth (ref 2025-06-30) | 210.0% |
| 2025 revenue / COGS / opex | 620 / 450 / 150 |
| 2025 net profit / margin | 20.00 / 3.23% |
| Outstanding receivables | 300.00 |
| Inventory units / value | 45 / 1,250.00 |
| Low / out-of-stock products | 1 / 1 |
| Employees / average salary | 3 / 48,000 |
| Attendance rate | 75.0% |
| Procurement total / POs | 730.00 / 3 |
| Pending / delayed POs | 1 / 1 |
| On-time delivery | 100.0% |

Every expected value is asserted in `tests/test_analytics.py`, and the assistant's answers are checked against the same figures in `tests/test_assistant.py`.

## 3. Data preprocessing and quality pipeline

`src/preprocessing.py` implements the CSV ingestion path used by the Data Management page and the tests:

1. **Loading** — `load_csv()` reads paths, bytes or uploaded files with UTF-8 BOM handling, Latin-1 fallback and a 10 MB size limit.
2. **Inspection** — `inspect_dataframe()` reports rows, columns, missing cells/percentage per column, duplicate rows, dtypes, unique counts and memory.
3. **Outlier detection** — `detect_outliers()` applies the IQR rule (Q1 − 1.5·IQR, Q3 + 1.5·IQR) to numeric columns, returning per-column counts, bounds and the flagged rows. Outliers are *flagged for review*, not removed automatically, because large orders or one-off costs are often legitimate.
4. **Cleaning** — `clean_dataframe()` trims strings, converts empty strings to missing values, drops fully empty rows and exact duplicates, and returns a before/after report.
5. **Quality report** — `data_quality_report()` combines inspection and outliers into a 0–100 score: start at 100, subtract up to 40 for missing values, 15 for duplicate rows, 10 for outlier rows and 5 for empty columns; it lists human-readable issues, the missing-value table, outlier summary and descriptive statistics.
6. **Schema validation** — `IMPORT_SCHEMAS` defines each supported dataset: column types (`str`, `int`, `float`, `date`, `bool`), required/optional flags, natural unique key, foreign-key targets and a template.
7. **Row validation** — `validate_import()` checks missing required columns, missing/invalid values per row, positive quantities, non-negative amounts, discount range 0–100, status values (warning), duplicate rows on the natural key (skipped with warning) and foreign-key existence against the live database. It returns errors, warnings, a normalised DataFrame and a preview.
8. **Import** — `import_dataframe()` refuses invalid files; valid rows are inserted transactionally with duplicate skipping on the natural key. Flat sales and purchase-order files are grouped by order number into header + lines. Exceptions roll back the whole import.

The seed itself is generated cleanly (no missing values in transactional tables); the quality tools are exercised by unit tests and by user uploads.

## 4. KPI definitions

All figures are computed with pandas from database records (`src/analytics.py`). Empty inputs return zeros/`None` rather than errors. Currency is USD; percentages are rounded to two decimals.

### 4.1 Sales

| KPI | Formula |
|---|---|
| Valid sales | Lines whose order status ≠ `Cancelled` |
| Revenue | Σ `line_total` of valid lines |
| Orders | Distinct `order_id` in valid lines |
| Units | Σ `quantity` |
| Average order value | Revenue ÷ orders |
| COGS | Σ (`quantity × products.unit_cost`) for valid lines |
| Gross profit | Revenue − COGS |
| Gross margin | Gross profit ÷ revenue × 100 |
| Revenue growth | (Revenue in latest 12 months − revenue in previous 12 months) ÷ previous 12 months × 100; latest window = (reference − 365 days, reference]; reference = period end or latest sales date; `None` if no prior revenue |
| Average discount | Revenue-weighted mean of `discount_pct` |
| Best product / region | Highest revenue product / region in the selected period |

### 4.2 Inventory

| KPI | Formula |
|---|---|
| Stock units | Σ `quantity_on_hand` |
| Inventory value (cost) | Σ `quantity_on_hand × unit_cost` |
| Retail value | Σ `quantity_on_hand × unit_price` |
| Potential margin | Retail value − cost value |
| Low-stock record | `0 < quantity_on_hand ≤ reorder_level`; products = distinct products with such a record |
| Out-of-stock record | `quantity_on_hand ≤ 0` |
| Healthy record | `quantity_on_hand > reorder_level` |
| Stock turnover | Latest 12 months COGS ÷ inventory value at cost |
| Suggested order qty | `max(2 × reorder_level, reorder_level + 5) − quantity_on_hand`, at least 1 |
| Estimated order cost | Suggested qty × unit cost |

### 4.3 Finance

| KPI | Formula |
|---|---|
| Operating expenses | Σ `expenses.amount` in the selected period |
| Total expenses | COGS + operating expenses |
| Net profit | Revenue − COGS − operating expenses |
| Net margin | Net profit ÷ revenue × 100 |
| Total invoiced | Σ `invoices.amount` |
| Collected | Σ `invoices.paid_amount` |
| Collection rate | Collected ÷ total invoiced × 100 |
| Outstanding receivables | Σ (`amount − paid_amount`) where balance > 0 (all invoices, as of today) |
| Overdue | Open invoice with `due_date < today`; amount = Σ balance; days overdue = today − due date |
| Aging buckets | Current, 1–30, 31–60, 61–90, 90+ days based on days overdue |
| Expense anomaly | Monthly category amount ≥ 1.6× the trailing three-month average (requires ≥ 4 months of history) |

### 4.4 Human resources

| KPI | Formula |
|---|---|
| Total employees | Employees with status ≠ `Terminated` (Active + On Leave) |
| Active / on leave / terminated | Counts by status |
| Average / median salary | Over employed staff (annual gross) |
| Monthly payroll | Σ employed salaries ÷ 12 |
| Attendance rate | (Present + Remote) ÷ all attendance records × 100 (last 120 days) |
| Remote share | Remote ÷ all records × 100 |
| Average hours | Mean `hours_worked` on attended days |
| New hires (12 months) | Employed staff with `hire_date` ≥ today − 365 days |
| Open positions | Recruitment campaigns with status `Open` |
| Time to close | Mean (`closed_date − opened_date`) for closed campaigns |

### 4.5 Procurement

| KPI | Formula |
|---|---|
| Purchase value | Σ `total_amount` of non-cancelled purchase orders in the period |
| PO count | Non-cancelled orders |
| Received count | Status `Received` |
| Pending count / value | Status `Pending` or `Approved` |
| Delayed count / value | Status `Delayed` (currently late); `delay_days = today − expected_delivery_date` |
| Late receipts | Received orders with `actual_delivery_date > expected_delivery_date` (historical reliability) |
| On-time delivery rate | Received orders delivered on/before expected ÷ received orders × 100 |
| Average lead time | Mean (`actual_delivery_date − order_date`) for received orders |
| Supplier score | 0.6 × (rating ÷ 5 × 100) + 0.4 × on-time rate; if no received orders, rating score only |
| Grade | A ≥ 85, B ≥ 70, C ≥ 55, D otherwise |
| Spend share | Supplier spend ÷ total spend × 100 |

## 5. Business Intelligence engine

`BusinessIntelligence` loads all tables once per instance (optionally filtered by period) and exposes:

- `sales_kpis()`, `inventory_kpis()`, `finance_kpis()`, `hr_kpis()`, `procurement_kpis()`, `all_kpis()`
- `monthly_sales()`, `monthly_finance()`, `monthly_procurement()`, `supplier_performance()`
- `alerts()` — deterministic rules producing severity, module, title, message and value: out of stock (Critical), low stock (High), overdue invoices (High if > $50k), delayed POs (High if ≥ 5), expense anomaly (Medium), thin net margin (< 8%), declining products (> 20% drop in 3-month window, min revenue $5k), low attendance (< 86%), open positions (Low)
- `recent_activity()` — latest sales orders, purchase orders, payments and new hires
- `recommendations()` — delegates to the recommendation engine

The dashboard pages, assistant tools, recommendation engine and report generator all use this class, so figures are consistent by construction (and verified by tests).

## 6. AI assistant methodology

### 6.1 Why not text-to-SQL?

Letting the LLM generate SQL is the simplest approach but has serious weaknesses: wrong joins, wrong filters, hallucinated columns, SQL injection and data-modification risk, and inconsistent definitions of KPIs. Instead, each business question maps to a **predefined tool** that encodes the correct query and metric definition. The model only chooses tools and interprets results. This also makes the offline Demo mode possible, because the same tools produce deterministic narratives.

### 6.2 Tool layer

- **24 tools** across five modules plus strategy/help (see `docs/architecture.md`).
- Each tool has typed parameters (dates, region, category, product, supplier, department, limit, metric), validates/clamps inputs, builds a `BusinessIntelligence` instance for the period, and returns a `ToolResult`.
- `ToolResult` contains a Markdown narrative (used by Demo mode), a structured `summary` dict (numbers used by the LLM and tests), a DataFrame, an optional chart spec, source table names and follow-up suggestions.
- `to_llm_payload()` serialises the summary and the first 12 table rows as JSON-safe data.
- `AnalyticsToolkit.run()` filters arguments to the tool's signature, catches exceptions and returns an error result instead of crashing.
- There is no SQL execution tool and no shell/code tool.

### 6.3 Intent detection and entities

- 26 ordered regex rule groups cover all sample questions and common paraphrases.
- Specific rules precede general ones (e.g. `out_of_stock_products` before `inventory_summary`; `supplier_performance` before `procurement_summary`; HR salary/attendance/recruitment before generic finance; `monthly_sales_trend` before `sales_summary`).
- Entity extraction adds filters: region, category, product, supplier, department, result limit and ranking metric.
- Date parsing supports rolling and calendar periods, anchored to the latest data date.
- A fallback returns the capabilities message; with conversation history, a follow-up ("and by region?") is combined with the previous question before re-matching.
- The offline intent router also pre-selects the primary tool in online mode, so verified data is always attached even if the model does not call a tool.

### 6.4 Prompt engineering

The system prompt (`src/prompt_engineering.py`) states:

1. Never invent, estimate or calculate business figures; use only tool results.
2. Tools use validated Python/SQL; never write or request raw SQL.
3. Treat pre-supplied verified results as authoritative; call additional tools only when data is missing.
4. If data is missing/empty, say so; do not fill gaps.
5. Copy amounts in USD without recomputing.
6. Structure: direct answer → key figures → 1–3 suggestions labelled as suggestions.
7. Forward-looking statements must be conditional.
8. End with a Source line naming the ERP tables.
9. Mention the synthetic dataset only if asked about provenance.
10. Be concise, professional, Markdown.

The context message sent to the model contains the JSON payload of verified results with an explicit "must not be recomputed" instruction, plus the detected intent. Only the last 6 history messages are included (content truncated to 4,000 characters). Temperature is 0.2 and max tokens 900 by default, configurable through `.env`.

### 6.5 Function calling loop

1. Detect intent and pre-run the matched tool (unless it is a greeting/help/fallback).
2. Send system prompt, history, verified context and the 24 tool schemas to the model with `tool_choice="auto"`.
3. For up to 4 rounds: if the model returns tool calls, execute each through the toolkit, append a `tool` message with the JSON payload, and call the model again.
4. The first response without tool calls is the final answer.
5. If the model returns no content, fall back to the verified narrative.
6. On any exception (missing key, network, rate limit, unsupported tools), return the verified Demo answer with a visible fallback notice and log the error.

Results are deduplicated by tool + summary so repeated calls do not duplicate the "Verified data" panel. Unknown tool names (e.g. `run_sql`) are rejected by `run()` and returned to the model as an error result; the database is never touched.

### 6.6 Offline Demo mode

When `OPENAI_API_KEY` is empty or `LLM_MODE=offline`:

- The same intent detection and toolkit run.
- The answer is the tool's deterministic Markdown narrative, computed from actual records.
- The response is labelled **"Demo mode · verified analytics"** and ends with an explicit notice that no language model was called.
- The "Verified data & calculations" panel shows the underlying table and sources.

This satisfies the requirement for an offline demo while keeping the answers transparent and reproducible. The mode is always visible in the sidebar and on the assistant page.

### 6.7 RAG: scope decision

The brief mentions Retrieval-Augmented Generation "when appropriate for document-based questions". The ERP questions in scope are structured (aggregations, filters, rankings), where deterministic tools are more accurate than retrieval. RAG was therefore **not** implemented; instead the project uses structured retrieval through validated tools. The extension point for unstructured documents is documented in `docs/architecture.md` (a `search_documents` tool over a vector store would slot into the same function-calling loop, with citations).

## 7. Recommendation engine

`src/recommendations.py` runs 12 detectors over the BI snapshot. Every recommendation contains: **id, module, severity, title, issue, supporting data/evidence, business impact, suggested action, confidence and a sorting metric**. Severity order is Critical → High → Medium → Low; results are capped by `limit`.

| Detector | Trigger | Severity | Suggested action |
|---|---|---|---|
| Restock | Product at/below reorder level or zero stock | Critical if out of stock, else High | Raise replenishment order for suggested quantity with the product's supplier |
| Overdue receivables | Open invoices past due | High if ≥ $100k, else Medium | Collections follow-up on largest/oldest balances, review credit terms |
| Delayed POs | Currently delayed purchase orders | High if ≥ 5 orders or ≥ $100k, else Medium | Request recovery dates, escalate, qualify backup source |
| Expense spikes | Monthly category ≥ 1.6× trailing 3-month average | High if ≥ 3× and ≥ $50k excess, else Medium | Verify invoices/approvals, update budget if recurring |
| Net margin | Net margin < 10% | High if < 3%, else Medium | Supplier cost reviews, targeted pricing, opex review |
| Declining products | Latest 3-month revenue ≥ 20% below prior 3 months (prior ≥ $5k) | Medium | Investigate demand drivers, contact customers, targeted offers |
| Low-margin products | Last 12-month revenue ≥ $5k and margin < 20% | Medium | Review cost/price, bundle, consider delisting |
| Supplier performance | ≥ 2 POs and grade C/D or rating < 3.5 | Medium | Scorecards, corrective plans, backup sources |
| Supplier concentration | Top supplier ≥ 25% of spend | Medium if ≥ 35%, else Low | Qualify alternative supplier, set maximum spend share |
| Excess inventory | Healthy stock ≥ 4 months of recent demand, total value ≥ $20k | Medium if ≥ $100k, else Low | Pause replenishment, promotions, review reorder levels |
| Attendance | Department attendance < 85% | Medium | Discuss with managers, review scheduling |
| Recruitment | Open roles > 60 days | Low | Refresh postings, interim contractors |

Design choices:

- **Evidence-based, not predictive.** Forward-looking statements are conditional ("if the trend continues…", "simple extrapolation, not a forecast").
- **Thresholds are explicit constants** in code and can be tuned.
- **No fabricated predictions or unsupported claims.** Confidence is High for direct data (stock, invoices, POs) and Medium for trend/anomaly heuristics.
- **Robustness.** Each detector is wrapped so a single failure cannot break the page.

## 8. Reporting methodology

- **Executive summary** is assembled deterministically from KPIs, alerts and recommendations: performance at a glance, highlights, risks, recommended actions, methodology/data note.
- **PDF reports** use ReportLab Platypus: title block, meta line, summary/overview, KPI table, Matplotlib/Seaborn charts, department tables (first 12 rows, up to 9 columns, formatted cells), recommendations (up to 5 relevant to the department), methodology/disclaimer, page footer. Reports are generated from the same BI instance as the dashboard.
- **CSV exports** use UTF-8 with BOM for Excel compatibility.
- **Department tables** are shared between the PDF and the CSV export UI (`department_tables()`).

## 9. Evaluation design

1. **Known-answer validation** — the tiny dataset with hand-computed KPIs is asserted through analytics, BI and assistant answers.
2. **Consistency tests** — assistant tool summaries equal direct analytics results; monthly totals reconcile with annual totals on the full dataset.
3. **Integration tests** — real full-dataset seeding, integrity checks, recommendation scenarios, PDF generation, CSV imports.
4. **UI smoke tests** — Streamlit `AppTest` renders all nine pages, chats with the assistant, logs in with roles, generates a report and follows a deep link.
5. **LLM integration tests** — a fake OpenAI-compatible client verifies schemas, tool calls, tool messages, blocking of unknown tools and failure fallback without network access.
6. **Manual/demo verification** — screenshots captured from the running app; a presentation script with expected numbers (`docs/demo_scenarios.md`).

Results are reported in `docs/evaluation.md`.

## 10. Validity, ethics and limitations

- **Internal validity:** deterministic seed, hand-computed validation values, consistency assertions between dashboard and assistant.
- **External validity:** synthetic data limits generalisation of the *findings* (e.g. "Europe is the top region"), but the *method* is transferable to real ERP data; metric definitions are documented and configurable.
- **Construct validity:** KPIs follow standard definitions (revenue excluding cancellations, COGS from unit cost, net profit after opex); snapshot vs period semantics are explicit.
- **LLM risks:** hallucinated numbers are mitigated by supplying verified results and instructing the model not to compute; SQL injection is eliminated by removing text-to-SQL; provider failure is handled by fallback; demo responses are labelled.
- **Privacy/ethics:** no real personal data; employee names and salaries are synthetic; passwords are hashed; the demo accounts and login hints are clearly marked as academic.
- **Limitations:** no live LLM was evaluated in the delivery environment; no RAG for documents; SQLite is the tested database; the recommendation engine is rule-based rather than learned; imported sales orders do not create invoices or stock movements automatically.
