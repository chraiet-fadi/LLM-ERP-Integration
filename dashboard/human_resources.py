"""Human Resources page."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from dashboard import components as ui
from dashboard.data import get_bi
from src import analytics as an
from src import eda
from src.formatting import compact_money, money, number, pct
from src.report_generator import export_csv


def render() -> None:
    ui.page_header(
        "Departments / People",
        "Human Resources",
        "Understand workforce composition, salary structure, attendance patterns and recruitment activity.",
    )
    bi = get_bi()
    if bi.employees.empty:
        ui.empty_state("No employee data available", "Generate the sample ERP database from Data Management.")
        return

    hr = bi.hr_kpis()
    dept_table = an.employees_by_department(bi.employees, bi.attendance)
    attendance = an.attendance_summary(bi.attendance)
    recruitment = an.recruitment_summary(bi.recruitment)

    cards = [
        {
            "label": "Total Employees", "value": number(hr["total_employees"]), "icon": "users", "accent": "#4F46E5",
            "delta": f"{hr['active_employees']} active · {hr['on_leave']} on leave", "delta_tone": "flat",
            "note": f"{hr['terminated']} terminated records excluded",
        },
        {
            "label": "Departments", "value": number(hr["departments"]), "icon": "chart", "accent": "#0EA5E9",
            "delta": f"{hr['new_hires_12m']} new hires in 12 months", "delta_tone": "flat",
            "note": "Functional departments with employees",
        },
        {
            "label": "Average Salary", "value": compact_money(hr["avg_salary"]), "icon": "profit", "accent": "#7C3AED",
            "delta": f"Median {compact_money(hr['median_salary'])}", "delta_tone": "flat",
            "note": "Annual gross salary, excluding terminated staff",
        },
        {
            "label": "Monthly Payroll", "value": compact_money(hr["monthly_payroll"]), "icon": "invoice", "accent": "#D97706",
            "delta": f"{compact_money(hr['annual_payroll'])} annualised", "delta_tone": "flat",
            "note": "Sum of employee salaries divided by 12",
        },
        {
            "label": "Attendance Rate", "value": pct(hr["attendance_rate"]), "icon": "attendance", "accent": "#059669",
            "delta": f"{pct(hr['remote_share_pct'])} remote work", "delta_tone": "good" if (hr["attendance_rate"] or 0) >= 86 else "warn",
            "note": f"{number(hr['attendance_records'])} records in the last 120 days",
        },
        {
            "label": "Open Positions", "value": number(hr["open_positions"]), "icon": "search", "accent": "#E11D48",
            "delta": f"{hr['total_openings']} recruitment campaigns", "delta_tone": "flat",
            "note": "Campaigns with status Open",
        },
    ]
    ui.kpi_grid(cards, columns=3)
    st.caption("Workforce, attendance and recruitment figures are current snapshots and are not affected by date filters on other pages.")

    # ------------------------------------------------------------------ charts
    row1 = st.columns([1.15, 1.15], gap="medium")
    with row1[0]:
        ui.chart_card("Employees by department", eda.fig_headcount(dept_table, title=""), "Current headcount", key="hr_headcount")
    with row1[1]:
        ui.chart_card("Average salary by department", eda.fig_salary_by_department(dept_table, title=""), "Annual gross salary", key="hr_salary")
    row2 = st.columns([1, 1], gap="medium")
    with row2[0]:
        ui.chart_card("Attendance records by status", eda.fig_attendance_status(attendance["by_status"], title=""), "Last 120 days", key="hr_attendance")
    with row2[1]:
        ui.chart_card("Recruitment campaigns by status", eda.fig_recruitment_status(recruitment["by_status"], title=""), "All recorded campaigns", key="hr_recruitment")

    # -------------------------------------------------------------------- tabs
    tab_workforce, tab_attendance, tab_recruitment = st.tabs(["Workforce", "Attendance", "Recruitment"])

    with tab_workforce:
        ui.section("Department overview", "Headcount, salary range and attendance rate by department.")
        table, config = ui.prepare_table(
            dept_table,
            columns=["department_name", "headcount", "avg_salary", "total_salary", "min_salary", "max_salary", "attendance_rate_pct"],
            rename={
                "department_name": "Department", "headcount": "Employees", "avg_salary": "Average salary",
                "total_salary": "Total salary", "min_salary": "Minimum", "max_salary": "Maximum",
                "attendance_rate_pct": "Attendance rate",
            },
            money_cols=["Average salary", "Total salary", "Minimum", "Maximum"], pct_cols=["Attendance rate"], int_cols=["Employees"],
        )
        st.download_button("Export department summary (CSV)", data=export_csv(dept_table), file_name="hr_by_department.csv", mime="text/csv", key="hr_dept_download")
        ui.data_table(table, config, height=330)

        ui.section("Employee directory", "Search and filter employee records.")
        employees = bi.employees.copy()
        employees["tenure_years"] = ((pd.Timestamp(date.today()) - employees["hire_date"]).dt.days / 365.25).round(1)
        filter_cols = st.columns([1, 1, 1.8], vertical_alignment="bottom")
        with filter_cols[0]:
            dept_options = ["All departments"] + sorted(employees["department_name"].unique().tolist())
            chosen_dept = st.selectbox("Department", dept_options, key="hr_filter_dept")
        with filter_cols[1]:
            status_options = ["All statuses"] + sorted(employees["status"].unique().tolist())
            chosen_status = st.selectbox("Status", status_options, key="hr_filter_status")
        with filter_cols[2]:
            search = st.text_input("Search name, code or position", placeholder="e.g. Amina or EMP-0012", key="hr_search")
        view = employees
        if chosen_dept != "All departments":
            view = view[view["department_name"] == chosen_dept]
        if chosen_status != "All statuses":
            view = view[view["status"] == chosen_status]
        if search.strip():
            needle = search.strip().lower()
            mask = (
                view["full_name"].astype(str).str.lower().str.contains(needle, regex=False)
                | view["employee_code"].astype(str).str.lower().str.contains(needle, regex=False)
                | view["position"].astype(str).str.lower().str.contains(needle, regex=False)
            )
            view = view[mask]
        table, config = ui.prepare_table(
            view.sort_values("full_name"),
            columns=["employee_code", "full_name", "department_name", "position", "hire_date", "tenure_years", "salary", "status"],
            rename={
                "employee_code": "Employee ID", "full_name": "Name", "department_name": "Department",
                "position": "Position", "hire_date": "Hire date", "tenure_years": "Tenure (years)",
                "salary": "Salary", "status": "Status",
            },
            money_cols=["Salary"], date_cols=["Hire date"],
        )
        st.caption(f"{len(view):,} employee(s) match the filters.")
        st.download_button("Export employee directory (CSV)", data=export_csv(view), file_name="employees.csv", mime="text/csv", key="hr_emp_download")
        ui.data_table(table, config, height=430, key="hr_emp_table", empty_message="No employees match the filters")

    with tab_attendance:
        ui.section("Attendance analysis", "Attendance rate and status distribution over the last 120 days.")
        ui.insight(
            "Attendance summary",
            f"Attendance rate is <b>{pct(attendance['rate_pct'])}</b> across <b>{number(attendance['records'])}</b> records. "
            f"Average hours worked on attended days: <b>{attendance['avg_hours'] if attendance['avg_hours'] is not None else 'n/a'}</b>. "
            f"Remote work accounts for <b>{pct(attendance['remote_share_pct'])}</b> of records. "
            "Attendance rate = (Present + Remote) / total records.",
            tone="info", icon_name="attendance",
        )
        st.write("")
        col_a, col_b = st.columns([1.2, 1], gap="medium")
        with col_a:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Attendance by department</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    attendance["by_department"],
                    columns=["department_name", "records", "attendance_rate_pct", "avg_hours"],
                    rename={
                        "department_name": "Department", "records": "Records",
                        "attendance_rate_pct": "Attendance rate", "avg_hours": "Avg hours",
                    },
                    pct_cols=["Attendance rate"], int_cols=["Records"],
                )
                ui.data_table(table, config, height=330)
        with col_b:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Records by status</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    attendance["by_status"],
                    rename={"status": "Status", "records": "Records", "share_pct": "Share"},
                    pct_cols=["Share"], int_cols=["Records"],
                )
                ui.data_table(table, config, height=330)
        st.download_button("Export attendance by department (CSV)", data=export_csv(attendance["by_department"]), file_name="attendance_by_department.csv", mime="text/csv", key="hr_att_download")

    with tab_recruitment:
        ui.section("Recruitment overview", "Pipeline activity across all recorded recruitment campaigns.")
        close_text = f"{recruitment['avg_time_to_close_days']:.1f} days" if recruitment["avg_time_to_close_days"] is not None else "n/a"
        ui.insight(
            "Recruitment pipeline",
            f"<b>{recruitment['total']}</b> campaigns: <b>{recruitment['open']}</b> open, <b>{recruitment['closed']}</b> closed, "
            f"<b>{recruitment['on_hold']}</b> on hold. <b>{number(recruitment['candidates'])}</b> candidates, "
            f"<b>{number(recruitment['interviews'])}</b> interviews, <b>{number(recruitment['offers'])}</b> offers and "
            f"<b>{number(recruitment['hires'])}</b> hires. Average time to close: <b>{close_text}</b>.",
            tone="info", icon_name="users",
        )
        st.write("")
        col_a, col_b = st.columns([1, 1.2], gap="medium")
        with col_a:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Recruitment by department</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    recruitment["by_department"],
                    columns=["department_name", "roles", "open_roles", "candidates", "hires"],
                    rename={
                        "department_name": "Department", "roles": "Campaigns", "open_roles": "Open",
                        "candidates": "Candidates", "hires": "Hires",
                    },
                    int_cols=["Campaigns", "Open", "Candidates", "Hires"],
                )
                ui.data_table(table, config, height=320)
        with col_b:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Campaigns</div>', unsafe_allow_html=True)
                campaigns = bi.recruitment.copy() if not bi.recruitment.empty else bi.recruitment
                status_choice = st.selectbox("Status", ["All statuses"] + sorted(campaigns["status"].unique().tolist()) if not campaigns.empty else ["All statuses"], key="hr_rec_status", label_visibility="collapsed")
                if status_choice != "All statuses" and not campaigns.empty:
                    campaigns = campaigns[campaigns["status"] == status_choice]
                table, config = ui.prepare_table(
                    campaigns,
                    columns=["job_title", "department_name", "opened_date", "closed_date", "status", "candidates_applied", "interviews", "offers_made", "budget"],
                    rename={
                        "job_title": "Role", "department_name": "Department", "opened_date": "Opened",
                        "closed_date": "Closed", "status": "Status", "candidates_applied": "Candidates",
                        "interviews": "Interviews", "offers_made": "Offers", "budget": "Budget",
                    },
                    money_cols=["Budget"], int_cols=["Candidates", "Interviews", "Offers"],
                    date_cols=["Opened", "Closed"],
                )
                ui.data_table(table, config, height=320, key="hr_rec_table", empty_message="No recruitment campaigns recorded")
        st.download_button("Export recruitment campaigns (CSV)", data=export_csv(bi.recruitment), file_name="recruitment.csv", mime="text/csv", key="hr_rec_download")
