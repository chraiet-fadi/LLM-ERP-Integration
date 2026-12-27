"""Financial Management page."""
from __future__ import annotations

import streamlit as st

from dashboard import components as ui
from dashboard.data import get_bi, get_bounds
from src import analytics as an
from src import eda
from src.formatting import compact_money, money, number, pct
from src.report_generator import export_csv


def render() -> None:
    ui.page_header(
        "Departments / Finance",
        "Financial Management",
        "Analyse revenue, cost of goods, operating expenses, net profitability and receivables.",
    )
    min_date, max_date = get_bounds()
    if min_date is None or max_date is None:
        ui.empty_state("No financial data available", "Generate the sample ERP database from Data Management.")
        return

    start, end, period_label = ui.date_range_selector("finance", min_date, max_date, default="All time")
    bi = get_bi(start, end)
    fin = bi.finance_kpis()
    monthly = bi.monthly_finance(months=12)
    breakdown = an.expense_breakdown(bi.expenses)
    status_df = an.payment_status_breakdown(bi.invoices)
    aging = an.aging_summary(bi.invoices)
    receivables = an.receivables_table(bi.invoices)
    expenses = bi.expenses
    invoices = bi.invoices

    margin = fin["net_margin_pct"]
    margin_tone = "good" if (margin is not None and margin >= 10) else "warn"
    gross_tone = "good" if (fin["gross_margin_pct"] or 0) >= 40 else "warn"
    cards = [
        {
            "label": "Revenue", "value": compact_money(fin["revenue"]), "icon": "revenue", "accent": "#4F46E5",
            "delta": period_label, "delta_tone": "flat", "note": f"Cost of goods sold {compact_money(fin['cogs'])}",
        },
        {
            "label": "Gross Profit", "value": compact_money(fin["gross_profit"]), "icon": "profit", "accent": "#0D9488",
            "delta": f"{pct(fin['gross_margin_pct'])} gross margin", "delta_tone": gross_tone,
            "note": "Revenue minus cost of goods sold",
        },
        {
            "label": "Operating Expenses", "value": compact_money(fin["opex"]), "icon": "invoice", "accent": "#D97706",
            "delta": f"{pct(fin['opex_ratio_pct'])} of revenue", "delta_tone": "flat",
            "note": f"{number(len(expenses))} expense entries in the period",
        },
        {
            "label": "Net Profit", "value": compact_money(fin["net_profit"]), "icon": "trend", "accent": "#059669",
            "delta": f"{pct(fin['net_margin_pct'])} net margin", "delta_tone": margin_tone,
            "note": f"Total expenses {compact_money(fin['total_expenses'])}",
        },
        {
            "label": "Net Profit Margin", "value": pct(fin["net_margin_pct"]), "icon": "chart", "accent": "#7C3AED",
            "delta": "Internal target: 10% or higher", "delta_tone": margin_tone,
            "note": f"Net profit {compact_money(fin['net_profit'])} on revenue {compact_money(fin['revenue'])}",
        },
        {
            "label": "Outstanding Receivables", "value": compact_money(fin["outstanding"]), "icon": "alert", "accent": "#E11D48",
            "delta": f"{compact_money(fin['overdue_amount'])} overdue", "delta_tone": "bad" if fin["overdue_amount"] > 0 else "good",
            "note": f"{number(fin['overdue_count'])} overdue of {number(fin['invoice_count'])} invoices · collection rate {pct(fin['collection_rate_pct'])}",
        },
    ]
    ui.kpi_grid(cards, columns=3)
    st.caption(
        f"Selected period: {period_label}. Receivables, overdue balances and collection metrics reflect all invoices as of today and are not filtered by the period."
    )

    # ------------------------------------------------------------------ charts
    ui.chart_card(
        "Revenue, operating expenses and net profit",
        eda.fig_revenue_profit_trend(monthly, title=""),
        "Monthly · latest 12 months of the selected period",
        key="fin_trend",
    )
    row = st.columns([1.2, 1], gap="medium")
    with row[0]:
        ui.chart_card("Operating expenses by category", eda.fig_expense_breakdown(breakdown, title=""), "Selected period", key="fin_expenses")
    with row[1]:
        ui.chart_card("Invoice status by amount", eda.fig_payment_status(status_df, title=""), "All invoices as of today", key="fin_payment_status")

    # -------------------------------------------------------------------- tabs
    tab_pl, tab_expenses, tab_receivables = st.tabs(["Profit & loss", "Expense analysis", "Receivables & payments"])

    with tab_pl:
        ui.section("Monthly profit and loss", "Revenue, cost of goods sold, gross profit, operating expenses and net profit by month.")
        table, config = ui.prepare_table(
            monthly,
            columns=["month", "revenue", "cogs", "gross_profit", "opex", "net_profit", "gross_margin_pct", "net_margin_pct", "orders"],
            rename={
                "month": "Month", "revenue": "Revenue", "cogs": "COGS", "gross_profit": "Gross profit",
                "opex": "Operating expenses", "net_profit": "Net profit", "gross_margin_pct": "Gross margin",
                "net_margin_pct": "Net margin", "orders": "Orders",
            },
            money_cols=["Revenue", "COGS", "Gross profit", "Operating expenses", "Net profit"],
            pct_cols=["Gross margin", "Net margin"], int_cols=["Orders"],
        )
        st.download_button("Export profit & loss (CSV)", data=export_csv(monthly), file_name=f"profit_and_loss_{start}_{end}.csv", mime="text/csv", key="fin_pl_download")
        ui.data_table(table, config, height=430, key="fin_pl_table", empty_message="No financial records in the selected period")

    with tab_expenses:
        ui.section("Operating expense analysis", "Expense categories for the selected period, with the largest individual entries.")
        col_a, col_b = st.columns([1, 1.1], gap="medium")
        with col_a:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Expenses by category</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    breakdown,
                    columns=["category", "amount", "transactions", "share_pct"],
                    rename={"category": "Category", "amount": "Amount", "transactions": "Entries", "share_pct": "Share"},
                    money_cols=["Amount"], pct_cols=["Share"], int_cols=["Entries"],
                )
                ui.data_table(table, config, height=420)
        with col_b:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Largest expense entries</div>', unsafe_allow_html=True)
                category_options = ["All categories"] + sorted(expenses["category"].dropna().unique().tolist()) if not expenses.empty else ["All categories"]
                chosen_category = st.selectbox("Filter category", category_options, key="fin_expense_category", label_visibility="collapsed")
                entries = expenses if chosen_category == "All categories" else expenses[expenses["category"] == chosen_category]
                entries = entries.sort_values("amount", ascending=False).head(100)
                table, config = ui.prepare_table(
                    entries,
                    columns=["expense_date", "category", "description", "vendor", "department_name", "amount"],
                    rename={
                        "expense_date": "Date", "category": "Category", "description": "Description",
                        "vendor": "Vendor", "department_name": "Department", "amount": "Amount",
                    },
                    money_cols=["Amount"], date_cols=["Date"],
                )
                ui.data_table(table, config, height=370, empty_message="No expenses recorded in the selected period")
        st.download_button("Export expenses (CSV)", data=export_csv(expenses), file_name=f"expenses_{start}_{end}.csv", mime="text/csv", key="fin_exp_download")

    with tab_receivables:
        ui.section("Receivables & payments", "Open invoices, aging analysis, customer payments and the cash ledger.")
        row_a = st.columns([1, 1], gap="medium")
        with row_a[0]:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Receivables aging</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    aging, rename={"aging_bucket": "Aging bucket", "invoices": "Invoices", "balance": "Balance"},
                    money_cols=["Balance"], int_cols=["Invoices"],
                )
                ui.data_table(table, config, height=230, empty_message="No outstanding receivables")
        with row_a[1]:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Invoice status summary</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    status_df,
                    columns=["status", "invoices", "amount", "paid_amount", "balance"],
                    rename={"status": "Status", "invoices": "Invoices", "amount": "Invoiced", "paid_amount": "Paid", "balance": "Balance"},
                    money_cols=["Invoiced", "Paid", "Balance"], int_cols=["Invoices"],
                )
                ui.data_table(table, config, height=230)

        st.markdown('<div class="section-title-sm" style="margin-top:0.8rem">Outstanding invoices</div>', unsafe_allow_html=True)
        rec_cols = st.columns([1, 1.6, 1.4], vertical_alignment="bottom")
        with rec_cols[0]:
            status_filter = st.selectbox("Status", ["All open invoices", "Overdue", "Unpaid", "Partially Paid"], key="fin_rec_status")
        with rec_cols[1]:
            search = st.text_input("Search customer or invoice", placeholder="e.g. Atlas or INV-2026", key="fin_rec_search")
        view = receivables.copy()
        if status_filter == "Overdue":
            view = view[view["days_overdue"] > 0]
        elif status_filter in ("Unpaid", "Partially Paid"):
            view = view[view["status"] == status_filter]
        if search.strip():
            needle = search.strip().lower()
            view = view[
                view["customer_name"].astype(str).str.lower().str.contains(needle, regex=False)
                | view["invoice_number"].astype(str).str.lower().str.contains(needle, regex=False)
            ]
        with rec_cols[2]:
            st.download_button("Export receivables (CSV)", data=export_csv(view), file_name="outstanding_invoices.csv", mime="text/csv", key="fin_rec_download", width="stretch")
        table, config = ui.prepare_table(
            view.head(300),
            columns=["invoice_number", "customer_name", "region", "invoice_date", "due_date", "amount", "balance", "status", "days_overdue", "aging_bucket"],
            rename={
                "invoice_number": "Invoice", "customer_name": "Customer", "region": "Region", "invoice_date": "Invoice date",
                "due_date": "Due date", "amount": "Invoiced", "balance": "Balance", "status": "Status",
                "days_overdue": "Days overdue", "aging_bucket": "Aging",
            },
            money_cols=["Invoiced", "Balance"], int_cols=["Days overdue"], date_cols=["Invoice date", "Due date"],
        )
        st.caption(f"{len(view):,} open invoice(s) match the filters. Showing up to 300 rows; the CSV export contains all matching rows.")
        ui.data_table(table, config, height=400, key="fin_rec_table", empty_message="No outstanding invoices match the filters")

        with st.expander("Customer payments (latest 100)"):
            payments = bi.payments.head(100) if bi.payments is not None and not bi.payments.empty else None
            table, config = ui.prepare_table(
                payments,
                columns=["payment_date", "invoice_number", "customer_name", "amount", "method", "reference"],
                rename={
                    "payment_date": "Date", "invoice_number": "Invoice", "customer_name": "Customer",
                    "amount": "Amount", "method": "Method", "reference": "Reference",
                },
                money_cols=["Amount"], date_cols=["Date"],
            )
            ui.data_table(table, config, height=300, empty_message="No payments recorded")
        with st.expander("Financial transactions ledger (latest 100)"):
            table, config = ui.prepare_table(
                bi.transactions.head(100) if bi.transactions is not None and not bi.transactions.empty else None,
                columns=["transaction_date", "transaction_type", "category", "amount", "reference_type", "description"],
                rename={
                    "transaction_date": "Date", "transaction_type": "Type", "category": "Category",
                    "amount": "Amount", "reference_type": "Source", "description": "Description",
                },
                money_cols=["Amount"], date_cols=["Date"],
            )
            ui.data_table(table, config, height=300, empty_message="No transactions recorded")
