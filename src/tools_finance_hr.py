"""Finance and human-resources analytics tools (validated, read-only)."""
from __future__ import annotations

from typing import Any

from src import analytics as an
from src.formatting import money, number, pct
from src.query_engine import (
    ToolResult,
    _bar_chart,
    _clamp_int,
    _line_chart,
    _parse_date,
    _pie_chart,
    _records,
)
from src.tools_base import _filter_text, _period


class FinanceHRTools:
    # ---------------------------------------------------------------- finance
    def finance_summary(self, start_date: Any = None, end_date: Any = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        bi = self._bi(start, end)
        finance = bi.finance_kpis()
        monthly = bi.monthly_finance(months=12)
        period = _period(start, end)
        result_word = "Net profit" if finance["net_profit"] >= 0 else "Net loss"
        lines = [f"**Financial summary** for {period}:", ""]
        lines.append(f"- **Revenue:** {money(finance['revenue'])}")
        lines.append(
            f"- **Cost of goods sold:** {money(finance['cogs'])} - **Gross profit:** {money(finance['gross_profit'])} "
            f"({pct(finance['gross_margin_pct'])} gross margin)"
        )
        lines.append(f"- **Operating expenses:** {money(finance['opex'])} ({pct(finance['opex_ratio_pct'])} of revenue)")
        lines.append(f"- **{result_word}:** {money(abs(finance['net_profit']))} ({pct(finance['net_margin_pct'])} net margin)")
        lines.append(
            f"- **Receivables:** {money(finance['outstanding'])} outstanding, of which {money(finance['overdue_amount'])} "
            f"is overdue across {finance['overdue_count']} invoices"
        )
        if finance["revenue"] == 0:
            lines.extend(["", "No revenue was recorded in this period, so margins are not meaningful."])
        return ToolResult(
            tool="finance_summary", title="Financial summary", narrative="\n".join(lines),
            summary={**finance, "period": period},
            table=monthly[["month", "revenue", "cogs", "gross_profit", "opex", "net_profit", "net_margin_pct"]] if not monthly.empty else None,
            table_title="Monthly profit and loss (latest 12 months)",
            chart=_line_chart(monthly["month"], monthly["net_profit"], "Net profit", "Month", "Net profit (USD)") if not monthly.empty else None,
            sources=["sales_orders", "sales_order_items", "products", "expenses", "invoices"],
            follow_ups=["What are the highest expenses?", "Show outstanding payments.", "Calculate the profit margin."],
        )

    def expense_breakdown(self, limit: int = 8, start_date: Any = None, end_date: Any = None, department: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        limit = _clamp_int(limit, 1, 20, 8)
        bi = self._bi(start, end)
        expenses = an.filter_by_date(bi.expenses_all, "expense_date", start, end)
        if department and not expenses.empty:
            expenses = expenses[expenses["department_name"].astype(str).str.lower() == department.lower()]
        breakdown = an.expense_breakdown(expenses)
        period = _period(start, end)
        filters = _filter_text(department=department)
        if breakdown.empty:
            return ToolResult(
                tool="expense_breakdown", title="Expense breakdown",
                narrative=f"No operating expenses were recorded for {period}{filters}.",
                summary={"total": 0.0, "categories": [], "period": period}, table=None,
                sources=["expenses", "departments"], follow_ups=["What is the company's net profit?"],
            )
        total = float(breakdown["amount"].sum())
        top = breakdown.iloc[0]
        lines = [
            f"Operating expenses totalled **{money(total)}** for {period}{filters} across {number(len(expenses))} transactions. "
            f"The largest category was **{top['category']}** at {money(top['amount'])} ({pct(top['share_pct'])} of the total).",
            "", f"**Largest expense categories**{filters}:", "",
        ]
        for row in breakdown.head(limit).itertuples():
            lines.append(f"- **{row.category}:** {money(row.amount)} ({pct(row.share_pct)}) across {number(row.transactions)} transaction(s)")
        return ToolResult(
            tool="expense_breakdown", title="Expense breakdown", narrative="\n".join(lines),
            summary={
                "total": round(total, 2), "top_category": str(top["category"]), "top_amount": float(top["amount"]),
                "categories": _records(breakdown, limit), "period": period,
            },
            table=breakdown.head(limit), table_title="Operating expenses by category",
            chart=_bar_chart(breakdown.head(limit)["amount"], breakdown.head(limit)["category"], "Expenses", "h", "Amount (USD)", "Category"),
            sources=["expenses", "departments"],
            follow_ups=["What is the company's net profit?", "What are the highest expenses?"],
        )

    def outstanding_invoices(self, limit: int = 10) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 10)
        bi = self._bi()
        receivables = an.receivables_table(bi.invoices)
        if receivables.empty:
            return ToolResult(
                tool="outstanding_invoices", title="Outstanding receivables",
                narrative="There are no outstanding customer invoices - every invoice is fully paid.",
                summary={"outstanding": 0.0, "open_invoices": 0, "overdue_amount": 0.0, "overdue_count": 0},
                table=None, sources=["invoices", "customers", "payments"],
                follow_ups=["What is the company's net profit?"],
            )
        total_open = float(receivables["balance"].sum())
        overdue = receivables[receivables["days_overdue"] > 0]
        overdue_amount = float(overdue["balance"].sum())
        oldest = overdue.sort_values("days_overdue", ascending=False).iloc[0] if not overdue.empty else None
        lines = [
            f"**{money(total_open)}** is outstanding across **{len(receivables)}** open invoices. "
            f"Of this, **{money(overdue_amount)}** is overdue across {len(overdue)} invoice(s).",
            "",
        ]
        if oldest is not None:
            lines.append(
                f"The oldest overdue item is **{oldest['invoice_number']}** from **{oldest['customer_name']}**: "
                f"{money(oldest['balance'])} outstanding, {int(oldest['days_overdue'])} days past due."
            )
            lines.append("")
        top_balances = receivables.sort_values("balance", ascending=False).head(limit)
        lines.append(f"**Largest outstanding balances** (top {len(top_balances)}):")
        lines.append("")
        for row in top_balances.itertuples():
            status = "overdue" if row.days_overdue > 0 else "current"
            due_text = row.due_date.strftime("%d %b %Y") if hasattr(row.due_date, "strftime") else str(row.due_date)
            lines.append(f"- **{row.customer_name}** - {row.invoice_number}: {money(row.balance)} ({status}, due {due_text})")
        aging = an.aging_summary(bi.invoices)
        return ToolResult(
            tool="outstanding_invoices", title="Outstanding receivables", narrative="\n".join(lines),
            summary={
                "outstanding": round(total_open, 2), "open_invoices": int(len(receivables)),
                "overdue_amount": round(overdue_amount, 2), "overdue_count": int(len(overdue)),
                "oldest_invoice": str(oldest["invoice_number"]) if oldest is not None else None,
                "oldest_days_overdue": int(oldest["days_overdue"]) if oldest is not None else 0,
                "rows": _records(top_balances, limit),
            },
            table=top_balances, table_title="Largest outstanding customer invoices",
            chart=_pie_chart(aging["aging_bucket"].tolist(), aging["balance"].tolist(), "Receivables aging") if not aging.empty else None,
            sources=["invoices", "customers", "payments"],
            follow_ups=["What is the company's net profit?", "What are the biggest business problems?"],
        )

    # --------------------------------------------------------------------- HR
    def _hr_data(self, department: str | None = None):
        bi = self._bi()
        employees = bi.employees
        attendance = bi.attendance
        recruitment = bi.recruitment
        if department:
            employees = employees[employees["department_name"].astype(str).str.lower() == department.lower()]
            attendance = attendance[attendance["department_name"].astype(str).str.lower() == department.lower()]
            recruitment = recruitment[recruitment["department_name"].astype(str).str.lower() == department.lower()]
        return bi, employees, attendance, recruitment

    def hr_summary(self, department: str | None = None) -> ToolResult:
        bi, employees, attendance, recruitment = self._hr_data(department)
        kpi = an.kpi_hr(employees, attendance, recruitment, as_of=bi.as_of)
        by_department = an.employees_by_department(employees, attendance)
        filters = _filter_text(department=department)
        lines = [
            f"**Workforce summary** (current snapshot){filters}: **{number(kpi['total_employees'])} employees** "
            f"({kpi['active_employees']} active, {kpi['on_leave']} on leave; {kpi['terminated']} terminated records) across {kpi['departments']} department(s).",
            "",
            f"- **Average salary:** {money(kpi['avg_salary'])} (median {money(kpi['median_salary'])}); monthly payroll {money(kpi['monthly_payroll'])}",
            f"- **Attendance rate:** {pct(kpi['attendance_rate'])} across {number(kpi['attendance_records'])} recent records"
            + (f" ({pct(kpi['remote_share_pct'])} remote)" if kpi["remote_share_pct"] is not None else ""),
            f"- **Recruitment:** {kpi['open_positions']} open position(s) out of {kpi['total_openings']} campaign(s)",
            f"- **Recent hires:** {kpi['new_hires_12m']} in the last 12 months",
        ]
        if kpi["total_employees"] == 0:
            lines.extend(["", "No employees match this scope."])
        return ToolResult(
            tool="hr_summary", title="Workforce summary", narrative="\n".join(lines),
            summary={**kpi, "department": department},
            table=by_department, table_title="Workforce by department",
            chart=_bar_chart(by_department["headcount"], by_department["department_name"], "Employees", "h", "Headcount", "Department") if not by_department.empty else None,
            sources=["employees", "departments", "attendance", "recruitment"],
            follow_ups=["How many employees work in each department?", "What is the average salary?", "What is the attendance rate?"],
        )

    def employees_by_department(self, department: str | None = None) -> ToolResult:
        bi, employees, attendance, _ = self._hr_data(department)
        table = an.employees_by_department(employees, attendance)
        filters = _filter_text(department=department)
        if table.empty:
            return ToolResult(
                tool="employees_by_department", title="Employees by department",
                narrative=f"No employees match this scope{filters}.",
                summary={"rows": []}, table=None, sources=["employees", "departments", "attendance"],
                follow_ups=["What is the average salary?"],
            )
        total = int(table["headcount"].sum())
        top = table.iloc[0]
        share = top["headcount"] / total * 100.0 if total else None
        lines = [
            f"**{top['department_name']}** has the largest headcount with **{int(top['headcount'])} employees** "
            f"({pct(share)} of the {total} employees in scope).",
            "",
        ]
        for row in table.itertuples():
            lines.append(
                f"- **{row.department_name}:** {int(row.headcount)} employees ({pct(row.headcount / total * 100.0 if total else None)}), "
                f"average salary {money(row.avg_salary)}, attendance {pct(row.attendance_rate_pct)}"
            )
        return ToolResult(
            tool="employees_by_department", title="Employees by department", narrative="\n".join(lines),
            summary={
                "total_employees": total, "top_department": str(top["department_name"]),
                "top_headcount": int(top["headcount"]), "rows": _records(table),
            },
            table=table, table_title="Headcount, salary and attendance by department",
            chart=_bar_chart(table["headcount"], table["department_name"], "Employees", "h", "Headcount", "Department"),
            sources=["employees", "departments", "attendance"],
            follow_ups=["What is the average salary?", "What is the attendance rate?", "What are the open positions?"],
        )

    def salary_analysis(self, department: str | None = None) -> ToolResult:
        bi, employees, attendance, _ = self._hr_data(department)
        employed = employees[employees["status"] != "Terminated"] if not employees.empty else employees
        table = an.employees_by_department(employees, attendance)
        filters = _filter_text(department=department)
        if employed.empty:
            return ToolResult(
                tool="salary_analysis", title="Salary analysis",
                narrative=f"No employee salary records match this scope{filters}.",
                summary={"employees": 0, "rows": []}, table=None, sources=["employees", "departments"],
                follow_ups=["How many employees work in each department?"],
            )
        avg_salary = float(employed["salary"].mean())
        median_salary = float(employed["salary"].median())
        total_payroll = float(employed["salary"].sum())
        lines = [
            f"The average salary is **{money(avg_salary)}** per year (median {money(median_salary)}) across "
            f"**{len(employed)} employees**{filters}. Total annual payroll is {money(total_payroll)}, or {money(total_payroll / 12.0)} per month.",
            "",
        ]
        if len(table) > 1:
            highest = table.sort_values("avg_salary", ascending=False).iloc[0]
            lowest = table.sort_values("avg_salary", ascending=True).iloc[0]
            lines.append(f"- **Highest-paying department:** {highest['department_name']} (average {money(highest['avg_salary'])})")
            lines.append(f"- **Lowest-paying department:** {lowest['department_name']} (average {money(lowest['avg_salary'])})")
            lines.append("")
        for row in table.sort_values("avg_salary", ascending=False).itertuples():
            lines.append(
                f"- **{row.department_name}:** average {money(row.avg_salary)}, range {money(row.min_salary)} to {money(row.max_salary)}, "
                f"{int(row.headcount)} employee(s)"
            )
        return ToolResult(
            tool="salary_analysis", title="Salary analysis", narrative="\n".join(lines),
            summary={
                "employees": int(len(employed)), "avg_salary": round(avg_salary, 2),
                "median_salary": round(median_salary, 2), "annual_payroll": round(total_payroll, 2),
                "monthly_payroll": round(total_payroll / 12.0, 2), "rows": _records(table), "department": department,
            },
            table=table, table_title="Salary statistics by department",
            chart=_bar_chart(table["avg_salary"], table["department_name"], "Average salary", "h", "Average salary (USD)", "Department") if not table.empty else None,
            sources=["employees", "departments"],
            follow_ups=["How many employees work in each department?", "What is the average salary?", "What is the attendance rate?"],
        )

    def attendance_summary(self, department: str | None = None) -> ToolResult:
        bi, _, attendance, _ = self._hr_data(department)
        summary = an.attendance_summary(attendance)
        filters = _filter_text(department=department)
        if summary["records"] == 0:
            return ToolResult(
                tool="attendance_summary", title="Attendance summary",
                narrative=f"No attendance records are available for this scope{filters}.",
                summary={"records": 0}, table=None, sources=["attendance", "employees", "departments"],
                follow_ups=["How many employees work in each department?"],
            )
        by_status = summary["by_status"]
        status_map = dict(zip(by_status["status"], by_status["share_pct"]))
        by_department = summary["by_department"]
        lines = [
            f"The attendance rate is **{pct(summary['rate_pct'])}** across **{number(summary['records'])} recent records**{filters}"
            + (f", with {pct(summary['remote_share_pct'])} of records worked remotely." if summary["remote_share_pct"] is not None else "."),
            "",
            f"- **Present:** {pct(status_map.get('Present'))} - **Remote:** {pct(status_map.get('Remote'))} - "
            f"**Absent:** {pct(status_map.get('Absent'))} - **Leave:** {pct(status_map.get('Leave'))}",
        ]
        if summary["avg_hours"] is not None:
            lines.append(f"- **Average hours worked** on attended days: {summary['avg_hours']:.1f}")
        if not by_department.empty:
            highest = by_department.sort_values("attendance_rate_pct", ascending=False).iloc[0]
            lowest = by_department.sort_values("attendance_rate_pct", ascending=True).iloc[0]
            lines.append(f"- **Highest attendance:** {highest['department_name']} ({pct(highest['attendance_rate_pct'])})")
            lines.append(f"- **Lowest attendance:** {lowest['department_name']} ({pct(lowest['attendance_rate_pct'])})")
        return ToolResult(
            tool="attendance_summary", title="Attendance summary", narrative="\n".join(lines),
            summary={
                "records": summary["records"], "rate_pct": summary["rate_pct"], "avg_hours": summary["avg_hours"],
                "remote_share_pct": summary["remote_share_pct"], "by_status": _records(by_status),
                "by_department": _records(by_department), "department": department,
            },
            table=by_department, table_title="Attendance by department",
            chart=_pie_chart(by_status["status"].tolist(), by_status["records"].tolist(), "Attendance records"),
            sources=["attendance", "employees", "departments"],
            follow_ups=["How many employees work in each department?", "What is the average salary?"],
        )

    def recruitment_summary(self, department: str | None = None) -> ToolResult:
        bi, _, _, recruitment = self._hr_data(department)
        summary = an.recruitment_summary(recruitment)
        filters = _filter_text(department=department)
        if summary["total"] == 0:
            return ToolResult(
                tool="recruitment_summary", title="Recruitment summary",
                narrative=f"No recruitment campaigns are recorded for this scope{filters}.",
                summary={"total": 0}, table=None, sources=["recruitment", "departments", "employees"],
                follow_ups=["How many employees work in each department?"],
            )
        by_status = summary["by_status"]
        by_department = summary["by_department"]
        open_roles = recruitment[recruitment["status"] == "Open"]
        open_text = ", ".join(f"{row.job_title} ({row.department_name})" for row in open_roles.head(5).itertuples())
        lines = [
            f"There are **{summary['total']} recruitment campaigns**{filters}: {summary['open']} open, {summary['closed']} closed and {summary['on_hold']} on hold.",
            "",
            f"- **Candidates:** {number(summary['candidates'])} - **Interviews:** {number(summary['interviews'])} - "
            f"**Offers:** {number(summary['offers'])} - **Hires:** {number(summary['hires'])}",
        ]
        if summary["avg_time_to_close_days"] is not None:
            lines.append(f"- **Average time to close:** {summary['avg_time_to_close_days']:.1f} days")
        if open_text:
            lines.extend(["", f"**Open roles:** {open_text}{' and others' if len(open_roles) > 5 else ''}."])
        return ToolResult(
            tool="recruitment_summary", title="Recruitment summary", narrative="\n".join(lines),
            summary={
                "total": summary["total"], "open": summary["open"], "closed": summary["closed"],
                "on_hold": summary["on_hold"], "candidates": summary["candidates"], "interviews": summary["interviews"],
                "offers": summary["offers"], "hires": summary["hires"],
                "avg_time_to_close_days": summary["avg_time_to_close_days"],
                "by_status": _records(by_status), "by_department": _records(by_department),
            },
            table=by_department, table_title="Recruitment by department",
            chart=_bar_chart(by_status["status"], by_status["roles"], "Roles", "v", "Status", "Roles") if not by_status.empty else None,
            sources=["recruitment", "departments", "employees"],
            follow_ups=["How many employees work in each department?", "What is the average salary?"],
        )
