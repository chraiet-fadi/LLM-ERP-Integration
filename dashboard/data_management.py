"""Data Management page: CSV import, data quality, database status and sample data."""
from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from config.settings import settings
from dashboard import components as ui
from dashboard.data import clear_data_caches
from database.connection import get_engine
from database.queries import get_database_summary, get_integrity_checks, get_table_counts
from database.seed import ensure_database, seed_database
from src.preprocessing import (
    IMPORT_SCHEMAS,
    data_quality_report,
    import_dataframe,
    load_csv,
    sample_template,
    validate_import,
)
from src.report_generator import export_csv


def _mask_url(url: str) -> str:
    if "://" in url and "@" in url:
        scheme, rest = url.split("://", 1)
        credentials, host = rest.split("@", 1)
        user = credentials.split(":", 1)[0]
        return f"{scheme}://{user}:***@{host}"
    return url


def _import_tab() -> None:
    last = st.session_state.get("dm_last_import")
    if last:
        if last.get("errors"):
            st.error(f"Import failed for **{IMPORT_SCHEMAS.get(last['table'], {}).get('label', last['table'])}**: " + "; ".join(last["errors"]))
        else:
            st.success(last.get("message", "Import completed."))

    st.markdown(
        '<div class="section-title-sm">Upload a CSV dataset</div>'
        '<div class="section-sub-sm">Choose a target table, download the template if needed, then upload a CSV (max 10 MB). '
        'Rows are validated for required columns, data types, duplicates and foreign keys before anything is written to the database.</div>',
        unsafe_allow_html=True,
    )
    table_names = list(IMPORT_SCHEMAS.keys())
    cols = st.columns([1.2, 1, 2], vertical_alignment="bottom")
    with cols[0]:
        table_name = st.selectbox(
            "Target dataset", table_names, format_func=lambda name: IMPORT_SCHEMAS[name]["label"], key="dm_table"
        )
    schema = IMPORT_SCHEMAS[table_name]
    with cols[1]:
        st.download_button(
            "Download CSV template", data=sample_template(table_name), file_name=f"{table_name}_template.csv",
            mime="text/csv", key="dm_template_download", width="stretch",
        )
    st.caption(schema["description"] + " Required columns: " + ", ".join(name for name, spec in schema["columns"].items() if spec.get("required")) + ".")

    uploaded = st.file_uploader("Upload CSV file", type=["csv"], key="dm_uploader", help="UTF-8 CSV, up to 10 MB.")
    if uploaded is None:
        ui.empty_state("No file uploaded", "Upload a CSV file or download a template to see the expected format.")
        return

    try:
        raw = load_csv(uploaded)
    except Exception as exc:
        st.error(f"The file could not be read as CSV: {exc}")
        return
    if raw.empty:
        st.warning("The uploaded file contains no data rows.")
        return

    validation = validate_import(raw, table_name)
    quality = data_quality_report(raw, table_name)
    st.write("")
    cards = [
        {"label": "Rows in file", "value": f"{len(raw):,}", "icon": "database", "accent": "#4F46E5", "note": f"{len(raw.columns)} column(s) detected"},
        {"label": "Valid rows", "value": f"{len(validation.normalized):,}", "icon": "check", "accent": "#059669",
         "note": f"{validation.duplicate_rows} duplicate(s) skipped", "delta": "Ready to import" if validation.valid else "Fix errors first", "delta_tone": "good" if validation.valid else "bad"},
        {"label": "Data quality score", "value": f"{quality['quality_score']:.0f}/100", "icon": "shield", "accent": "#7C3AED",
         "note": f"{quality['missing_cells']} missing cell(s), {quality['outlier_rows']} outlier row(s)"},
        {"label": "Validation", "value": "Passed" if validation.valid else "Failed", "icon": "alert", "accent": "#059669" if validation.valid else "#E11D48",
         "note": f"{len(validation.errors)} error(s), {len(validation.warnings)} warning(s)", "delta": "Schema, types and foreign keys checked", "delta_tone": "good" if validation.valid else "bad"},
    ]
    ui.kpi_grid(cards, columns=4)

    if validation.errors:
        st.error("Validation errors (import is blocked until these are resolved):")
        for error in validation.errors:
            st.markdown(f"- {error}")
    if validation.warnings:
        st.warning("Warnings:")
        for warning in validation.warnings:
            st.markdown(f"- {warning}")

    tab_preview, tab_quality, tab_schema = st.tabs(["Validated preview", "Data quality report", "Schema & missing values"])
    with tab_preview:
        st.caption(f"Normalised preview of the first 10 valid rows ({len(validation.normalized):,} valid row(s) in total).")
        st.dataframe(validation.preview, width="stretch", hide_index=True)
        if validation.valid:
            if st.button(f"Import {len(validation.normalized):,} row(s) into the database", type="primary", key="dm_import_button"):
                with st.spinner("Importing validated rows and skipping duplicates..."):
                    result = import_dataframe(raw, table_name)
                st.session_state["dm_last_import"] = {"table": table_name, "message": result.message, "errors": result.errors}
                if not result.errors:
                    clear_data_caches()
                st.rerun()
        else:
            st.info("Nothing has been imported. Fix the validation errors above and upload the corrected file.")
    with tab_quality:
        st.markdown('<div class="section-title-sm">Quality assessment</div>', unsafe_allow_html=True)
        for issue in quality["issues"]:
            st.markdown(f"- {issue}")
        st.markdown('<div class="section-title-sm" style="margin-top:0.7rem">Missing values by column</div>', unsafe_allow_html=True)
        st.dataframe(quality["missing"], width="stretch", hide_index=True)
        outliers = quality["outliers"]
        st.markdown('<div class="section-title-sm" style="margin-top:0.7rem">Outlier scan (IQR method, numeric columns)</div>', unsafe_allow_html=True)
        if outliers["summary"].empty:
            st.caption("No numeric columns available for outlier detection.")
        else:
            st.caption(f"{outliers['total_outlier_rows']} row(s) contain at least one statistical outlier. Outliers in business data may be legitimate (large orders, one-off costs) and are flagged for review, not removed automatically.")
            st.dataframe(outliers["summary"], width="stretch", hide_index=True)
        descriptive = quality["descriptive"]
        if not descriptive.empty:
            st.markdown('<div class="section-title-sm" style="margin-top:0.7rem">Descriptive statistics</div>', unsafe_allow_html=True)
            st.dataframe(descriptive.reset_index().rename(columns={"index": "column"}), width="stretch", hide_index=True)
    with tab_schema:
        schema_rows = pd.DataFrame([
            {"column": name, "type": spec["type"], "required": bool(spec.get("required")), "present_in_file": name in raw.columns}
            for name, spec in schema["columns"].items()
        ])
        st.dataframe(schema_rows, width="stretch", hide_index=True)
        st.markdown('<div class="section-title-sm" style="margin-top:0.7rem">Missing values in the uploaded file</div>', unsafe_allow_html=True)
        st.dataframe(validation.missing_summary, width="stretch", hide_index=True)
        st.caption("Unique key for duplicate detection: " + ", ".join(schema.get("unique_key", [])) + ". Foreign keys checked: " + (", ".join(schema.get("foreign_keys", {}).keys()) or "none") + ".")


def _status_tab() -> None:
    summary = get_database_summary()
    st.markdown('<div class="section-title-sm">Database overview</div>', unsafe_allow_html=True)
    cards = [
        {"label": "Total records", "value": f"{summary['total_records']:,}", "icon": "database", "accent": "#4F46E5", "note": f"{len([v for v in summary['tables'].values() if v > 0])} populated tables"},
        {"label": "Engine", "value": str(summary["dialect"]).upper(), "icon": "shield", "accent": "#0EA5E9", "note": f"File size {summary['file_size_mb']} MB" if summary["file_size_mb"] is not None else "Server database"},
        {"label": "Sales data from", "value": summary["data_start"] or "n/a", "icon": "attendance", "accent": "#D97706", "note": "Earliest sales order date"},
        {"label": "Sales data to", "value": summary["data_end"] or "n/a", "icon": "check", "accent": "#059669", "note": "Latest sales order date"},
    ]
    ui.kpi_grid(cards, columns=4)
    st.caption(f"Connection: `{_mask_url(summary['url'])}`")
    if st.button("Refresh database status", key="dm_refresh"):
        clear_data_caches()
        st.rerun()

    st.markdown('<div class="section-title-sm" style="margin-top:0.9rem">Records by table</div>', unsafe_allow_html=True)
    counts = pd.DataFrame([{"Table": table, "Records": count} for table, count in summary["tables"].items()])
    col_a, col_b = st.columns([1.1, 1], gap="medium")
    with col_a:
        st.dataframe(counts, width="stretch", hide_index=True, height=520)
    with col_b:
        st.markdown('<div class="section-title-sm">Integrity checks</div>', unsafe_allow_html=True)
        checks = pd.DataFrame(get_integrity_checks())
        checks = checks.rename(columns={"check": "Check", "issues": "Issues", "status": "Status"})
        failed = checks[checks["Status"] != "OK"]
        if failed.empty:
            ui.insight("All integrity checks passed", "No orphan records, duplicate business keys or inconsistent inventory quantities were found.", tone="success", icon_name="check")
        else:
            ui.insight("Integrity checks need review", f"{len(failed)} check(s) reported issues. Review the table below.", tone="warn", icon_name="alert")
        st.write("")
        st.dataframe(checks, width="stretch", hide_index=True, height=380)
        st.caption("Checks verify referential integrity, duplicate business keys and payment consistency. They are read-only and safe to run at any time.")


def _sample_tab() -> None:
    st.markdown(
        '<div class="section-title-sm">Synthetic ERP sample dataset</div>'
        '<div class="section-sub-sm">The project ships with a deterministic synthetic ERP dataset modelled on a mid-sized distribution and manufacturing company. '
        'It is generated locally by <code>database/seed.py</code>; no real company data or external dataset is used.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f"- **Seed:** {settings.random_seed} (reproducible)\n"
        f"- **Sales window:** {settings.data_start} to {settings.data_end}\n"
        "- **Domains:** sales orders, inventory, finance, human resources, procurement, users\n"
        "- **Deliberate scenarios:** low-stock and out-of-stock products, overdue invoices, delayed purchase orders, expense spikes, declining products and overstocked items\n"
        "- **Provenance:** 100% synthetic. See `data/README.md` for the full data dictionary."
    )
    counts = get_table_counts(get_engine())
    total = sum(counts.values())
    st.markdown(f'<div class="section-title-sm" style="margin-top:0.6rem">Current database: {total:,} records</div>', unsafe_allow_html=True)
    counts_df = pd.DataFrame([{"Table": table, "Records": count} for table, count in counts.items()])
    st.dataframe(counts_df, width="stretch", hide_index=True, height=300)

    st.divider()
    ui.insight(
        "Regenerate the sample database",
        "This operation <b>drops all existing tables</b> (including any CSV records you imported) and rebuilds the full synthetic dataset. "
        "It takes a few seconds and is useful before a demonstration or for resetting the workspace.",
        tone="warn", icon_name="alert",
    )
    confirmed = st.checkbox("I understand that regenerating replaces all current records.", key="dm_seed_confirm")
    if st.button("Regenerate sample database", type="primary", disabled=not confirmed, key="dm_seed_button"):
        with st.spinner("Generating synthetic ERP records, invoices, movements and attendance..."):
            result = seed_database(get_engine(), force=True)
        clear_data_caches()
        st.session_state["dm_seed_summary"] = {"total": result.get("total_records", 0), "status": result.get("status")}
        st.rerun()

    last_seed = st.session_state.get("dm_seed_summary")
    if last_seed:
        st.success(f"Sample database regenerated: {last_seed.get('total', 0):,} records created.")


def render() -> None:
    ui.page_header(
        "Administration / Data",
        "Data Management",
        "Import CSV datasets with validation, inspect data quality, review database integrity and regenerate the sample ERP data.",
    )
    tab_import, tab_status, tab_sample = st.tabs(["Import CSV", "Database status", "Sample data"])
    with tab_import:
        _import_tab()
    with tab_status:
        _status_tab()
    with tab_sample:
        _sample_tab()
