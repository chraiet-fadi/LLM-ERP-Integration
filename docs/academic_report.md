# LLM Integration into ERP Systems: An Intelligent Business Intelligence and Decision Support Platform

**Academic report (Master's level) — project report structure (approx. 6–10 pages when formatted)**

**Authors:** [Student 1] and [Student 2]
**Supervisor:** [Supervisor name]
**Academic year:** 2026–2027

---

## Abstract

Enterprise Resource Planning (ERP) systems concentrate operational data across sales, inventory, finance, human resources and procurement, yet extracting insight from them typically requires SQL expertise or familiarity with complex reporting tools. This project designs, implements and evaluates an intelligent business intelligence platform that lets managers query ERP data in natural language. The core architectural decision is to combine Large Language Models (LLMs) with **validated analytical tools** rather than free-form text-to-SQL: a natural-language question is classified into an intent, mapped to one of 24 predefined analytical tools, answered from actual database records with Python/pandas and SQLAlchemy, and only then interpreted by an OpenAI-compatible LLM through function calling. The platform includes a Streamlit web application with nine pages, a Business Intelligence engine, a rule-based recommendation engine, PDF/CSV reporting, CSV ingestion with validation, authentication and role-based access, and a deterministic synthetic ERP dataset of approximately 125,000 records spanning 47 months. Because the LLM is optional, the assistant provides a transparent offline *Demo mode* that assembles answers directly from verified tool results. The system was evaluated with a hand-computed validation dataset, 160 automated tests (all passing), Streamlit application tests, PDF generation checks and a fake OpenAI-compatible client to verify function calling and guardrails without network access. Results show exact agreement between dashboard and assistant figures, correct handling of paraphrased questions, and robust fallback behaviour. The work demonstrates that tool-augmented LLM integration can deliver natural-language access to ERP data without sacrificing numerical accuracy, security or reproducibility.

**Keywords:** ERP, Large Language Models, Business Intelligence, Function Calling, Decision Support, RAG, Streamlit, Python, SQLAlchemy

---

## 1. Introduction

### 1.1 Context

Modern organisations run their core processes in ERP systems. Sales orders, stock movements, invoices, payroll and purchase orders are recorded in interconnected tables that grow continuously. The value of these systems, however, depends on the ability of managers to turn records into decisions: Which products are running out? What is the real net margin? Which customers are paying late? Which suppliers are unreliable?

Traditional Business Intelligence (BI) addresses these questions through dashboards and reports. Dashboards are effective for known questions but rigid for ad-hoc ones; building a new report requires technical skills. Large Language Models (LLMs) offer a natural interface — users ask questions in everyday language — but naively connecting an LLM to a database is risky: the model may hallucinate numbers, generate incorrect SQL, or expose data through unsafe queries.

### 1.2 Problem statement

How can an LLM be integrated into an ERP system so that non-technical users obtain **accurate, traceable and secure** answers to business questions, while the system remains usable without external API credentials for demonstration and testing?

### 1.3 Objectives

1. Design a relational ERP database covering five departments and generate a realistic, reproducible dataset.
2. Implement a data preprocessing, validation and CSV import pipeline.
3. Implement a Business Intelligence engine with accurate KPIs for sales, inventory, finance, HR and procurement.
4. Implement an AI Business Assistant that understands natural-language questions, retrieves verified figures through validated tools, uses LLM function calling for interpretation, and works offline in a clearly labelled Demo mode.
5. Implement a recommendation engine producing evidence-based, actionable suggestions.
6. Build a professional nine-page web application with authentication, interactive charts, reporting (PDF/CSV) and data management.
7. Validate the system with a hand-computed dataset, automated tests, application tests and documentation suitable for academic evaluation.

### 1.4 Contributions

- A **tool-augmented LLM architecture** for ERP analytics where the model never computes figures and never executes SQL.
- A **reusable ERP analytics toolkit** (24 tools) shared by the AI assistant, dashboards, recommendations and reports, guaranteeing consistent numbers.
- A **transparent offline Demo mode** that makes the assistant fully demonstrable and testable without an API key.
- A **deterministic synthetic ERP dataset** with deliberate business scenarios, plus a **hand-verified validation dataset** for testing.
- A **complete, documented web application** with 160 passing tests, screenshots, academic report and presentation scenarios.

---

## 2. Background and related work

### 2.1 ERP and Business Intelligence

ERP systems integrate business processes into a shared data model. Odoo and SAP are widely used examples whose schemas (customers, products, sales orders, invoices, stock, employees, purchase orders) inspired the structure used here. Business Intelligence complements ERP by aggregating and presenting data through KPIs, dashboards and reports. Classic dimensional modelling and KPI frameworks (Kimball & Ross, 2013) inform the metric definitions used in this project: revenue, cost of goods sold, gross and net margin, stock turnover, on-time delivery, attendance rate and others.

### 2.2 LLMs, tool use and retrieval

LLMs such as GPT-class models can reason over text and follow instructions, but they do not reliably perform arithmetic or query databases. Several lines of work address this limitation:

- **Tool use / function calling.** Toolformer (Schick et al., 2023) showed that language models can learn to call external tools; ReAct (Yao et al., 2023) interleaves reasoning with actions; modern OpenAI-compatible APIs expose function calling so that a model can request a function and receive its result.
- **Retrieval-Augmented Generation (RAG).** Lewis et al. (2020) combine a retriever with a generator for knowledge-intensive tasks. RAG is well suited to unstructured documents, but ERP questions are mostly structured aggregations where deterministic queries are more precise.
- **Text-to-SQL.** Letting the model write SQL is flexible but introduces correctness and security risks (wrong joins, hallucinated columns, injection, data modification). Our design deliberately avoids it.

The project therefore adopts **function calling over predefined analytical tools**: the model selects and parameterises tools, while Python/SQL computes every figure. This mirrors the "verified analytics → LLM interpretation" pattern and keeps a deterministic offline path.

---

## 3. Requirements and system architecture

### 3.1 Functional requirements

- Five ERP modules with interconnected records and meaningful analytics.
- Natural-language assistant able to answer sales, inventory, finance, HR, procurement and cross-module questions.
- All numbers computed by Python/SQL; no invented statistics; no arbitrary SQL.
- Recommendation engine with issue, supporting data, impact and action.
- Nine pages: Executive Dashboard, five department pages, AI Assistant, Reports & Exports, Data Management.
- CSV import with validation and duplicate prevention; sample data generation.
- Authentication and role-based access; secure configuration.

### 3.2 Non-functional requirements

Modularity, maintainability, reproducibility, performance on a laptop, security of credentials, graceful error handling, and an offline demonstration mode.

### 3.3 Architecture

The application is organised into four layers (see `docs/architecture.md` for diagrams):

1. **Presentation** — `app.py` and nine Streamlit pages with a custom design system (CSS, KPI cards, Plotly charts, tables, chat UI).
2. **Domain services** — analytics, Business Intelligence facade, preprocessing, EDA, intent detection, analytics toolkit, prompt engineering, LLM assistant, recommendation engine, report generator.
3. **Data access** — SQLAlchemy models, parameterised queries, connection management, authentication.
4. **Configuration** — environment-driven settings for database, LLM, authentication and dataset window.

The key data flow for a question is:

```
question → normalisation & entity/date extraction → intent rule matching
        → validated tool → database retrieval → pandas analytics
        → [LLM interpretation with verified context, function calling]
        → answer + verified data panel + sources + recommendations
```

The **dashboard, assistant tools, recommendations and reports all consume the same `BusinessIntelligence`/`analytics` functions**, so consistency is guaranteed by construction and asserted by tests.

### 3.4 Database schema

Nineteen tables were designed with primary keys, foreign keys, unique constraints and indexes:

- **Sales:** customers, sales_orders, sales_order_items
- **Inventory:** products, warehouses, inventory, stock_movements
- **Finance:** expenses, invoices, payments, financial_transactions
- **HR:** departments, employees, attendance, recruitment
- **Procurement:** suppliers, purchase_orders, purchase_order_items
- **Access:** users

The schema is compatible with SQLite (used for the demonstration) and PostgreSQL (via `DATABASE_URL`).

---

## 4. Data and methodology

### 4.1 Synthetic dataset

Because no suitable public dataset provides five integrated ERP modules with deliberate business scenarios, a deterministic synthetic dataset was generated by `database/seed.py` (seed 42). The simulation covers 1 January 2023 to 30 November 2026 and produces about 125,000 records:

| Table group | Volume |
|---|---|
| Sales orders / lines | 14,408 / 44,786 |
| Invoices / payments / ledger entries | 13,673 / 15,796 / 16,364 |
| Purchase orders / lines | 351 / 635 |
| Stock movements / inventory rows | 13,093 / 89 |
| Expenses / attendance / recruitment | 568 / 5,209 / 26 |
| Master data | 72 customers, 54 products, 18 suppliers, 64 employees, 8 departments, 5 warehouses |

Generation logic includes growth (~1.05%/month), seasonality (November/December peak), product-specific trends (four declining, four growth products), bulk quantities for selected categories, discounting, invoice payment behaviour by age, monthly expenses with four one-off spikes, inventory derived from recent demand, supplier lead times and late deliveries, and attendance patterns. Deliberate scenarios — six low-stock products, three out-of-stock products, three overstocked products, three low-margin products, overdue invoices, delayed purchase orders, aged open roles — ensure the recommendation engine has meaningful signals.

All data is explicitly **synthetic**. A separate, tiny **validation dataset** with hand-computed KPIs (revenue 820, net profit 20, inventory value 1,250, etc.) is used for automated tests.

### 4.2 Preprocessing and CSV ingestion

The preprocessing module provides inspection (missing values, duplicates, types), IQR outlier detection, cleaning (trimming, empty-row and duplicate removal), a 0–100 quality score, schema validation (required columns, types, positive quantities, non-negative amounts, discount range, duplicates, foreign keys) and transactional import with duplicate skipping. Flat sales and purchase-order files are grouped into headers and lines. Templates are downloadable from the Data Management page.

### 4.3 KPI definitions

All metrics are computed from actual records with pandas. Important definitions:

- **Revenue** = Σ line_total of sales order lines excluding cancelled orders.
- **COGS** = Σ quantity × product unit cost; **gross profit** = revenue − COGS.
- **Net profit** = revenue − COGS − operating expenses; **net margin** = net profit ÷ revenue.
- **Growth** = latest 12 months vs previous 12 months around the reference date.
- **Inventory value** = Σ quantity_on_hand × unit_cost (current snapshot); **stock turnover** = latest 12-month COGS ÷ inventory value.
- **Outstanding receivables** = Σ (amount − paid_amount) of open invoices as of today; **overdue** = open invoice past its due date.
- **On-time delivery** = received purchase orders delivered on/before the expected date ÷ received orders; **delayed** = orders currently in status Delayed.
- **Supplier score** = 60% quality rating (rating/5×100) + 40% on-time rate.
- **Attendance rate** = (Present + Remote) ÷ attendance records (last 120 days).

Snapshot (inventory, workforce, receivables) versus period-filtered (sales, expenses, procurement) semantics are applied consistently in the dashboard and the assistant.

### 4.4 AI assistant methodology

**Intent detection.** Questions are normalised and matched against 26 ordered rule groups (specific before general). Entity extraction identifies region, category, product, supplier, department, result limit and metric; a date parser handles rolling periods ("last 6 months"), calendar periods ("this year", "last quarter", "YTD"), explicit years, quarters and ranges. Relative periods are anchored to the latest data date. A follow-up ("and by region?") is combined with the previous question when the standalone question does not match.

**Validated tools.** Twenty-four tools cover sales, inventory, finance, HR, procurement, cross-module overview, recommendations and help. Each returns a Markdown narrative (offline mode), a structured summary, a table, an optional chart, source tables and follow-ups. Arguments are filtered to each tool's signature; unknown tools are rejected.

**LLM interpretation.** In online mode, the matched tool is pre-run so verified results exist; the model receives a strict system prompt, recent history, the verified JSON payload and the tool schemas, with `tool_choice="auto"`. Up to four tool-call rounds are executed; results are appended as `tool` messages. The prompt forbids inventing or recomputing numbers, writing SQL, or presenting predictions as facts, and requires a source line. On any exception, the assistant falls back to the verified Demo answer with a visible notice.

**Offline Demo mode.** Without an API key, the tool's deterministic narrative is returned, clearly labelled as Demo mode with a notice that no model was called. The same numbers and tables are shown in both modes.

**Why not RAG?** ERP questions here are structured; deterministic tools are more accurate than document retrieval. RAG is left as an extension for unstructured documents, via a document-search tool in the same function-calling loop.

### 4.5 Recommendation engine

Twelve rule-based detectors produce recommendations containing issue, supporting data, business impact and suggested action, sorted by severity (Critical/High/Medium/Low) and impact. Detectors cover restocking, overdue receivables, delayed POs, expense anomalies (monthly category ≥ 1.6× trailing 3-month average), net margin below 10%, declining products (≥ 20% drop over a 3-month window), low-margin products (< 20% margin, revenue ≥ $5k), underperforming suppliers (grade C/D or rating < 3.5), supplier concentration (≥ 25% of spend), excess inventory (≥ 4 months of cover, value ≥ $20k), department attendance below 85% and open roles older than 60 days. Forward-looking statements are conditional.

---

## 5. Implementation

### 5.1 Technology stack

Python 3.12, Streamlit 1.69, pandas 3.1, NumPy 2.5, SQLAlchemy 2.1, SQLite, OpenAI Python SDK 3.x (OpenAI-compatible), Plotly 7.3, Matplotlib 3.11, Seaborn 0.13, ReportLab 5.2, pytest 9.2, python-dotenv. All dependencies are listed in `requirements.txt`; the environment is a standard Python virtual environment.

### 5.2 Web application

The Streamlit application provides nine pages with a custom CSS design system (dark navy sidebar, light canvas, indigo accent, KPI cards, pills, alert rows, recommendation cards, login hero). Pages:

1. **Executive Dashboard** — eight KPI cards (revenue, net profit, orders, employees, inventory value, pending purchases, receivables, attendance), revenue/expense/profit trend, regional donut, category bar, inventory health, business alerts, top recommendations, recent activity.
2. **Sales Management** — KPIs, trend, regional/category/product/customer analytics, transaction register with search/status filters and CSV export.
3. **Inventory Management** — stock KPIs, warehouse/status charts, position tables, restock recommendations, stock movement history.
4. **Financial Management** — P&L KPIs and trend, expense analysis, invoice status, receivables aging, outstanding invoices, payments and ledger.
5. **Human Resources** — workforce KPIs, department headcount/salary, attendance status, recruitment pipeline, employee directory.
6. **Procurement Management** — purchase KPIs, spend trend, PO status, supplier scatter and scores, open orders, PO register.
7. **AI Business Assistant** — chat interface, mode badge, suggested questions by module, "how answers are built" panel, verified-data expanders, follow-up buttons, conversation export/clear.
8. **Reports & Exports** — report builder (department, period, title, options), PDF download, executive summary, KPI snapshot, table previews and CSV exports.
9. **Data Management** — CSV upload with preview, quality report, validation, import; database status and integrity checks; sample data regeneration.

Authentication supports three roles with page-level permissions; sessions are held server-side; sign-out clears chat/report/import state. A deep-link mechanism (`?page=...`, `?ask=...`) supports shareable bookmarks and the screenshot pipeline.

### 5.3 Reports

The report generator produces a Markdown executive summary and a ReportLab PDF per department: branded title block, period, summary/overview, KPI table, Matplotlib/Seaborn charts, formatted data tables, recommendations and methodology note. CSV exports use UTF-8 with BOM. A full-dataset Finance PDF is over 100 KB; the Executive report is about 330 KB.

### 5.4 Security and reliability

Secrets are read from environment variables and `.env` is ignored by Git. Passwords are stored as PBKDF2-HMAC-SHA256 hashes with per-user salts. The assistant has no SQL execution tool; arguments are sanitised; unknown tools are rejected. CSV imports are validated and transactional; database errors and page failures are logged and surfaced gracefully. The demo accounts and login hints are explicitly marked as academic.

---

## 6. Evaluation

### 6.1 Automated tests

`python -m pytest` produced **160 passed in 24.71 s** on Python 3.12.3. Test cases are distributed as follows: database 14, preprocessing 18, analytics 23, assistant 79, recommendations 6, reports 15, application 5. No tests were skipped or failed.

The assistant suite includes 29 intent-routing cases, 12 date-parsing cases and 22 answer checks with verified figures, plus online-mode tests with a fake OpenAI-compatible client. The application suite uses Streamlit's `AppTest` to render all nine pages without exceptions, exercise the assistant chat, generate a PDF report, follow a deep link, and log in as admin and analyst with role-appropriate navigation.

### 6.2 Validation dataset

Table 1 compares hand-computed expected values with the system output.

| KPI | Expected | Actual |
|---|---:|---:|
| Revenue | 820.00 | 820.00 |
| Orders / units | 3 / 27 | 3 / 27 |
| Average order value | 273.33 | 273.33 |
| COGS / gross profit | 550.00 / 270.00 | 550.00 / 270.00 |
| Growth (ref 2025-06-30) | 210.0% | 210.0% |
| 2025 revenue / COGS / opex | 620 / 450 / 150 | 620 / 450 / 150 |
| 2025 net profit / margin | 20.00 / 3.23% | 20.00 / 3.23% |
| Outstanding receivables | 300.00 | 300.00 |
| Inventory units / value | 45 / 1,250.00 | 45 / 1,250.00 |
| Low / out-of-stock products | 1 / 1 | 1 / 1 |
| Employees / average salary | 3 / 48,000 | 3 / 48,000 |
| Attendance rate | 75.0% | 75.0% |
| Procurement total / POs | 730.00 / 3 | 730.00 / 3 |
| Pending / delayed POs | 1 / 1 | 1 / 1 |
| On-time delivery | 100.0% | 100.0% |

The assistant's answers were checked for the same figures (e.g. "$820", "$40", "$1,250", "$48,000", "94/100", "PO-2025-0002").

### 6.3 Full dataset results

On the complete synthetic dataset (seed 42, 125,222 records):

- **Sales:** revenue $48,174,579 from 13,673 orders (AOV $3,523, 639,811 units), gross margin 49.85%, growth +7.16%; top product ERP Core License ($4,583,964), top region Europe ($14,560,999).
- **Inventory:** $1,084,478 at cost, 26,815 units, 54 SKUs, 5 warehouses, turnover 6.57×; 6 low-stock and 3 out-of-stock products.
- **Finance:** operating expenses $20,516,438, net profit $3,498,528 (7.26%), outstanding receivables $2,014,030 across 872 invoices, overdue $1,742,473 across 799 invoices, collection rate 95.82%.
- **HR:** 61 employees, 8 departments, average salary $68,574, monthly payroll $348,583, attendance 87.75%, 6 open positions.
- **Procurement:** $2,410,794 purchase value across 339 orders, 3 pending, 2 delayed, on-time delivery 73.05%, average lead time 18.2 days; best supplier CedarCraft Interiors (87/100, grade A).
- **Alerts:** 8 (out-of-stock critical, overdue invoices high, low stock high, delayed POs medium, expense spike medium, declining products medium, thin margin medium, open positions low).
- **Recommendations (limit 20):** 14 items including restocking three out-of-stock products, collecting overdue receivables, addressing underperforming suppliers, reviewing low-margin and declining products, reviewing two expense spikes, improving net margin, escalating delayed orders, attendance, excess stock and aged recruitment campaigns.

### 6.4 LLM integration tests

With a fake OpenAI-compatible client, the tests verified that tool schemas are sent, verified context is included, requested tools are executed and returned as tool messages, the final model text is preserved, unknown tools (including a `DROP TABLE` attempt) are blocked without touching the database, and provider failures fall back to the verified Demo answer with a notice. A live provider call was not executed because no API key was available; Demo mode was fully exercised and is clearly labelled.

### 6.5 Performance

Seeding takes 5–7 s; loading the full BI snapshot takes about 1.2 s (cached per period in the UI); offline assistant answers take 0.9–1.6 s; PDF generation takes 0.5–4.6 s depending on charts and dataset size; the full test suite runs in about 25–34 s.

### 6.6 Screenshots

Ten real screenshots (login, overview, assistant, five department pages, reports, data management) were captured from the running application via headless Brave and Chrome DevTools Protocol; DOM readiness and chat content were checked programmatically.

---

## 7. Discussion

### 7.1 Findings

- **Accuracy:** every validated KPI matched hand-computed values; the dashboard, assistant and reports share one computation path.
- **Robustness of intent handling:** the rule-based router handled all 29 required questions and common paraphrases, extracted filters (region, category, department, supplier, product), parsed rolling and calendar dates, and resolved short follow-ups using history.
- **Safety:** removing text-to-SQL eliminated the main injection and hallucination surface; the unknown-tool test demonstrated that a malicious tool request cannot alter data.
- **Offline demonstrability:** the Demo mode made the assistant usable and testable without credentials, while keeping the online path ready for any OpenAI-compatible provider.
- **Actionability:** the recommendation engine surfaced realistic, evidence-backed priorities that changed with the underlying data.

### 7.2 Limitations

1. No live LLM was evaluated in this environment; only the fake-client path and Demo mode were tested.
2. Data is synthetic, so business findings are illustrative; the method, not the specific numbers, is transferable.
3. The recommendation engine is rule-based and threshold-driven; it does not learn from outcomes.
4. RAG for unstructured documents was not implemented; structured ERP data is better served by tools.
5. SQLite is the tested database; PostgreSQL compatibility is implemented but not exercised here.
6. Imported sales/purchase orders do not auto-generate invoices, payments or stock movements.
7. Screenshots were verified programmatically rather than visually by the authoring model.
8. The single-process Streamlit cache must be cleared after imports (handled automatically).

### 7.3 Threats to validity

- *Internal:* deterministic seed and hand-computed validation reduce risk; tests cover edge cases (empty data, invalid imports, unknown tools, provider failure).
- *External:* synthetic data and a fixed demo company limit generalisation of findings; metric definitions and thresholds are explicit and configurable.
- *Construct:* KPI definitions follow standard practice and are documented; snapshot vs period semantics are explicit.
- *Conclusion:* LLM integration is verified at the protocol level (function calling, context, fallback), not with a live model.

---

## 8. Conclusion and future work

This project delivered a complete, working LLM-enhanced ERP business intelligence platform. The central contribution is an architecture in which natural-language questions are answered through **validated analytical tools**, with the LLM used only for interpretation through function calling, and a deterministic offline Demo mode for reproducibility. The application integrates five ERP departments, a Business Intelligence engine, a recommendation engine, PDF/CSV reporting, CSV data management and role-based authentication, and is backed by 160 passing tests, a hand-verified validation dataset, real screenshots and complete documentation.

Future work includes: (1) evaluating the online path with several live models and comparing answer quality; (2) adding RAG over documents (contracts, supplier emails, policies) as an additional tool with citations; (3) replacing rule-based recommendations with learned models while keeping explanations; (4) forecasting tools (demand, cash flow) with uncertainty reporting; (5) PostgreSQL deployment with migrations (Alembic) and multi-user persistence; (6) richer import pipelines that create invoices and stock movements automatically; and (7) user feedback capture to evaluate usefulness in a real organisation.

---

## References

1. Kimball, R., & Ross, M. (2013). *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling* (3rd ed.). Wiley.
2. Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., … Kiela, D. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*.
3. Schick, T., Dwivedi-Yu, J., Dessì, R., Raileanu, R., Lomeli, M., Zettlemoyer, L., Cancedda, N., & Scialom, T. (2023). Toolformer: Language Models Can Teach Themselves to Use Tools. *Advances in Neural Information Processing Systems 36 (NeurIPS 2023)*.
4. Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). ReAct: Synergizing Reasoning and Acting in Language Models. *International Conference on Learning Representations (ICLR 2023)*.
5. OpenAI. Function calling guide. https://platform.openai.com/docs/guides/function-calling
6. Streamlit Documentation. https://docs.streamlit.io
7. SQLAlchemy Documentation. https://docs.sqlalchemy.org
8. Odoo Documentation. https://www.odoo.com/documentation
9. SAP Help Portal. https://help.sap.com
10. ReportLab User Guide. https://docs.reportlab.com
11. pandas Documentation. https://pandas.pydata.org/docs
12. Plotly Python Documentation. https://plotly.com/python

---

## Appendix A — Running the project

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m database.seed --force
streamlit run app.py
```

Demo accounts: `admin/admin123`, `manager/manager123`, `analyst/analyst123`.

## Appendix B — Repository map

- `app.py`, `dashboard/` — web application
- `database/` — models, queries, seed, security
- `src/` — analytics, BI, preprocessing, EDA, AI assistant, tools, recommendations, reports
- `tests/` — 160 automated tests
- `docs/` — architecture, methodology, evaluation, this report, demo scenarios, screenshots
- `data/` — dataset documentation, CSV exports, templates
- `notebooks/exploratory_analysis.ipynb` — exploratory analysis notebook
- `assets/screenshots/` — real application screenshots
