# Dataset Documentation

## 1. Provenance and licence

**All data in this project is synthetic.** It was generated locally by `database/seed.py` for an academic Master's project. No real company, customer, employee or supplier data is used, and no external dataset was downloaded or copied. The structure is *inspired* by typical ERP schemas (comparable in spirit to Odoo and SAP demo datasets), but every record, name, amount and date is fabricated.

- **Generator:** `database/seed.py` (`python -m database.seed --force`)
- **Reproducibility:** deterministic for `RANDOM_SEED=42` (`numpy.random.default_rng` and `random.Random`)
- **Simulation window:** `DATA_START=2023-01-01` to `DATA_END=2026-11-30` (47 months)
- **Company profile:** "Nexus Manufacturing & Distribution", a mid-sized B2B distributor/manufacturer
- **Currency:** USD
- **Size:** ~125,000 records across 19 tables (~13 MB SQLite database)

> Real datasets were considered (Odoo/SAP sample databases) but rejected for reproducibility, licensing and privacy reasons, and because the AI assistant requires a rich, internally consistent dataset with deliberate business scenarios (stockouts, overdue invoices, delayed deliveries, expense spikes).

## 2. How the data is generated

| Domain | Generator logic |
|---|---|
| Customers (72) | Company names across 5 regions (North America, Europe, Middle East, Africa, Asia-Pacific), 10 industries, credit limits, region-weighted order propensity |
| Products (54) | 6 categories (Electronics, Office Supplies, Furniture, Software, Accessories, Industrial); prices, costs, popularity weights; 4 products trend down, 4 trend up, 3 have deliberately low margins |
| Suppliers (18) | 3 per product category, countries, quality ratings 2.9–4.8, payment terms |
| Sales orders (~14.4k) | Monthly volume grows ~1.05%/month with seasonality (November/December peak); 1–7 line items per order; bulk quantities for office/industrial/accessory items; discounts 0–20%; status mix depends on order age (Completed / Shipped / Pending / Cancelled); 4 "declining" products lose popularity over time, 4 "growth" products gain |
| Invoices (~13.7k) | One invoice per non-cancelled order; payment behaviour depends on invoice age (recent = unpaid/partial, older = mostly paid, a minority overdue or partially paid); payments and cash-ledger transactions are generated for paid/partial invoices |
| Expenses (~570) | 12 monthly categories (payroll scaled by hired employees, rent, utilities, marketing, software, logistics, travel, professional services, maintenance, training, office supplies, insurance) plus 4 deliberate one-off spikes (2024-10 marketing, 2025-03 consulting, 2026-02 freight, 2026-06 compliance) |
| Inventory (89 rows) | Per-product/warehouse snapshot derived from recent 90-day demand; 6 products below reorder level, 3 products out of stock, 3 products deliberately overstocked |
| Stock movements (~13k) | Outbound movements for the last 12 months of sales, inbound movements for received purchase orders, cycle-count adjustments |
| Purchase orders (~350) | 6–9 per month; 1–3 products from the supplier's category; expected lead time 7–28 days; received orders sometimes arrive late; a few recent orders are marked Delayed |
| Employees (64) | 8 departments (Sales 13, Finance 7, HR 5, Operations 10, IT 7, Procurement 6, Marketing 6, Customer Support 10), positions, hire dates 2013–2026, salaries, 57 Active / 4 On Leave / 3 Terminated |
| Attendance (~5.2k) | Weekday records for the last 120 days; Present ~85%, Remote ~8%, Absent ~4%, Leave ~3% |
| Recruitment (26) | Campaigns from 2024–2026 with status, candidates, interviews, offers, hires, budgets |
| Users (3) | Demo accounts with salted PBKDF2 password hashes |

### Deliberate scenarios (for analytics and recommendations)

| Scenario | Products / records |
|---|---|
| Out of stock | Noise-Cancelling Headset, Portable SSD 1TB, Shipping Labels Roll (primary warehouse = 0 units) |
| Low stock | 4K Monitor 27", A4 Copy Paper (500), Hydraulic Valve, Ergonomic Office Chair, Toner Cartridge, Steel Bearing Set |
| Overstocked | Ink Cartridge Set, Filing Cabinet 3-Drawer, Reception Sofa |
| Declining demand | Ink Cartridge Set, Laser Printer, Filing Cabinet 3-Drawer, HDMI Cable 2m |
| Low margin | HDMI Cable 2m, A4 Copy Paper (500), Gel Pen Pack |
| Expense spikes | Marketing 2024-10; Professional Services 2025-03 and 2026-06; Logistics 2026-02 |
| Delayed purchase orders | Recent orders past their expected delivery date |
| Overdue / partial invoices | Mostly recent and mid-age invoices; a few legacy small residuals |
| Long-running open roles | Recruitment campaigns open for more than 60 days |

### Current row counts (seed 42, window 2023-01-01 → 2026-11-30)

| Table | Rows | Table | Rows |
|---|---:|---|---:|
| users | 3 | sales_order_items | 44,786 |
| customers | 72 | inventory | 89 |
| suppliers | 18 | stock_movements | 13,093 |
| departments | 8 | expenses | 568 |
| warehouses | 5 | invoices | 13,673 |
| products | 54 | payments | 15,796 |
| employees | 64 | financial_transactions | 16,364 |
| sales_orders | 14,408 | attendance | 5,209 |
| recruitment | 26 | purchase_orders | 351 |
| purchase_order_items | 635 | **Total** | **125,222** |

Counts may change slightly if `RANDOM_SEED`, `DATA_START` or `DATA_END` are changed.

## 3. Database schema

Primary keys are `id` columns on every table. Foreign keys are enforced in SQLite (`PRAGMA foreign_keys=ON`).

### Sales
- **sales_orders** — `order_number` (unique), `customer_id → customers`, `order_date`, `region`, `status` (Completed / Shipped / Pending / Cancelled), `sales_rep_id → employees`, `payment_terms`
- **sales_order_items** — `order_id → sales_orders` (cascade), `product_id → products`, `quantity`, `unit_price`, `discount_pct`, `line_total`
- **customers** — `name`, `industry`, `region`, `country`, `email`, `phone`, `credit_limit`

### Inventory
- **products** — `sku` (unique), `name`, `category`, `unit_cost`, `unit_price`, `supplier_id → suppliers`, `is_active`
- **warehouses** — `name`, `city`, `country`, `capacity_units`
- **inventory** — `product_id`, `warehouse_id` (unique together), `quantity_on_hand`, `reorder_level`, `max_stock_level`, `last_restocked_at`
- **stock_movements** — `product_id`, `warehouse_id`, `movement_type` (In / Out / Adjustment), `quantity`, `movement_date`, `reference`, `notes`

### Finance
- **expenses** — `expense_date`, `category`, `description`, `amount`, `department_id → departments`, `vendor`
- **invoices** — `invoice_number` (unique), `customer_id`, `order_id`, `invoice_date`, `due_date`, `amount`, `paid_amount`, `status` (Paid / Partially Paid / Unpaid / Overdue)
- **payments** — `invoice_id → invoices`, `payment_date`, `amount`, `method`, `reference`
- **financial_transactions** — `transaction_date`, `transaction_type` (Income / Expense), `category`, `amount`, `reference_type`, `reference_id`, `description` (cash ledger built from payments and expenses)

### Human resources
- **departments** — `name` (unique), `cost_center`, `location`, `budget`
- **employees** — `employee_code` (unique), `full_name`, `email`, `department_id`, `position`, `hire_date`, `salary`, `status` (Active / On Leave / Terminated), `gender`, `manager_id → employees`, `phone`
- **attendance** — `employee_id`, `date` (unique together), `status` (Present / Remote / Absent / Leave), `hours_worked`
- **recruitment** — `job_title`, `department_id`, `opened_date`, `closed_date`, `status` (Open / Closed / On Hold), `candidates_applied`, `interviews`, `offers_made`, `hired_employee_id`, `recruiter`, `budget`

### Procurement
- **suppliers** — `name` (unique), `contact_name`, `email`, `phone`, `country`, `category`, `rating` (1–5), `payment_terms`
- **purchase_orders** — `po_number` (unique), `supplier_id`, `order_date`, `expected_delivery_date`, `actual_delivery_date`, `status` (Pending / Approved / Received / Delayed / Cancelled), `total_amount`, `created_by`
- **purchase_order_items** — `purchase_order_id`, `product_id`, `quantity`, `unit_cost`, `line_total`

### Access control
- **users** — `username` (unique), `password_hash` (PBKDF2-HMAC-SHA256, 120,000 iterations, per-user salt), `role` (admin / manager / analyst), `full_name`

## 4. Files in this folder

| Path | Description |
|---|---|
| `raw/` | Reserved for original raw imports (empty by default) |
| `processed/` | CSV exports of the synthetic dataset for inspection: `customers.csv`, `products.csv`, `suppliers.csv`, `employees.csv`, `inventory.csv`, `expenses.csv`, `sales_orders_flat.csv`, `purchase_orders_flat.csv` |
| `templates/` | CSV import templates (header + sample rows) for the Data Management page: customers, suppliers, products, employees, expenses, sales orders (flat), purchase orders (flat) |
| `reports/` | Generated PDF reports (created at runtime, git-ignored) |
| `logs/` | Application logs (created at runtime, git-ignored) |
| `erp.db` | SQLite database (created by the seed script / app on first launch, git-ignored) |

To refresh the CSV exports: `python -m database.seed --export`.

## 5. Validation dataset (known expected results)

`database/seed.py` also provides `seed_validation_dataset()`, a tiny hand-computed dataset used by the automated tests (`python -m database.seed --validation`):

- 2 customers, 3 products, 2 suppliers, 1 warehouse, 3 employees, 2 departments
- Valid sales: `SO-2024-0001` 200, `SO-2025-0001` 320, `SO-2025-0002` 300; cancelled order `SO-2025-0003` 60
- **Revenue = 820**, orders = 3, units = 27, AOV = 273.33, COGS = 550, gross profit = 270
- 2025: revenue 620, COGS 450, opex 150, **net profit 20** (margin 3.23%)
- Outstanding receivables 300 (one overdue invoice)
- Inventory: 45 units, value **1,250**, 1 low-stock (Product A), 1 out-of-stock (Product B)
- HR: 3 employees, average salary 48,000, attendance 75%
- Procurement: total 730 across 3 POs, 1 pending, 1 delayed, on-time rate 100%

The expected values are stored in `database.seed.VALIDATION_EXPECTED` and asserted in `tests/test_analytics.py` and `tests/test_assistant.py`.

## 6. CSV import formats

The Data Management page supports importing:

| Dataset | Required columns | Unique key / duplicate rule |
|---|---|---|
| Customers | `name`, `industry`, `region`, `country` | `name` |
| Suppliers | `name`, `country`, `category` | `name` |
| Products | `sku`, `name`, `category`, `unit_cost`, `unit_price` | `sku`; optional `supplier_id` must exist |
| Employees | `employee_code`, `full_name`, `email`, `department_id`, `position`, `hire_date`, `salary` | `employee_code`; `department_id` must exist |
| Expenses | `expense_date`, `category`, `description`, `amount` | date + category + amount + description; optional `department_id` must exist |
| Sales orders (flat) | `order_number`, `order_date`, `customer_id`, `region`, `product_id`, `quantity`, `unit_price` | one row per line; existing order numbers skipped; customer/product must exist |
| Purchase orders (flat) | `po_number`, `supplier_id`, `order_date`, `expected_delivery_date`, `product_id`, `quantity`, `unit_cost` | one row per line; existing PO numbers skipped; supplier/product must exist |

Validation checks required columns, data types, positive quantities, non-negative amounts, discount range 0–100, duplicate rows on the natural key and foreign-key existence. Rows that fail validation are rejected with a row-level message; valid files are imported transactionally and duplicate records are skipped. See `src/preprocessing.py` (`IMPORT_SCHEMAS`) and `data/templates/`.

> Note: imported sales orders do not automatically create invoices or stock movements, and imported employees/expenses use auto-generated IDs. Use the full seed for a complete, consistent demonstration dataset.

## 7. PostgreSQL

Set `DATABASE_URL=postgresql+psycopg://user:password@host:5432/erp` and install `psycopg[binary]`. The SQLAlchemy models, queries and seed script are compatible with PostgreSQL; the seed inserts explicit primary keys and then resets the sequences (`_reset_postgres_sequences`). All demonstrations and tests were executed on SQLite.
