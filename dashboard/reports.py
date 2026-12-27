"""Reports & Exports page."""
from __future__ import annotations

from datetime import date

import streamlit as st

from dashboard import components as ui
from dashboard.data import get_bi, get_bounds
from src.report_generator import (
    DEPARTMENTS,
    build_pdf_report,
    department_tables,
    export_csv,
    export_markdown,
    generate_executive_summary,
    kpi_table,
    save_pdf_report,
)


def render() -> None:
    ui.page_header(
        "Output / Reporting",
        "Reports & Exports",
        "Generate a polished PDF report, an executive summary and CSV exports for any department and period.",
    )
    min_date, max_date = get_bounds()
    if min_date is None or max_date is None:
        ui.empty_state("No data available for reporting", "Generate the sample ERP database from Data Management.")
        return

    with st.container(border=True):
        st.markdown('<div class="section-title-sm">Report builder</div>', unsafe_allow_html=True)
        start, end, period_label = ui.date_range_selector("reports", min_date, max_date, default="All time")
        cols = st.columns([1.05, 1.65, 1.0, 0.85, 1.05], vertical_alignment="bottom")
        with cols[0]:
            department = st.selectbox("Department", DEPARTMENTS, key="report_department")
        with cols[1]:
            title = st.text_input("Report title (optional)", placeholder="e.g. Q3 2026 Executive Review", key="report_title")
        with cols[2]:
            include_recommendations = st.checkbox("Include recommendations", value=True, key="report_include_recs")
        with cols[3]:
            include_charts = st.checkbox("Include charts", value=True, key="report_include_charts")
        with cols[4]:
            generate = st.button("Generate PDF report", type="primary", width="stretch", key="report_generate")

    bi = get_bi(start, end)

    if generate:
        with st.spinner("Building the PDF report with charts and tables..."):
            try:
                pdf_bytes = build_pdf_report(
                    bi, department=department, title=title.strip() or None,
                    include_recommendations=include_recommendations, include_charts=include_charts,
                )
                safe_dept = department.lower().replace(" ", "_")
                filename = f"{safe_dept}_report_{start.isoformat()}_{end.isoformat()}.pdf"
                try:
                    save_pdf_report(pdf_bytes, filename)
                except Exception:  # pragma: no cover - persistence is best-effort
                    pass
                st.session_state["report_pdf"] = pdf_bytes
                st.session_state["report_filename"] = filename
                st.session_state["report_meta"] = {"department": department, "period": period_label, "title": title.strip() or f"{department} Business Report"}
            except Exception as exc:  # pragma: no cover - defensive
                st.session_state.pop("report_pdf", None)
                st.error(f"The report could not be generated: {type(exc).__name__}: {exc}")

    if st.session_state.get("report_pdf"):
        meta = st.session_state.get("report_meta", {})
        st.success(
            f"Report ready: **{meta.get('title', 'Report')}** · {meta.get('department', '')} · {meta.get('period', '')} "
            f"({len(st.session_state['report_pdf']) / 1024:.0f} KB). A copy was saved under `data/reports/`."
        )
        st.download_button(
            "Download PDF report", data=st.session_state["report_pdf"],
            file_name=st.session_state.get("report_filename", "erp_report.pdf"),
            mime="application/pdf", type="primary", key="report_download_pdf",
        )

    # ------------------------------------------------- executive summary & KPIs
    ui.section("Executive summary", "A data-backed narrative of performance, risks and recommended actions for the selected period.")
    summary = generate_executive_summary(bi, include_recommendations=include_recommendations)
    summary_col, kpi_col = st.columns([1.75, 1], gap="medium")
    with summary_col:
        with st.container(border=True, key="report_summary_card"):
            st.markdown(summary)
            st.download_button(
                "Download executive summary (Markdown)", data=export_markdown(summary),
                file_name=f"executive_summary_{start}_{end}.md", mime="text/markdown", key="report_summary_download",
            )
    with kpi_col:
        with st.container(border=True):
            st.markdown(f'<div class="section-title-sm">{department} KPI snapshot</div>', unsafe_allow_html=True)
            snapshot = kpi_table(bi, department)
            st.dataframe(snapshot, width="stretch", hide_index=True, height=520)
            st.download_button(
                "Export KPI snapshot (CSV)", data=export_csv(snapshot),
                file_name=f"{department.lower().replace(' ', '_')}_kpis_{start}_{end}.csv", mime="text/csv", key="report_kpi_download",
            )

    # ---------------------------------------------------------- table exports
    ui.section("Analytical tables & CSV exports", "Preview any table included in the report and download it as CSV.")
    tables = department_tables(bi, department)
    if not tables:
        ui.empty_state("No tables available for this department")
        return
    table_names = list(tables.keys())
    selector_col, download_col = st.columns([2, 1.2], vertical_alignment="bottom")
    with selector_col:
        selected_table = st.selectbox("Table", table_names, key="report_table_select")
    frame = tables[selected_table]
    with download_col:
        st.download_button(
            "Export selected table (CSV)", data=export_csv(frame),
            file_name=f"{department.lower().replace(' ', '_')}_{selected_table.lower().replace(' ', '_').replace('(', '').replace(')', '')}.csv",
            mime="text/csv", key="report_table_download", width="stretch",
        )
    st.caption(f"{len(frame):,} row(s) · {len(frame.columns)} column(s). Tables follow the selected period; inventory, workforce and receivables are current snapshots.")
    st.dataframe(frame.head(200), width="stretch", hide_index=True, height=420)
    if len(frame) > 200:
        st.caption("Preview limited to 200 rows; the CSV export contains the complete table.")

    with st.expander("All tables included in this department report"):
        for name, frame_item in tables.items():
            st.markdown(f"- **{name}** — {len(frame_item):,} row(s), {len(frame_item.columns)} column(s)")
    st.caption(f"Report generated {date.today().strftime('%d %B %Y')} · Data source: synthetic ERP database · Currency: USD.")
