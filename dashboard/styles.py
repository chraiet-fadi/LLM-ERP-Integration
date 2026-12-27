"""Design system: Swiss Ledger editorial palette, inline SVG icons and global CSS."""
from __future__ import annotations

PALETTE = {
    "bg": "#F8F7F4",
    "surface": "#FFFFFF",
    "surface_alt": "#F2F0EB",
    "ink": "#141413",
    "ink_secondary": "#52514C",
    "muted": "#7A7870",
    "border": "#E4E2DC",
    "border_strong": "#C9C5BB",
    "accent": "#0F4C5C",
    "accent_hover": "#0B3945",
    "accent_soft": "#EBF2F4",
    "positive": "#1A6B4A",
    "positive_soft": "#EDF6F1",
    "warning": "#9A5B13",
    "warning_soft": "#FCF5E8",
    "critical": "#A1262B",
    "critical_soft": "#FAEDED",
}

ICONS: dict[str, str] = {
    "revenue": '<path d="M3 17l6-6 4 4 8-8"/><path d="M17 7h4v4"/>',
    "profit": '<path d="M12 2v20"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
    "orders": '<circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "inventory": '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
    "procurement": '<rect x="1" y="3" width="15" height="13"/><polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>',
    "invoice": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>',
    "attendance": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "alert": '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    "chart": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    "trend": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
    "check": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
    "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>',
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "bolt": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    "send": '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
}


def icon(name: str, size: int = 15, stroke_width: float = 1.75) -> str:
    body = ICONS.get(name, ICONS["chart"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="{stroke_width}" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


CSS = """
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

:root {
  --bg: #F8F7F4;
  --surface: #FFFFFF;
  --surface-alt: #F2F0EB;
  --ink: #141413;
  --ink-2: #52514C;
  --muted: #7A7870;
  --border: #E4E2DC;
  --border-strong: #C9C5BB;
  --accent: #0F4C5C;
  --accent-hover: #0B3945;
  --accent-soft: #EBF2F4;
  --pos: #1A6B4A;
  --pos-soft: #EDF6F1;
  --warn: #9A5B13;
  --warn-soft: #FCF5E8;
  --crit: #A1262B;
  --crit-soft: #FAEDED;
  --radius: 8px;
  --mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
  --sans: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

html, body, .stApp, [class*="css"] {
  font-family: var(--sans);
  -webkit-font-smoothing: antialiased;
  color: var(--ink);
}

.stApp {
  background: var(--bg);
}

[data-testid="stHeader"] {
  background: transparent;
  height: 0;
}
[data-testid="stToolbar"] {
  right: 1rem;
  top: 0.35rem;
}
[data-testid="stDecoration"] { display: none; }

.block-container {
  padding-top: 2rem !important;
  padding-bottom: 3rem !important;
  max-width: 1460px;
}

/* ---------------------------------------------------------------- Sidebar */
[data-testid="stSidebar"] {
  background: #141413;
  border-right: 1px solid #262623;
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.25rem; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label { color: #B4B2A9; }

/* Navigation radio group (Streamlit 1.69 React-Aria + legacy BaseWeb) */
[data-testid="stSidebar"] [data-testid="stRadioGroup"],
[data-testid="stSidebar"] [role="radiogroup"] {
  gap: 2px !important;
  display: flex !important;
  flex-direction: column !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"],
[data-testid="stSidebar"] [role="radiogroup"] label {
  display: flex !important;
  flex-direction: row !important;
  align-items: center !important;
  padding: 0.5rem 0.75rem !important;
  border-radius: 5px !important;
  transition: background 0.12s ease, color 0.12s ease !important;
  width: 100% !important;
  min-height: 2.2rem !important;
  margin: 0 !important;
  cursor: pointer !important;
  border: none !important;
  border-left: 2px solid transparent !important;
  box-sizing: border-box !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover,
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  background: #1F1F1D !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover p,
[data-testid="stSidebar"] [role="radiogroup"] label:hover p {
  color: #F4F3EE !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"],
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"] {
  background: #22221F !important;
  border-left: 2px solid #59A5B3 !important;
  border-radius: 0 5px 5px 0 !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p,
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
[data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"] p {
  color: #FFFFFF !important;
  font-weight: 600 !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p,
[data-testid="stSidebar"] [role="radiogroup"] label p {
  font-size: 0.83rem !important;
  font-weight: 450 !important;
  letter-spacing: -0.005em;
  line-height: 1.3;
  margin: 0 !important;
  color: #B4B2A9;
}

/* Hide default radio circles cleanly */
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]),
[data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child,
[data-testid="stSidebar"] [role="radiogroup"] input[type="radio"] {
  display: none !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div {
  display: flex !important;
  flex-direction: row !important;
  align-items: center !important;
  width: 100% !important;
}

[data-testid="stSidebar"] .stButton > button {
  background: transparent;
  color: #D4D2CA;
  border: 1px solid #30302C;
  border-radius: 6px;
  font-size: 0.79rem;
  font-weight: 500;
  width: 100%;
  box-shadow: none;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: #22221F;
  border-color: #52514C;
  color: #FFFFFF;
  transform: none;
  box-shadow: none;
}

.side-brand {
  display: flex; align-items: center; gap: 0.65rem;
  padding: 0.1rem 0.2rem 1rem;
  border-bottom: 1px solid #262623;
  margin-bottom: 0.7rem;
}
.side-brand-mark {
  width: 32px; height: 32px; border-radius: 6px;
  background: #0F4C5C;
  display: flex; align-items: center; justify-content: center;
  color: #F8F7F4;
  flex: none;
  font-family: var(--mono);
  font-size: 0.85rem;
  font-weight: 600;
}
.side-brand-name { color: #F8F7F4 !important; font-weight: 600; font-size: 0.96rem; letter-spacing: -0.02em; line-height: 1.15; }
.side-brand-sub { color: #7A7870 !important; font-family: var(--mono); font-size: 0.6rem; letter-spacing: 0.1em; text-transform: uppercase; margin-top: 2px; }
.side-label { color: #6E6C66 !important; font-family: var(--mono); font-size: 0.6rem; font-weight: 500; letter-spacing: 0.12em; text-transform: uppercase; margin: 0.9rem 0.25rem 0.35rem; }
.side-divider { height: 1px; background: #262623; margin: 1rem 0.15rem 0.85rem; }
.side-user {
  border: 1px solid #262623;
  background: #1B1B19;
  border-radius: 6px; padding: 0.62rem 0.7rem; margin: 0.45rem 0 0.4rem;
  display: flex; align-items: center; gap: 0.6rem;
}
.side-avatar {
  width: 30px; height: 30px; border-radius: 5px; flex: none;
  background: #2A2926;
  color: #E4E2DC !important;
  display: flex; align-items: center; justify-content: center;
  font-family: var(--mono);
  font-weight: 600; font-size: 0.72rem;
}
.side-user-name { color: #F4F3EE !important; font-weight: 600; font-size: 0.79rem; line-height: 1.2; }
.side-user-role { color: #8A8880 !important; font-family: var(--mono); font-size: 0.63rem; margin-top: 2px; }
.side-status { display: flex; align-items: center; gap: 0.5rem; font-family: var(--mono); font-size: 0.66rem; color: #8A8880 !important; margin: 0.42rem 0.2rem 0; }
.side-status b { color: #D4D2CA !important; font-weight: 500; }
.side-dot { width: 6px; height: 6px; border-radius: 50%; background: #3D9970; flex: none; }
.side-dot.off { background: #C98A2B; }

/* ---------------------------------------------------------------- Headers */
.page-eyebrow {
  font-family: var(--mono);
  font-size: 0.66rem; font-weight: 500; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--accent); margin-bottom: 0.28rem;
}
.page-title {
  font-size: 1.78rem; font-weight: 700; letter-spacing: -0.03em;
  color: var(--ink); line-height: 1.15; margin: 0 0 0.3rem 0;
}
.page-subtitle {
  color: var(--muted); font-size: 0.88rem; line-height: 1.5;
  max-width: 820px; margin-bottom: 0.75rem;
}

.section-head {
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 1rem; margin: 1.8rem 0 0.75rem;
  padding-bottom: 0.45rem;
  border-bottom: 1px solid var(--border);
}
.section-title { font-size: 0.98rem; font-weight: 650; letter-spacing: -0.015em; color: var(--ink); }
.section-sub { font-size: 0.78rem; color: var(--muted); margin-top: 0.14rem; }
.section-title-sm { font-size: 0.88rem; font-weight: 650; color: var(--ink); letter-spacing: -0.01em; margin: 0 0 0.14rem; }
.section-sub-sm { font-size: 0.74rem; color: var(--muted); margin-bottom: 0.45rem; line-height: 1.45; }
.card-head-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.55rem; padding-bottom: 0.45rem; border-bottom: 1px solid #EFECE6; }

/* --------------------------------------------------------------- KPI cards */
.kpi-row-gap { height: 0.75rem; }
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 0.95rem 1.05rem 0.88rem;
  position: relative;
  height: 100%;
  min-height: 122px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: border-color 0.14s ease;
}
.kpi-card:hover {
  border-color: var(--border-strong);
}
.kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.5rem; }
.kpi-label {
  font-family: var(--mono);
  font-size: 0.64rem; font-weight: 500; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--muted);
}
.kpi-icon {
  color: #A4A198;
  display: flex; align-items: center; justify-content: center;
  flex: none;
}
.kpi-value {
  font-family: var(--mono);
  font-size: 1.56rem; font-weight: 600; letter-spacing: -0.03em;
  color: var(--ink); line-height: 1.15; font-variant-numeric: tabular-nums;
}
.kpi-delta {
  display: inline-flex; align-items: center; gap: 0.25rem; width: fit-content;
  margin-top: 0.45rem; font-family: var(--mono); font-size: 0.69rem; font-weight: 500;
  white-space: nowrap;
}
.kpi-delta.up, .kpi-delta.good { color: var(--pos); }
.kpi-delta.down, .kpi-delta.bad { color: var(--crit); }
.kpi-delta.warn { color: var(--warn); }
.kpi-delta.flat { color: var(--ink-2); }
.kpi-note {
  font-size: 0.7rem; color: var(--muted); margin-top: 0.48rem;
  padding-top: 0.42rem; border-top: 1px solid #F1EFEA;
  line-height: 1.35;
}

/* Active period strip */
.period-chip {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 0.48rem 0.8rem;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.period-chip-label {
  font-family: var(--mono);
  font-size: 0.59rem; font-weight: 500; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--muted); margin-bottom: 0.12rem;
}
.period-chip-value { font-family: var(--mono); font-size: 0.82rem; font-weight: 600; color: var(--ink); font-variant-numeric: tabular-nums; }
.period-chip-sub { font-size: 0.68rem; color: var(--muted); margin-top: 0.08rem; }

/* ------------------------------------------------------------------ Tags */
.pill {
  display: inline-flex; align-items: center; gap: 0.28rem;
  padding: 0.14rem 0.46rem; border-radius: 4px;
  font-family: var(--mono);
  font-size: 0.64rem; font-weight: 500; letter-spacing: 0.02em;
  border: 1px solid transparent; white-space: nowrap;
}
.pill-demo { background: var(--warn-soft); color: var(--warn); border-color: #ECD9B5; }
.pill-online { background: var(--pos-soft); color: var(--pos); border-color: #C7E0D3; }
.pill-info { background: var(--accent-soft); color: var(--accent); border-color: #C6DCE1; }
.pill-critical { background: var(--crit-soft); color: var(--crit); border-color: #EACACA; }
.pill-high { background: #FBF1EB; color: #9C4221; border-color: #EBD2C3; }
.pill-medium { background: var(--warn-soft); color: var(--warn); border-color: #ECD9B5; }
.pill-low { background: var(--pos-soft); color: var(--pos); border-color: #C7E0D3; }
.pill-neutral { background: var(--surface-alt); color: var(--ink-2); border-color: var(--border); }

/* ---------------------------------------------------------------- Alerts */
.alert-row {
  display: flex; gap: 0.68rem; padding: 0.72rem 0.15rem;
  border-bottom: 1px solid #EFECE6;
}
.alert-row:last-child { border-bottom: none; padding-bottom: 0.1rem; }
.alert-dot { width: 6px; height: 6px; border-radius: 50%; margin-top: 0.44rem; flex: none; }
.alert-dot.Critical, .alert-dot.High { background: var(--crit); }
.alert-dot.Medium { background: var(--warn); }
.alert-dot.Low { background: var(--pos); }
.alert-head { display: flex; align-items: center; gap: 0.42rem; flex-wrap: wrap; }
.alert-title { font-weight: 600; font-size: 0.83rem; color: var(--ink); }
.alert-module { font-family: var(--mono); font-size: 0.61rem; font-weight: 500; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); }
.alert-msg { font-size: 0.77rem; color: var(--ink-2); line-height: 1.48; margin-top: 0.18rem; }

/* -------------------------------------------------------- Insight / recs */
.rec-card {
  padding: 0.76rem 0.1rem 0.76rem 0.82rem;
  border-left: 2px solid var(--accent);
  border-bottom: 1px solid #EFECE6;
  margin-bottom: 0.2rem;
}
.rec-card:last-child { border-bottom: none; margin-bottom: 0; }
.rec-head { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; margin-bottom: 0.3rem; }
.rec-title { font-weight: 600; font-size: 0.84rem; color: var(--ink); letter-spacing: -0.01em; }
.rec-line { font-size: 0.77rem; color: var(--ink-2); line-height: 1.5; margin-top: 0.16rem; }
.rec-line b { color: var(--ink); font-weight: 600; }

.insight {
  border-radius: var(--radius);
  padding: 0.82rem 0.98rem;
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent);
  background: var(--surface);
  margin-bottom: 0.75rem;
}
.insight.warn { border-left-color: var(--warn); background: #FFFCF6; }
.insight.danger { border-left-color: var(--crit); background: #FFF8F8; }
.insight.success { border-left-color: var(--pos); background: #F7FBF9; }
.insight-title { font-weight: 600; font-size: 0.83rem; color: var(--ink); margin-bottom: 0.2rem; display: flex; align-items: center; gap: 0.42rem; }
.insight-body { font-size: 0.79rem; color: var(--ink-2); line-height: 1.54; }
.insight-body b { color: var(--ink); }
.insight-body code { background: var(--surface-alt); color: var(--accent); padding: 0.06rem 0.32rem; border-radius: 3px; font-family: var(--mono); font-size: 0.73rem; }

/* ----------------------------------------------------------- Login screen */
.login-hero {
  background: #141413;
  border: 1px solid #262623;
  border-radius: 10px;
  padding: 2.6rem 2.4rem;
  min-height: 580px;
  color: #E4E2DC;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.login-brand { display: flex; align-items: center; gap: 0.65rem; }
.login-brand-mark {
  width: 34px; height: 34px; border-radius: 6px;
  background: #0F4C5C; color: #F8F7F4;
  display: flex; align-items: center; justify-content: center;
  font-family: var(--mono); font-weight: 600; font-size: 0.9rem;
}
.login-brand-name { color: #F8F7F4 !important; font-weight: 600; font-size: 0.98rem; letter-spacing: -0.02em; }
.login-hero h1 {
  color: #F8F7F4 !important; font-size: 2.05rem; font-weight: 600;
  letter-spacing: -0.035em; line-height: 1.16; margin: 1.8rem 0 0.85rem;
  max-width: 440px;
}
.login-hero p { color: #9E9C93 !important; font-size: 0.9rem; line-height: 1.62; max-width: 430px; margin-bottom: 1.8rem; }
.login-index { border-top: 1px solid #2A2926; margin-top: 0.5rem; }
.login-index-row {
  display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;
  padding: 0.62rem 0; border-bottom: 1px solid #262623;
}
.login-index-num { font-family: var(--mono); font-size: 0.68rem; color: #59A5B3 !important; margin-right: 0.6rem; }
.login-index-name { font-size: 0.83rem; font-weight: 500; color: #F4F3EE !important; }
.login-index-desc { font-family: var(--mono); font-size: 0.68rem; color: #7A7870 !important; text-align: right; }
.login-meta {
  font-family: var(--mono); font-size: 0.67rem; color: #7A7870 !important;
  letter-spacing: 0.04em; padding-top: 1.2rem;
}
.login-title { font-size: 1.38rem; font-weight: 650; letter-spacing: -0.025em; color: var(--ink); }
.login-sub { color: var(--muted); font-size: 0.84rem; margin: 0.22rem 0 1.05rem; }
.demo-creds {
  margin-top: 0.85rem; margin-bottom: 0.45rem;
  background: var(--bg); border: 1px solid var(--border); border-radius: 6px;
  padding: 0.78rem 0.88rem; font-size: 0.75rem; color: var(--ink-2);
}
.demo-creds-title {
  font-family: var(--mono); font-weight: 500; color: var(--muted);
  font-size: 0.63rem; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 0.42rem;
}
.demo-role-row {
  display: flex; justify-content: space-between; align-items: center; gap: 0.6rem;
  padding: 0.28rem 0; border-bottom: 1px solid #EAE7E0;
}
.demo-role-row:last-child { border-bottom: none; padding-bottom: 0; }
.demo-creds code {
  font-family: var(--mono); background: var(--surface); border: 1px solid var(--border);
  color: var(--ink); padding: 0.05rem 0.34rem; border-radius: 3px; font-size: 0.71rem;
}

/* ------------------------------------------------------- Streamlit widgets */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
  border-radius: 6px;
  font-family: var(--sans);
  font-weight: 550;
  font-size: 0.82rem;
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--ink);
  transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease;
  min-height: 2.32rem;
  box-shadow: none;
}
.stButton > button:hover,
.stDownloadButton > button:hover,
.stFormSubmitButton > button:hover {
  border-color: var(--ink);
  color: var(--ink);
  background: var(--surface-alt);
}

/* Primary button across Streamlit 1.3x–1.69 */
.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primaryFormSubmit"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"],
button[data-testid="baseButton-primary"],
button[data-testid="baseButton-primaryFormSubmit"] {
  background: var(--accent) !important;
  border: 1px solid var(--accent) !important;
  color: #FFFFFF !important;
  box-shadow: none !important;
}
.stButton > button[kind="primary"] p,
.stDownloadButton > button[kind="primary"] p,
.stFormSubmitButton > button[kind="primary"] p,
.stFormSubmitButton > button[kind="primaryFormSubmit"] p,
button[data-testid="stBaseButton-primary"] p,
button[data-testid="stBaseButton-primaryFormSubmit"] p {
  color: #FFFFFF !important;
  font-weight: 550 !important;
}
.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: var(--accent-hover) !important;
  border-color: var(--accent-hover) !important;
  color: #FFFFFF !important;
}

.stButton > button:disabled,
.stFormSubmitButton > button:disabled {
  opacity: 0.45 !important;
  box-shadow: none !important;
}

/* Bordered card wrappers */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--surface);
  border: 1px solid var(--border) !important;
  border-radius: var(--radius) !important;
  box-shadow: none !important;
  padding: 1rem 1.15rem 1.05rem !important;
  margin-bottom: 0.35rem;
}
[data-testid="stVerticalBlockBorderWrapper"] > div { padding: 0 !important; }
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {
  border-radius: 6px !important;
  padding: 0.78rem 0.9rem !important;
}
[data-testid="stVerticalBlock"][style*="border"] {
  background: var(--surface);
  border-radius: var(--radius) !important;
  box-shadow: none !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
  gap: 1.25rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 0.65rem;
}
.stTabs [data-baseweb="tab"] {
  height: auto;
  padding: 0.55rem 0.1rem;
  font-size: 0.83rem;
  font-weight: 500;
  color: var(--muted);
  background: transparent !important;
  border-radius: 0;
}
.stTabs [data-baseweb="tab"]:hover { color: var(--ink); background: transparent !important; }
.stTabs [aria-selected="true"] { color: var(--ink) !important; font-weight: 600 !important; background: transparent !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--accent) !important; height: 2px; }
.stTabs [data-baseweb="tab-border"] { background-color: transparent; }

/* Inputs */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  border-radius: 6px !important;
  border-color: var(--border-strong) !important;
  background-color: var(--surface) !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 2px rgba(15, 76, 92, 0.14) !important;
}
[data-testid="stWidgetLabel"] p {
  font-family: var(--mono) !important;
  font-size: 0.65rem !important;
  font-weight: 500 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.06em !important;
  color: var(--muted) !important;
}

[data-testid="stDataFrame"] { border-radius: 6px; overflow: hidden; border: 1px solid var(--border); }
[data-testid="stExpander"] details { border-radius: 6px; border: 1px solid var(--border); background: var(--surface); }
[data-testid="stExpander"] summary p { font-size: 0.8rem; font-weight: 600; color: var(--ink); }
[data-testid="stAlert"] { border-radius: 6px; font-size: 0.82rem; }
[data-testid="stFileUploader"] section { border-radius: 6px; border: 1px dashed var(--border-strong); background: var(--surface); padding: 1.15rem; }

/* Chat & Assistant */
[data-testid="stChatMessage"] {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 0.95rem 1.15rem !important;
  margin-bottom: 0.65rem;
  box-shadow: none;
}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p { font-size: 0.87rem; line-height: 1.6; color: var(--ink); }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li { font-size: 0.855rem; line-height: 1.56; color: var(--ink-2); }
[data-testid="stChatMessage"] .stButton > button {
  white-space: normal !important;
  text-align: left !important;
  height: auto !important;
  min-height: 2.2rem !important;
  line-height: 1.32 !important;
  padding: 0.42rem 0.68rem !important;
  font-size: 0.76rem !important;
  font-weight: 500 !important;
  color: var(--ink-2) !important;
  background: var(--bg) !important;
  border-color: var(--border) !important;
}
[data-testid="stChatMessage"] .stButton > button:hover {
  background: var(--accent-soft) !important;
  border-color: #A9C8CF !important;
  color: var(--accent) !important;
}
[data-testid="stChatInput"] {
  border-radius: 8px;
}
[data-testid="stChatInput"] textarea { font-size: 0.88rem; }

/* Report document preview */
.st-key-report_summary_card h1 { font-size: 1.42rem !important; font-weight: 700 !important; letter-spacing: -0.025em; margin-top: 0.15rem !important; color: var(--ink) !important; }
.st-key-report_summary_card h2 { font-size: 0.98rem !important; font-weight: 650 !important; margin-top: 1.25rem !important; padding-bottom: 0.3rem; border-bottom: 1px solid var(--border); color: var(--ink) !important; letter-spacing: -0.01em; }
.st-key-report_summary_card p, .st-key-report_summary_card li { font-size: 0.845rem !important; line-height: 1.62 !important; color: var(--ink-2) !important; }

hr { border-color: var(--border); }

.empty-state { text-align: center; padding: 2.2rem 1rem; border: 1px dashed var(--border-strong); border-radius: var(--radius); background: var(--surface); }
.empty-title { font-weight: 600; color: var(--ink); font-size: 0.9rem; }
.empty-hint { color: var(--muted); font-size: 0.78rem; margin-top: 0.25rem; }

.chat-meta { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; margin: 0.55rem 0 0.25rem; }
.chat-meta .meta-text { font-family: var(--mono); font-size: 0.66rem; color: var(--muted); }
.suggestion-label { font-family: var(--mono); font-size: 0.61rem; font-weight: 500; letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); margin: 0.78rem 0 0.3rem; }
.flow-step { display: flex; gap: 0.55rem; align-items: flex-start; margin-bottom: 0.58rem; padding-bottom: 0.52rem; border-bottom: 1px solid #F1EFEA; }
.flow-step:last-child { margin-bottom: 0; padding-bottom: 0; border-bottom: none; }
.flow-num {
  font-family: var(--mono);
  font-size: 0.65rem; font-weight: 600; color: var(--accent);
  min-width: 1.25rem; padding-top: 0.1rem; flex: none;
}
.flow-text { font-size: 0.75rem; color: var(--ink-2); line-height: 1.44; }
.flow-text b { color: var(--ink); font-weight: 600; }

.app-footer {
  font-family: var(--mono);
  text-align: center; color: var(--muted); font-size: 0.66rem; letter-spacing: 0.02em;
  margin-top: 2.2rem; padding-top: 1rem; border-top: 1px solid var(--border);
}

@media (max-width: 960px) {
  .login-hero { min-height: 360px; padding: 1.8rem 1.5rem; }
  .login-hero h1 { font-size: 1.65rem; }
  .kpi-value { font-size: 1.35rem; }
  .page-title { font-size: 1.5rem; }
}
"""
