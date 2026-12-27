# Testing and Evaluation Results

> All results below were produced by actually executing the code in the delivered environment on **27 December 2026**. Nothing is projected or assumed.

## 1. Environment

| Component | Version |
|---|---|
| Operating system | Linux (Linux Mint) |
| Python | 3.12.3 |
| Streamlit | 1.69.0 |
| pandas | 3.1.2 |
| NumPy | 2.5.5 |
| SQLAlchemy | 2.1.10 |
| openai (SDK) | 3.76.1 |
| Plotly | 7.3.0 |
| Matplotlib | 3.11.2 |
| Seaborn | 0.13.2 |
| ReportLab | 5.2.0 |
| pytest | 9.2.0 |
| python-dotenv | 1.2.5 |
| websockets | 17.4 (screenshot tooling) |
| Pillow | 13.0.0 (screenshot tooling) |
| Database | SQLite (file `data/erp.db`, ~13 MB) |
| LLM | None configured → Demo mode; function-calling path tested with a fake OpenAI-compatible client |

## 2. Automated test results

**Command:** `python -m pytest`

```
........................................................................ [ 45%]
........................................................................ [ 90%]
................                                                         [100%]
160 passed in 24.71s
```

| Test file | Test cases | Focus |
|---|---:|---|
| `tests/test_database.py` | 14 | Schema/tables, counts, relationships, FK enforcement, seed idempotency, full-dataset volume, integrity checks, database summary, invoice overdue logic, password hashing, authentication, roles |
| `tests/test_preprocessing.py` | 18 | Inspection, IQR outliers, cleaning, quality score, missing columns, invalid dates/amounts/quantities, duplicates, FK violations, unknown columns, customer/sales/expense/PO imports, duplicate skipping, templates, CSV loading limits |
| `tests/test_analytics.py` | 23 | Exact sales/inventory/finance/HR/procurement KPIs, breakdowns, monthly series, alerts, anomalies, profitability, declining products, overstock, empty inputs, BI consistency, full-dataset sanity and monthly reconciliation |
| `tests/test_assistant.py` | 79 | 29 intent-routing cases, entity extraction, 12 date-parsing cases, 22 verified-answer checks, unknown question, greeting/help, input validation, follow-up resolution, consistency with dashboard, tool registry/schemas, parameter sanitisation, blocking unknown tools, JSON payload, verified numbers, date filters, LLM availability, online function-calling flow, unknown tool blocking in online mode, provider-failure fallback, online greeting |
| `tests/test_recommendations.py` | 6 | Structure/completeness of recommendations, restock details, finance/procurement/HR cases, ordering/limit, DataFrame conversion, full-dataset scenario coverage |
| `tests/test_reports.py` | 15 | Executive summary content, KPI table, department tables, department overviews, CSV/Markdown exports, PDF for all six departments, PDF with charts, full-dataset PDF, PDF persistence |
| `tests/test_app.py` | 5 | All 9 pages render via Streamlit `AppTest` without exceptions/errors, assistant chat in-app, report generation in-app, deep link, login + role-based navigation (admin and analyst) |
| **Total** | **160** | |

No tests were skipped, xfailed or deselected.

## 3. Validation dataset: expected vs actual

Hand-computed expectations (`database.seed.VALIDATION_EXPECTED`) versus results returned by the analytics engine, the BI facade and the assistant tools:

| KPI | Expected | Actual | Verified by |
|---|---:|---:|---|
| Total revenue (valid orders) | 820.00 | 820.00 | `test_sales_kpis_exact`, assistant answer |
| Orders | 3 | 3 | same |
| Units sold | 27 | 27 | same |
| Average order value | 273.33 | 273.33 | same |
| COGS | 550.00 | 550.00 | same |
| Gross profit | 270.00 | 270.00 | same |
| Gross margin | 32.93% | 32.93% | same |
| Revenue growth (ref 2025-06-30) | 210.0% | 210.0% | same |
| 2025 revenue | 620.00 | 620.00 | `test_sales_kpis_period_filter`, `test_finance_kpis_2025` |
| 2025 COGS | 450.00 | 450.00 | same |
| 2025 operating expenses | 150.00 | 150.00 | same |
| 2025 net profit | 20.00 | 20.00 | same |
| 2025 net margin | 3.23% | 3.23% | same |
| Outstanding receivables | 300.00 | 300.00 | `test_finance_kpis_exact` |
| Overdue invoices | 1 (300.00) | 1 (300.00) | same |
| Inventory units | 45 | 45 | `test_inventory_kpis_exact` |
| Inventory value at cost | 1,250.00 | 1,250.00 | same |
| Low-stock / out-of-stock products | 1 / 1 | 1 / 1 | same |
| Employees | 3 | 3 | `test_hr_kpis_exact` |
| Average salary | 48,000.00 | 48,000.00 | same |
| Monthly payroll | 12,000.00 | 12,000.00 | same |
| Attendance rate | 75.0% | 75.0% | same |
| Procurement total | 730.00 | 730.00 | `test_procurement_kpis_exact` |
| Purchase orders | 3 | 3 | same |
| Pending / delayed POs | 1 / 1 | 1 / 1 | same |
| On-time delivery | 100.0% | 100.0% | same |
| Best supplier score | 94 (Supplier One) | 94 (Supplier One, grade A) | `test_supplier_performance_exact` |

The assistant's natural-language answers were additionally checked for these figures: total sales **$820**, top product **Product B ($420)**, region **North America ($520)**, inventory value **$1,250**, restock cost **$650**, net profit **$40**, margin **4.9%**, expenses **$230**, outstanding **$300**, average salary **$48,000**, supplier score **94/100**, procurement **$730**, delayed order **PO-2025-0002**.

## 4. Full synthetic dataset verification

| Check | Result |
|---|---|
| Records generated | 125,222 across 19 tables |
| Seed time | 5–7 s (SQLite) |
| Data window | 2023-01-01 → 2026-11-30 |
| Integrity checks (10) | All OK (no orphan records, duplicates, negative stock or overpaid invoices) |
| Revenue reconciliation | Monthly revenue sum = annual revenue (44,786 lines; 735 cancelled orders excluded) |
| Deterministic seeding | Re-running without `--force` returns `skipped`; counts unchanged |
| Key figures (seed 42) | Revenue $48,174,579 · net profit $3,498,528 (7.26%) · orders 13,673 · AOV $3,523 · growth +7.16% |
| Inventory | $1,084,478 at cost · 26,815 units · 6 low-stock, 3 out-of-stock products · turnover 6.57× |
| Finance | Opex $20,516,438 · outstanding $2,014,030 across 872 invoices · overdue $1,742,473 across 799 invoices · collection rate 95.82% |
| HR | 61 employees · 8 departments · average salary $68,574 · monthly payroll $348,583 · attendance 87.75% · 6 open positions |
| Procurement | $2,410,794 purchase value · 339 orders · 3 pending · 2 delayed · on-time 73.05% · average lead time 18.2 days |
| Alerts generated | 8 (Critical out-of-stock, High overdue invoices, High low-stock, High/Medium delayed POs, Medium expense spike, Medium declining products, Medium thin margin, Low open positions) |
| Recommendations generated | 14 with limit 20: 3 restock (Critical), overdue receivables, underperforming suppliers, low-margin products, declining products, two expense spikes, net margin, delayed POs, attendance, excess inventory, long-running recruitment |
| Assistant offline answer checks | 22 questions on validation data + 10 questions on full data manually inspected; all contained the expected verified figures |

## 5. Application verification (Streamlit `AppTest` and live server)

`tests/test_app.py` executes the real `app.py` through Streamlit's testing framework:

- All nine pages rendered with **0 exceptions and 0 `st.error` elements** (Executive Dashboard, AI Business Assistant, Sales Management, Inventory Management, Financial Management, Human Resources, Procurement Management, Reports & Exports, Data Management).
- Assistant chat: entering "What are the total sales?" produced a user message, an assistant answer containing **$820**, a Demo-mode label and a "Verified data & calculations" expander.
- Reports page: clicking "Generate PDF report" produced a success message and a download button without errors.
- Deep link `?page=Sales Management` opened the requested page.
- Login: wrong password was rejected with an error; `admin/admin123` authenticated and exposed 9 navigation pages; `analyst/analyst123` authenticated with 7 pages (no Reports & Exports, no Data Management).

**Live server:** `streamlit run app.py` served HTTP 200 at `http://localhost:8501`; the full-dataset page walkthrough (via AppTest against `data/erp.db`) showed 0 exceptions across all pages, with page reruns between 0.02 s and 0.90 s using the cached BI instance.

**PDF reports:** `build_pdf_report` was executed for all six departments on the validation dataset and for Finance on the full dataset; all outputs start with `%PDF-` and contain the expected pages. The full-dataset Finance report with charts exceeds 100 KB; the Executive report with charts is ~330 KB.

**Screenshots:** ten screenshots were captured from the running application via headless Brave + Chrome DevTools Protocol (`scripts/capture_screenshots.py`), waiting for the expected page title, no Streamlit spinners and, for the assistant, at least three chat messages:

| File | Size | Capture target |
|---|---:|---|
| `login.png` | 426 KB | Auth-enabled login page |
| `overview.png` | 334 KB | Executive Dashboard, full dataset |
| `assistant.png` | 370 KB | AI Business Assistant after "Give me a complete business performance analysis." |
| `sales.png` | 242 KB | Sales Management |
| `inventory.png` | 268 KB | Inventory Management |
| `finance.png` | 251 KB | Financial Management |
| `hr.png` | 222 KB | Human Resources |
| `procurement.png` | 285 KB | Procurement Management |
| `reports.png` | 381 KB | Reports & Exports |
| `data_management.png` | 164 KB | Data Management |

## 6. LLM integration verification

No live provider key was available in the evaluation environment. The online path was verified with a **fake OpenAI-compatible client** (`tests/test_assistant.py`):

| Scenario | Verified behaviour |
|---|---|
| Tool schemas sent | First request includes 24 function schemas with `type: object` parameters and descriptions; `tool_choice="auto"` |
| Verified context | System message contains "VERIFIED ANALYTICS RESULTS" and the pre-computed figures (e.g. `"revenue": 820.0`) |
| Tool call execution | Model requests `top_products(limit=2)` → tool runs against the validation database → second request contains a `tool` message with the JSON payload ("Product B", `"tool": "top_products"`) |
| Final answer | Model text returned as-is; response mode `online`, model name preserved, `tools_used = ["sales_summary", "top_products"]`, both results attached |
| Unknown tool blocked | Model requests `execute_sql` with `DROP TABLE sales_orders` → rejected as `unknown_tool`; `sales_orders` row count unchanged (4) |
| Provider failure | Simulated exception → response mode `demo-fallback`, error recorded, notice shown, verified answer with **$820** returned |
| Greeting without tools | Model answers directly; no tool pre-run; response mode `online` |
| Offline override | `LLM_MODE=offline` disables LLM use even when a key is present |

**Status:** the OpenAI-compatible integration code path is implemented and tested; live-model behaviour depends on the provider/model configured in `.env` and was not executed here. Demo mode is fully functional and clearly labelled.

## 7. Performance measurements

| Operation | Measured |
|---|---|
| Seed full database | 4.8–5.6 s |
| `BusinessIntelligence` load (full data) | 1.0–1.3 s |
| Page rerun with cached BI | 0.02–0.9 s |
| Offline assistant answer (single tool) | 0.9–1.6 s (mostly BI load) |
| Executive PDF with charts (full data) | ~4.6 s |
| Department PDFs (validation data) | 0.5–1.5 s each |
| Test suite (160 tests, including full seed, PDFs and AppTest) | 24.7–34.1 s across runs |

## 8. Requirement coverage

| Requirement | Status | Evidence |
|---|---|---|
| Five ERP modules with relational data | Done | 19 tables, 125k synthetic records, FK integrity tests |
| CSV import with validation and duplicate prevention | Done | `src/preprocessing.py`, Data Management page, 18 tests |
| Data cleaning, missing/duplicate/outlier detection, quality report | Done | `src/preprocessing.py`, quality report UI, tests |
| EDA and charts from actual records | Done | `src/eda.py` (18 Plotly + 7 static), notebook, dashboards |
| BI KPIs for all modules | Done | `src/analytics.py`, exact validation tests |
| Natural-language assistant with verified numbers | Done | 24 tools, 79 assistant tests, verified-data panel |
| No arbitrary LLM SQL; predefined tools | Done | No SQL tool; unknown-tool test blocks `DROP TABLE` |
| Offline demo mode with clear labelling | Done | Demo mode badge + notice in every answer; sidebar status |
| Function calling / tool calling | Done | `_online_response` loop; fake-client tests |
| Recommendations with issue, data, impact, action | Done | 12 detectors, validation + full-dataset tests |
| Nine professional pages | Done | AppTest walkthrough, screenshots |
| PDF and CSV exports | Done | `src/report_generator.py`, 15 report tests, in-app report test |
| Authentication and roles | Done | PBKDF2, 3 roles, login/role tests |
| Error handling, logging, input validation | Done | Error boundary, fallback, logging config, validation tests |
| Automated tests | Done | 160 passed |
| Documentation and deliverables | Done | README, docs/, data/README, notebook, screenshots |

## 9. Limitations observed during evaluation

1. **No live LLM call** was made; only the fake-client path and Demo mode were exercised. The first real call requires a valid key, model name and network access.
2. **Screenshot inspection:** screenshots were verified programmatically (DOM readiness, expected title, chat message count, file size, colour statistics) rather than by visual inspection by the authoring model.
3. **Synthetic data realism:** a small number of legacy invoices remain partially paid for a long period, creating small residual balances in the 90+ days bucket. This is intentional to exercise aging logic but is not typical of a real company.
4. **CSV imports** create sales orders/items or purchase orders/items but do not automatically create corresponding invoices, payments or stock movements; the full seed should be used for a complete demo dataset.
5. **Single-process caching:** `st.cache_resource` caches per server process; after importing data the cache is cleared explicitly.
6. **SQLite** was the only database exercised; PostgreSQL compatibility is implemented and documented but not tested in this environment.
7. **Broken environment:** `matplotlib` uses the `Agg` backend (required for Streamlit/PDF); the notebook displays Plotly figures and a Seaborn heatmap.

## 10. Demonstration checklist

- [x] Database seeded and integrity checks pass
- [x] Login works for admin / manager / analyst with role-based pages
- [x] Executive dashboard KPIs, charts, alerts, recommendations, activity
- [x] All department pages render and filter
- [x] AI assistant answers all sample questions with verified figures
- [x] Verified-data panel shows tables and sources
- [x] Demo mode label visible; LLM mode switch documented
- [x] Recommendations show issue, evidence, impact, action
- [x] PDF report generated and downloaded; CSV exports work
- [x] Data Management validation, quality report and sample regeneration
- [x] `pytest` → 160 passed
- [x] Screenshots captured from the running application
