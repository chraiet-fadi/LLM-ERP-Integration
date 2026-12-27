# Presentation and Demonstration Scenarios

This script walks through a **10–12 minute** live demonstration of NexusERP Intelligence using the synthetic dataset (seed 42, window 2023-01-01 → 2026-11-30). All numbers below were produced by the delivered application; they are deterministic for this seed and window.

## 0. Before the session

```bash
cd LLM-ERP-Integration
source .venv/bin/activate
# Optional clean start (takes ~6 seconds):
python -m database.seed --force
streamlit run app.py
```

- Open **http://localhost:8501** in a modern browser (Chrome/Brave/Edge/Firefox), zoom around 90–100%.
- Confirm the login page shows the demo accounts panel.
- **Offline / no API key:** leave `OPENAI_API_KEY` empty in `.env`. The assistant works in clearly labelled **Demo mode** — ideal for a room without internet.
- **Online LLM:** set `OPENAI_API_KEY` (and optionally `OPENAI_BASE_URL`, `LLM_MODEL`) in `.env`, restart Streamlit, and confirm the sidebar shows "LLM online".
- Have `docs/demo_scenarios.md` and `data/templates/` available if you plan to show CSV import.
- Optional fallback: if the browser or Streamlit misbehaves, show the captured screenshots in `assets/screenshots/`.

## 1. Login and roles (≈1 minute)

1. Show the login screen: brand panel, feature list, demo credentials.
2. Sign in as **`admin` / `admin123`**.
3. Point out the sidebar: navigation, user card, AI mode badge (green "LLM online" or amber "Demo mode - no LLM API key"), database record count.
4. Mention role-based access:
   - `admin` → 9 pages (including Data Management)
   - `manager` → 8 pages (no Data Management)
   - `analyst` → 7 pages (no Reports & Exports, no Data Management)

**Talking point:** "Authentication uses PBKDF2-HMAC-SHA256 hashes; the three demo roles demonstrate page-level permissions. `AUTH_ENABLED=false` can disable login for local testing."

## 2. Executive Dashboard (≈2 minutes)

You are on **Executive Dashboard**, period **All time**.

**Point to the KPI cards:**

| KPI | Value |
|---|---|
| Total Revenue | **$48.17M** · +7.2% vs prior 12 months · 13,673 orders · AOV $3,523 |
| Net Profit | **$3.50M** · 7.3% net margin · gross margin 49.9% |
| Total Orders | 13,673 · 639,811 units · 72 customers |
| Total Employees | 61 · 6 open positions · avg salary $68.6K · attendance 87.8% |
| Inventory Value | **$1.08M** · 6 low · 3 out of stock · turnover 6.6× |
| Pending Purchases | 5 (3 pending + 2 delayed) · $43.8K open value · on-time 73.1% |
| Outstanding Receivables | **$2.01M** · $1.74M overdue · 799 overdue invoices |
| Attendance Rate | 87.8% · 3 new hires in 12 months |

**Show:**

- "Revenue, expenses and net profit" chart — growth and margin trend; note the one-off expense spikes.
- "Revenue by region" donut — Europe 30.2%, North America 28.4%, Middle East 20.0%.
- "Revenue by product category" and "Inventory health" (80 healthy, 6 low, 3 out of stock).
- **Business alerts**: 3 out-of-stock products (Critical), 799 overdue invoices (High), 6 low-stock products (High), unusual Professional Services expense 2025-03 (Medium), 2 declining products (Medium), 2 delayed POs (Medium), thin net profit margin (Medium), 6 open positions (Low).
- **Top recommendations** (first three): restock Portable SSD 1TB, restock Noise-Cancelling Headset, restock Shipping Labels Roll.
- **Recent business activity** table (orders, POs, payments, new hires).

**Talking point:** "Every KPI is computed live from SQLite records. The dashboard, the assistant and the reports all call the same analytics functions — that is why the numbers match."

## 3. AI Business Assistant — the core feature (≈4 minutes)

Click **AI Business Assistant** in the sidebar (or the "Ask the AI Assistant" button).

**Explain the workflow** using the right-hand "How answers are built" panel:
1. Intent detection → 2. validated tool → 3. verified figures → 4. interpretation (LLM or Demo templates) → 5. recommendations and sources.

### Demo sequence

**Q1 (click suggestion or type):** `What are the total sales?`

Expected verified answer:
- Total revenue **$48,174,579** across **13,673** orders (639,811 units)
- Average order value **$3,523**
- Gross profit **$24,014,967** (49.9% gross margin)
- Growth **+7.2%** vs prior 12 months ($13,273,173 → $14,223,640)
- Top product **ERP Core License** ($4,583,964); top region **Europe** ($14,560,999)

Open **"Verified data & calculations"** → monthly table + revenue chart + source tables (`sales_orders`, `sales_order_items`, `products`, `customers`).

**Q2:** `Which products need restocking?`

Expected: **9 records** need replenishment (3 out of stock, 6 at or below reorder level), estimated total cost **$93,081**; e.g. Shipping Labels Roll at WH-Casablanca (0 on hand vs reorder 284 → order 568 units, ~$3,647), Portable SSD 1TB at WH-Casablanca (0 vs 110 → order 220 units, ~$15,466), Noise-Cancelling Headset at WH-Atlanta (0 vs 101 → order 202 units, ~$14,338).

**Q3 (follow-up):** `and by region?` (or click the suggested follow-up `Compare sales between regions.`)

Expected: **Europe** leads with $14,560,999 (30.2%), North America $13,692,695 (28.4%), Middle East $9,631,285 (20.0%), Africa $5,432,350 (11.3%), Asia-Pacific $4,857,250 (10.1%).

**Q4:** `What are the biggest business problems?`

Expected top 5 priorities:
1. **[Critical] Restock Portable SSD 1TB** — 0 units vs reorder 110; demand ~336 units/month; ~$43,387 monthly revenue exposed; order ~220 units (~$15,466) with Atlas Digital Supply.
2. **[Critical] Restock Noise-Cancelling Headset** — 0 units vs reorder 101; ~$14,338.
3. **[Critical] Restock Shipping Labels Roll** — 0 units vs reorder 284; ~$3,647.
4. **[High] Collect overdue customer invoices** — $1,742,473 overdue across 799 invoices; $2,014,030 outstanding; top exposures listed.
5. **[Medium] Address underperforming suppliers** — e.g. LinkPro Cables, EuroOffice Supplies, Mekanika Parts, UrbanFit Contract (grade C/D or rating < 3.5).

Each item shows **Issue / Supporting data / Business impact / Suggested action**.

**Q5:** `Generate an executive summary.`

Expected: cross-module **Executive business overview** — financials ($48,174,579 revenue, $24,014,967 gross profit, $20,516,438 opex, $3,498,528 net profit, 7.3% margin), sales (13,673 orders, +7.2%), inventory ($1,084,478; 6 low, 3 out), workforce (61 employees, $68,574 avg, 87.8% attendance), procurement ($2,410,794; 2 delayed; 73.1% on-time), key alerts and top 3 priorities.

**Q6 (optional):** `Which supplier has the best performance?`

Expected: **CedarCraft Interiors** — 87/100 (grade A), rating 3.9/5, 100% on-time across 15 received orders, $314,727 spend. CloudBridge Software 85/100 (A) follows.

**Q7 (optional):** `Which purchase orders are delayed?`

Expected: **2 orders, $24,051** — PO-2026-0057 from GreenLeaf Paper Co. (120 days late, $10,281) and PO-2026-0064 from Pacific Micro Systems (87 days late, $13,770).

**Q8 (optional, to show graceful handling):** `What is the weather tomorrow?`

Expected: "I could not map that question to one of the ERP analytics tools…" followed by the capabilities/help message. No hallucinated answer.

### Points to make while demonstrating

- **Mode badge** on every answer: `Demo mode · verified analytics` (amber) or `LLM online · model` (green).
- In Demo mode, answers are assembled directly from validated tools; no language model is called, and the notice states this.
- With an API key, the same verified results are passed to the LLM, which may call additional tools via function calling; the model never computes figures and has no SQL tool.
- The **"Verified data & calculations"** panel shows tables, charts and source tables for auditability.
- "Download conversation" exports the transcript as Markdown; "Clear conversation" resets the session.
- Try a filter question: `Show monthly sales growth.` → monthly table/chart, peak and weakest months, change %.
- Try `What is the total inventory value?` → $1,084,478 at cost, $2,269,890 retail, 26,815 units, 54 SKUs, 5 warehouses, turnover 6.57×.

## 4. Department pages (≈2 minutes, pick two or three)

- **Sales Management** — change Region to **Europe** and Category to **Software**; KPIs, charts and tables update. Search a transaction, show the **Export transactions (CSV)** button. Reset filters to "All regions"/"All categories" afterwards.
- **Inventory Management** — show the **Restock alerts** tab (9 records, priorities, estimated cost) and **Stock movements** (latest 500, filter by type Out/In/Adjustment).
- **Financial Management** — show the P&L trend, expense breakdown, and **Receivables & payments** → aging table + outstanding invoices (872 open, $2,014,030).
- **Procurement Management** — supplier scatter (rating vs on-time, bubble size = spend), supplier scorecard, delayed and pending orders, PO register with filters.
- **Human Resources** — department headcount, average salary, attendance donut, recruitment pipeline, employee directory filters.

**Talking point:** "Inventory and workforce are current snapshots; sales, expenses and procurement follow the selected period. Receivables reflect open invoices as of today. The UI states this."

## 5. Reports & Exports (≈1.5 minutes)

1. Open **Reports & Exports**.
2. Department: **Executive**; period **All time**; optionally type a title such as "Board Review".
3. Click **Generate PDF report** (~4 seconds). Show the success message and click **Download PDF report**.
4. Open the PDF: title block, executive summary, KPI table, charts (revenue/profit, expenses, inventory, HR, procurement), detailed tables, recommended actions, methodology/disclaimer, page numbers.
5. Scroll to **Executive summary** (Markdown) — download as `.md`.
6. Under **Analytical tables & CSV exports**, pick a table (e.g. "Top products") and click **Export selected table (CSV)**.
7. Mention the KPI snapshot CSV and that a copy of the PDF is saved under `data/reports/`.

## 6. Data Management (≈1.5 minutes)

Open **Data Management** (admin only).

- **Import CSV tab:** choose *Expenses*, click **Download CSV template**, then upload `data/templates/expenses_template.csv`. Show:
  - preview of valid rows, quality score 100/100, validation "Passed", 2 valid rows;
  - click **Import 2 row(s)** → success message; re-uploading the same file shows "skipped 2 existing or duplicate record(s)".
  - (Optional) upload a file with a bad date or unknown `department_id` to show validation errors blocking the import.
- **Database status tab:** 125,222 records, engine SQLite, data window 2023-01-01 → 2026-11-30, table counts, **all 10 integrity checks OK**.
- **Sample data tab:** explain the synthetic dataset (seed 42, deliberate scenarios), the confirmation checkbox and **Regenerate sample database** (drops and rebuilds everything; use only if you want a clean reset).

## 7. Wrap-up (≈30 seconds)

- **Architecture:** intent detection → 24 validated tools → real DB retrieval → verified figures → optional LLM interpretation via function calling; no LLM-generated SQL.
- **Quality:** 160 automated tests pass (`python -m pytest`), including exact validation KPIs, fake-client function calling, unknown-tool blocking, provider-failure fallback, PDF generation and Streamlit page smoke tests.
- **Deliverables:** full source, synthetic dataset + documentation, notebook, architecture, methodology, evaluation, academic report, screenshots, demo script.
- **Honest limitations:** synthetic data; no live LLM key in the evaluation environment (Demo mode fully verified); no RAG for documents (structured data handled by tools); SQLite tested, PostgreSQL-compatible.

---

## 8. Likely questions and suggested answers

**Q: Why not let the LLM generate SQL?**
A: Text-to-SQL risks wrong joins, hallucinated columns, injection and data modification, and produces inconsistent KPI definitions. Predefined validated tools encode the correct queries and definitions; the LLM only chooses tools and explains results. There is no SQL tool in the registry, and a test confirms a `DROP TABLE` tool request is rejected without touching the database.

**Q: How do you prevent hallucinated numbers?**
A: Every figure is computed by pandas/SQL before the model sees anything. The system prompt forbids inventing or recomputing numbers, the verified JSON results are supplied as authoritative context, and the UI always shows the underlying table and sources. In Demo mode no model is called at all.

**Q: What happens without an API key?**
A: The assistant runs in transparent Demo mode: the same tools produce deterministic Markdown answers, labelled "Demo mode · verified analytics" with a notice that no LLM was called. The mode is shown in the sidebar and on the assistant page.

**Q: How does function calling work here?**
A: The matched tool is pre-run for verified data; the model receives the question, history, verified results and 24 tool schemas. It can request more tools (up to four rounds); each call runs locally through the toolkit and returns a JSON tool message. The model then writes the final answer from those figures. Provider errors fall back to the verified Demo answer.

**Q: Is the data real?**
A: No — it is 100% synthetic, deterministic (seed 42), generated to model a mid-sized distributor with realistic relationships and deliberate scenarios. The README, data documentation, UI and reports state this. The methodology transfers to real ERP data via `DATABASE_URL` and imports.

**Q: Why no RAG?**
A: The ERP questions are structured aggregations where deterministic tools are more accurate than document retrieval. RAG is the natural extension for unstructured documents (contracts, emails, policies), and the architecture has a clear extension point: add a `search_documents` tool with citations in the same function-calling loop.

**Q: How is consistency between the dashboard and the assistant guaranteed?**
A: Both call the same `BusinessIntelligence` / `src.analytics` functions; tests assert that assistant tool summaries equal direct analytics results and that monthly totals reconcile with annual totals.

**Q: What about security?**
A: PBKDF2 password hashes, role-based pages, `.env` ignored by Git, no secrets logged, read-only validated tools, parameter sanitisation, CSV validation, parameterised queries, transactional imports and an error boundary. Demo accounts are for academic use only.

**Q: Scalability?**
A: SQLite and pandas handle ~125k rows in about a second. The data layer is SQLAlchemy-based and PostgreSQL-compatible; for much larger volumes, aggregate queries would move into SQL and the BI layer could be cached or materialised.

## 9. Contingency plan

| Problem | Fallback |
|---|---|
| No internet / no API key | Demo mode works fully; say so explicitly — it is a designed feature |
| LLM key invalid or provider down | The assistant automatically falls back to the verified Demo answer and shows a notice |
| First page slow | The app seeds the database on first launch (~6 s); subsequent loads are cached |
| Wrong/old data after experiments | Data Management → Sample data → tick confirmation → Regenerate sample database, or `python -m database.seed --force` |
| Streamlit/browser issue | Show screenshots in `assets/screenshots/` and the PDF report under `data/reports/` |
| Question not understood | Rephrase or use the suggested-question buttons; the fallback lists capabilities |

## 10. 60-second elevator pitch

"NexusERP Intelligence is an AI-powered ERP analytics platform covering sales, inventory, finance, HR and procurement. Managers ask questions in plain English; the assistant maps each question to validated analytical tools that read the real database, computes every figure in Python, and only then lets an LLM interpret the verified results through function calling — so numbers are never invented and SQL is never generated by the model. It includes dashboards, evidence-based recommendations, PDF/CSV reporting, data quality and import tools, role-based access and 160 passing tests, and it works offline in a clearly labelled Demo mode when no API key is available."
