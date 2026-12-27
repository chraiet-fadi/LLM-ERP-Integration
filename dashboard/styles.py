"""Design system: palette, inline SVG icons and global CSS for the Streamlit UI."""
from __future__ import annotations

PALETTE = {
    "bg": "#F4F6FB",
    "surface": "#FFFFFF",
    "ink": "#0F172A",
    "muted": "#64748B",
    "border": "#E5E9F2",
    "indigo": "#4F46E5",
    "indigo_soft": "#EEF2FF",
    "sky": "#0EA5E9",
    "emerald": "#059669",
    "amber": "#D97706",
    "rose": "#E11D48",
    "violet": "#7C3AED",
    "teal": "#0D9488",
    "slate": "#475569",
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
    "spark": '<path d="M12 2l2.4 7.6L22 12l-7.6 2.4L12 22l-2.4-7.6L2 12l7.6-2.4z"/>',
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


def icon(name: str, size: int = 16, stroke_width: float = 2.0) -> str:
    body = ICONS.get(name, ICONS["chart"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="{stroke_width}" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{body}</svg>'
    )


CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
  --indigo: #4F46E5;
  --indigo-dark: #4338CA;
  --indigo-soft: #EEF2FF;
  --ink: #0F172A;
  --slate: #334155;
  --muted: #64748B;
  --border: #E5E9F2;
  --bg: #F4F6FB;
  --shadow-card: 0 1px 2px rgba(15, 23, 42, 0.03), 0 8px 24px -18px rgba(15, 23, 42, 0.22);
  --shadow-hover: 0 12px 32px -18px rgba(79, 70, 229, 0.26), 0 2px 6px rgba(15, 23, 42, 0.04);
}

html, body, .stApp, [class*="css"] {
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
  -webkit-font-smoothing: antialiased;
}

.stApp {
  background:
    radial-gradient(1200px 540px at 90% -14%, rgba(199, 210, 254, 0.50) 0%, rgba(244, 246, 251, 0) 60%),
    radial-gradient(960px 500px at -8% 12%, rgba(186, 230, 253, 0.34) 0%, rgba(244, 246, 251, 0) 55%),
    #F4F6FB;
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
  max-width: 1480px;
}

/* ---------------------------------------------------------------- Sidebar */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0A1020 0%, #0F172F 54%, #0B1224 100%);
  border-right: 1px solid rgba(148, 163, 184, 0.12);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.15rem; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label { color: #CBD5E1; }

/* Radio navigation items (Streamlit 1.69 React-Aria + legacy BaseWeb support) */
[data-testid="stSidebar"] [data-testid="stRadioGroup"],
[data-testid="stSidebar"] [role="radiogroup"] {
  gap: 0.22rem !important;
  display: flex !important;
  flex-direction: column !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"],
[data-testid="stSidebar"] [role="radiogroup"] label {
  display: flex !important;
  flex-direction: row !important;
  align-items: center !important;
  padding: 0.56rem 0.85rem !important;
  border-radius: 10px !important;
  transition: all 0.16s ease !important;
  width: 100% !important;
  min-height: 2.35rem !important;
  margin: 0 !important;
  cursor: pointer !important;
  border: 1px solid transparent !important;
  box-sizing: border-box !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover,
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  background: rgba(99, 102, 241, 0.15) !important;
  border-color: rgba(129, 140, 248, 0.18) !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover p,
[data-testid="stSidebar"] [role="radiogroup"] label:hover p {
  color: #F8FAFC !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"],
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked),
[data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"] {
  background: linear-gradient(90deg, rgba(79, 70, 229, 0.96) 0%, rgba(99, 102, 241, 0.72) 100%) !important;
  border-color: rgba(165, 180, 252, 0.28) !important;
  box-shadow: 0 8px 20px -12px rgba(79, 70, 229, 0.9) !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p,
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
[data-testid="stSidebar"] [role="radiogroup"] label[data-checked="true"] p {
  color: #FFFFFF !important;
  font-weight: 650 !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p,
[data-testid="stSidebar"] [role="radiogroup"] label p {
  font-size: 0.85rem !important;
  font-weight: 500 !important;
  letter-spacing: -0.005em;
  line-height: 1.3;
  margin: 0 !important;
  color: #CBD5E1;
}

/* Hide default radio circle indicator in Streamlit 1.69 React-Aria DOM */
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
  gap: 0 !important;
}

/* Inline glowing cyan accent dot for active nav item */
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::before,
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked)::before {
  content: "";
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #A5F3FC;
  box-shadow: 0 0 8px rgba(165, 243, 252, 0.95);
  margin-right: 0.6rem;
  flex-shrink: 0;
}
/* Subtle spacer on inactive items so text aligns cleanly with active item */
[data-testid="stSidebar"] [data-testid="stRadioOption"]:not([data-selected="true"])::before {
  content: "";
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(148, 163, 184, 0.28);
  margin-right: 0.6rem;
  flex-shrink: 0;
}

[data-testid="stSidebar"] .stButton > button {
  background: rgba(148, 163, 184, 0.08);
  color: #E2E8F0;
  border: 1px solid rgba(148, 163, 184, 0.2);
  border-radius: 10px;
  font-size: 0.82rem;
  font-weight: 600;
  width: 100%;
  transition: all 0.16s ease;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: rgba(244, 63, 94, 0.18);
  border-color: rgba(251, 113, 133, 0.48);
  color: #FFE4E6;
}
[data-testid="stSidebar"] .stDownloadButton > button {
  background: rgba(148, 163, 184, 0.08);
  color: #E2E8F0;
  border: 1px solid rgba(148, 163, 184, 0.2);
  font-size: 0.8rem;
}

.side-brand {
  display: flex; align-items: center; gap: 0.72rem;
  padding: 0.2rem 0.25rem 0.95rem;
  border-bottom: 1px solid rgba(148, 163, 184, 0.10);
  margin-bottom: 0.65rem;
}
.side-brand-mark {
  width: 40px; height: 40px; border-radius: 12px;
  background: linear-gradient(135deg, #6366F1 0%, #22D3EE 100%);
  display: flex; align-items: center; justify-content: center;
  color: #FFFFFF; box-shadow: 0 10px 24px -10px rgba(99, 102, 241, 0.85);
  flex: none;
}
.side-brand-name { color: #F8FAFC !important; font-weight: 750; font-size: 1.03rem; letter-spacing: -0.025em; line-height: 1.15; }
.side-brand-sub { color: #818CF8 !important; font-size: 0.62rem; letter-spacing: 0.16em; text-transform: uppercase; font-weight: 700; margin-top: 2px; }
.side-label { color: #64748B !important; font-size: 0.63rem; font-weight: 700; letter-spacing: 0.15em; text-transform: uppercase; margin: 0.85rem 0.35rem 0.35rem; }
.side-divider { height: 1px; background: rgba(148, 163, 184, 0.13); margin: 0.95rem 0.2rem 0.85rem; }
.side-user {
  background: rgba(148, 163, 184, 0.07);
  border: 1px solid rgba(148, 163, 184, 0.14);
  border-radius: 12px; padding: 0.7rem 0.78rem; margin: 0.5rem 0.05rem 0.35rem;
  display: flex; align-items: center; gap: 0.65rem;
}
.side-avatar {
  width: 34px; height: 34px; border-radius: 10px; flex: none;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.38), rgba(34, 211, 238, 0.24));
  border: 1px solid rgba(165, 180, 252, 0.22);
  color: #E0E7FF !important;
  display: flex; align-items: center; justify-content: center;
  font-weight: 750; font-size: 0.78rem;
}
.side-user-name { color: #F1F5F9 !important; font-weight: 650; font-size: 0.81rem; line-height: 1.2; }
.side-user-role { color: #94A3B8 !important; font-size: 0.68rem; margin-top: 2px; }
.side-status { display: flex; align-items: center; gap: 0.5rem; font-size: 0.72rem; color: #94A3B8 !important; margin: 0.48rem 0.25rem 0; }
.side-status b { color: #E2E8F0 !important; font-weight: 600; }
.side-dot { width: 7px; height: 7px; border-radius: 50%; background: #34D399; box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.18); flex: none; }
.side-dot.off { background: #FBBF24; box-shadow: 0 0 0 3px rgba(251, 191, 36, 0.18); }

/* ---------------------------------------------------------------- Headers */
.page-eyebrow {
  font-size: 0.69rem; font-weight: 700; letter-spacing: 0.15em;
  text-transform: uppercase; color: #4F46E5; margin-bottom: 0.32rem;
}
.page-title {
  font-size: 1.98rem; font-weight: 800; letter-spacing: -0.035em;
  color: #0F172A; line-height: 1.12; margin: 0 0 0.38rem 0;
}
.page-subtitle {
  color: #64748B; font-size: 0.92rem; line-height: 1.55;
  max-width: 860px; margin-bottom: 0.85rem;
}

.section-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; margin: 1.65rem 0 0.75rem; }
.section-title { font-size: 1.08rem; font-weight: 750; letter-spacing: -0.02em; color: #0F172A; }
.section-sub { font-size: 0.8rem; color: #64748B; margin-top: 0.18rem; }
.section-title-sm { font-size: 0.93rem; font-weight: 700; color: #0F172A; letter-spacing: -0.015em; margin: 0.05rem 0 0.18rem; }
.section-sub-sm { font-size: 0.76rem; color: #64748B; margin-bottom: 0.45rem; line-height: 1.45; }
.card-head-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.45rem; }

/* --------------------------------------------------------------- KPI cards */
.kpi-row-gap { height: 0.95rem; }
.kpi-card {
  background: #FFFFFF;
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 1.05rem 1.1rem 1rem 1.2rem;
  position: relative;
  overflow: hidden;
  height: 100%;
  min-height: 132px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  box-shadow: var(--shadow-card);
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}
.kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-hover);
  border-color: #D5DCF0;
}
.kpi-card::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0;
  width: 4px; background: var(--accent, #4F46E5);
}
.kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.5rem; }
.kpi-label { font-size: 0.7rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #64748B; }
.kpi-icon {
  width: 32px; height: 32px; border-radius: 10px; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: var(--icon-bg, #EEF2FF); color: var(--accent, #4F46E5);
}
.kpi-value {
  font-size: 1.66rem; font-weight: 800; letter-spacing: -0.035em;
  color: #0F172A; line-height: 1.12; font-variant-numeric: tabular-nums;
}
.kpi-delta {
  display: inline-flex; align-items: center; gap: 0.28rem; width: fit-content;
  margin-top: 0.52rem; font-size: 0.71rem; font-weight: 650;
  padding: 0.18rem 0.56rem; border-radius: 999px; white-space: nowrap;
}
.kpi-delta.up, .kpi-delta.good { color: #047857; background: #ECFDF5; border: 1px solid #A7F3D0; }
.kpi-delta.down, .kpi-delta.bad { color: #B91C1C; background: #FEF2F2; border: 1px solid #FECACA; }
.kpi-delta.warn { color: #92400E; background: #FFFBEB; border: 1px solid #FDE68A; }
.kpi-delta.flat { color: #475569; background: #F1F5F9; border: 1px solid #E2E8F0; }
.kpi-note { font-size: 0.71rem; color: #94A3B8; margin-top: 0.45rem; line-height: 1.38; }

/* Active period strip */
.period-chip {
  background: #FFFFFF;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 0.5rem 0.85rem;
  display: flex;
  flex-direction: column;
  justify-content: center;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.02);
}
.period-chip-label {
  font-size: 0.62rem; font-weight: 700; letter-spacing: 0.14em;
  text-transform: uppercase; color: #6366F1; margin-bottom: 0.12rem;
}
.period-chip-value { font-size: 0.86rem; font-weight: 700; color: #0F172A; font-variant-numeric: tabular-nums; }
.period-chip-sub { font-size: 0.69rem; color: #94A3B8; margin-top: 0.08rem; }

/* ------------------------------------------------------------------ Pills */
.pill {
  display: inline-flex; align-items: center; gap: 0.32rem;
  padding: 0.2rem 0.58rem; border-radius: 999px;
  font-size: 0.69rem; font-weight: 650; border: 1px solid transparent; white-space: nowrap;
}
.pill-demo { background: #FEF3C7; color: #92400E; border-color: #FDE68A; }
.pill-online { background: #DCFCE7; color: #166534; border-color: #BBF7D0; }
.pill-info { background: #EEF2FF; color: #4338CA; border-color: #C7D2FE; }
.pill-critical { background: #FEE2E2; color: #B91C1C; border-color: #FECACA; }
.pill-high { background: #FFEDD5; color: #C2410C; border-color: #FED7AA; }
.pill-medium { background: #FEF9C3; color: #A16207; border-color: #FEF08A; }
.pill-low { background: #DCFCE7; color: #166534; border-color: #BBF7D0; }
.pill-neutral { background: #F1F5F9; color: #475569; border-color: #E2E8F0; }

/* ---------------------------------------------------------------- Alerts */
.alert-row {
  display: flex; gap: 0.72rem; padding: 0.76rem 0.88rem;
  border: 1px solid #EEF2F7; border-radius: 12px;
  background: #FBFCFE; margin-bottom: 0.52rem;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.alert-row:hover { background: #F5F7FF; border-color: #DCE3F5; }
.alert-row:last-child { margin-bottom: 0.1rem; }
.alert-dot { width: 9px; height: 9px; border-radius: 50%; margin-top: 0.38rem; flex: none; }
.alert-dot.Critical, .alert-dot.High { background: #EF4444; box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.14); }
.alert-dot.Medium { background: #F59E0B; box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.15); }
.alert-dot.Low { background: #10B981; box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15); }
.alert-head { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
.alert-title { font-weight: 680; font-size: 0.84rem; color: #0F172A; }
.alert-module { font-size: 0.63rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #94A3B8; }
.alert-msg { font-size: 0.78rem; color: #475569; line-height: 1.48; margin-top: 0.18rem; }

/* -------------------------------------------------------- Insight / recs */
.rec-card {
  background: #FBFCFE; border: 1px solid #EAEFF7; border-radius: 13px;
  padding: 0.88rem 0.96rem; margin-bottom: 0.62rem;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.rec-card:hover { background: #FFFFFF; border-color: #CBD5F5; box-shadow: 0 8px 20px -16px rgba(79, 70, 229, 0.25); }
.rec-head { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; margin-bottom: 0.34rem; }
.rec-title { font-weight: 700; font-size: 0.87rem; color: #0F172A; letter-spacing: -0.01em; }
.rec-line { font-size: 0.785rem; color: #475569; line-height: 1.5; margin-top: 0.2rem; }
.rec-line b { color: #0F172A; font-weight: 650; }
.insight {
  border-radius: 14px; padding: 0.9rem 1.05rem;
  border: 1px solid #DCE3FF;
  background: linear-gradient(135deg, #F5F7FF 0%, #FFFFFF 100%);
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.02);
  margin-bottom: 0.7rem;
}
.insight.warn { border-color: #FDE68A; background: linear-gradient(135deg, #FFFBEB 0%, #FFFFFF 100%); }
.insight.danger { border-color: #FECACA; background: linear-gradient(135deg, #FEF2F2 0%, #FFFFFF 100%); }
.insight.success { border-color: #BBF7D0; background: linear-gradient(135deg, #F0FDF4 0%, #FFFFFF 100%); }
.insight-title { font-weight: 700; font-size: 0.86rem; color: #0F172A; margin-bottom: 0.22rem; display: flex; align-items: center; gap: 0.45rem; }
.insight-body { font-size: 0.8rem; color: #475569; line-height: 1.56; }
.insight-body b { color: #0F172A; }
.insight-body code { background: rgba(79, 70, 229, 0.08); color: #4338CA; padding: 0.08rem 0.36rem; border-radius: 5px; font-size: 0.75rem; }

/* ----------------------------------------------------------- Login screen */
.login-hero {
  background: linear-gradient(148deg, #0A1020 0%, #1E1B4B 48%, #4338CA 100%);
  border-radius: 22px; padding: 2.6rem 2.4rem; min-height: 610px; color: #E2E8F0;
  position: relative; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 32px 64px -32px rgba(30, 27, 75, 0.65);
}
.login-hero::before {
  content: ""; position: absolute; width: 420px; height: 420px; border-radius: 50%;
  right: -130px; top: -130px; background: radial-gradient(circle, rgba(34, 211, 238, 0.34), transparent 64%);
}
.login-hero::after {
  content: ""; position: absolute; width: 340px; height: 340px; border-radius: 50%;
  left: -110px; bottom: -130px; background: radial-gradient(circle, rgba(129, 140, 248, 0.38), transparent 64%);
}
.login-hero > * { position: relative; z-index: 1; }
.login-hero h1 { color: #FFFFFF !important; font-size: 2.25rem; font-weight: 800; letter-spacing: -0.04em; line-height: 1.1; margin: 1.4rem 0 0.85rem; }
.login-hero p { color: #C7D2FE !important; font-size: 0.95rem; line-height: 1.62; max-width: 450px; }
.login-stats {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.7rem;
  margin-top: 1.6rem; padding-top: 1.2rem; border-top: 1px solid rgba(199, 210, 254, 0.16);
}
.login-stat-val { color: #FFFFFF !important; font-size: 1.18rem; font-weight: 800; letter-spacing: -0.02em; }
.login-stat-lbl { color: #A5B4FC !important; font-size: 0.69rem; margin-top: 0.1rem; }
.login-feature { display: flex; gap: 0.75rem; align-items: flex-start; margin-top: 0.95rem; }
.login-feature-icon {
  width: 36px; height: 36px; border-radius: 10px; flex: none;
  background: rgba(255, 255, 255, 0.11); border: 1px solid rgba(255, 255, 255, 0.16);
  display: flex; align-items: center; justify-content: center; color: #A5B4FC;
}
.login-feature-title { color: #F8FAFC !important; font-weight: 650; font-size: 0.87rem; }
.login-feature-text { color: #A5B4FC !important; font-size: 0.77rem; line-height: 1.45; }
.login-brand { display: flex; align-items: center; gap: 0.68rem; }
.login-brand-mark { width: 40px; height: 40px; border-radius: 12px; background: linear-gradient(135deg, #6366F1, #22D3EE); display: flex; align-items: center; justify-content: center; color: #fff; box-shadow: 0 8px 20px -8px rgba(34, 211, 238, 0.5); }
.login-brand-name { color: #F8FAFC !important; font-weight: 750; font-size: 1.02rem; letter-spacing: -0.015em; }
.login-title { font-size: 1.52rem; font-weight: 800; letter-spacing: -0.03em; color: #0F172A; }
.login-sub { color: #64748B; font-size: 0.86rem; margin: 0.25rem 0 1.05rem; }
.demo-creds {
  margin-top: 0.75rem; margin-bottom: 0.35rem;
  background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px;
  padding: 0.82rem 0.92rem; font-size: 0.76rem; color: #475569; line-height: 1.55;
}
.demo-creds-title { font-weight: 700; color: #0F172A; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.45rem; }
.demo-role-row { display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; padding: 0.22rem 0; border-bottom: 1px dashed #E2E8F0; }
.demo-role-row:last-child { border-bottom: none; }
.demo-creds code { background: #EEF2FF; color: #4338CA; padding: 0.08rem 0.36rem; border-radius: 5px; font-size: 0.73rem; font-weight: 600; }

/* ------------------------------------------------------- Streamlit widgets */
.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
  border-radius: 10px;
  font-weight: 600;
  font-size: 0.83rem;
  border: 1px solid #DCE2EE;
  background: #FFFFFF;
  color: #1E293B;
  transition: all 0.16s ease;
  min-height: 2.4rem;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.stButton > button:hover,
.stDownloadButton > button:hover,
.stFormSubmitButton > button:hover {
  border-color: #6366F1;
  color: #4F46E5;
  background: #F8FAFF;
  transform: translateY(-1px);
  box-shadow: 0 6px 16px -10px rgba(79, 70, 229, 0.35);
}

/* Primary button selector covering Streamlit 1.3x–1.69 including form submit */
.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primaryFormSubmit"],
button[data-testid="stBaseButton-primary"],
button[data-testid="stBaseButton-primaryFormSubmit"],
button[data-testid="baseButton-primary"],
button[data-testid="baseButton-primaryFormSubmit"] {
  background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%) !important;
  border: 1px solid rgba(79, 70, 229, 0.9) !important;
  color: #FFFFFF !important;
  box-shadow: 0 10px 22px -10px rgba(79, 70, 229, 0.72) !important;
}
.stButton > button[kind="primary"] p,
.stDownloadButton > button[kind="primary"] p,
.stFormSubmitButton > button[kind="primary"] p,
.stFormSubmitButton > button[kind="primaryFormSubmit"] p,
button[data-testid="stBaseButton-primary"] p,
button[data-testid="stBaseButton-primaryFormSubmit"] p {
  color: #FFFFFF !important;
  font-weight: 650 !important;
}
.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  background: linear-gradient(135deg, #4338CA 0%, #4F46E5 100%) !important;
  color: #FFFFFF !important;
  transform: translateY(-1px);
  box-shadow: 0 14px 26px -12px rgba(67, 56, 202, 0.85) !important;
}

/* Disabled button clarity */
.stButton > button:disabled,
.stFormSubmitButton > button:disabled {
  opacity: 0.55 !important;
  transform: none !important;
  box-shadow: none !important;
}

/* Bordered card wrappers (Streamlit 1.69 uses stVerticalBlockBorderWrapper or stVerticalBlock with border) */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF;
  border: 1px solid var(--border) !important;
  border-radius: 16px !important;
  box-shadow: var(--shadow-card);
  padding: 1.05rem 1.15rem 1.15rem !important;
  margin-bottom: 0.35rem;
}
[data-testid="stVerticalBlockBorderWrapper"] > div {
  padding: 0 !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {
  box-shadow: none;
  border-radius: 12px !important;
  padding: 0.8rem 0.9rem !important;
}

/* Newer Streamlit bordered container fallback */
[data-testid="stVerticalBlock"][style*="border"] {
  background: #FFFFFF;
  border-radius: 16px !important;
  box-shadow: var(--shadow-card);
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
  gap: 0.3rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 0.5rem;
}
.stTabs [data-baseweb="tab"] {
  height: auto;
  padding: 0.58rem 0.95rem;
  font-size: 0.84rem;
  font-weight: 600;
  color: #64748B;
  background: transparent;
  border-radius: 10px 10px 0 0;
  transition: all 0.15s ease;
}
.stTabs [data-baseweb="tab"]:hover { color: #4F46E5; background: #F8FAFF; }
.stTabs [aria-selected="true"] { color: #4F46E5 !important; background: #EEF2FF; }
.stTabs [data-baseweb="tab-highlight"] { background-color: #4F46E5; height: 2.5px; }
.stTabs [data-baseweb="tab-border"] { background-color: transparent; }

/* Form inputs */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  border-radius: 10px !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color: #6366F1 !important;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.13) !important;
}
[data-testid="stWidgetLabel"] p {
  font-size: 0.74rem !important;
  font-weight: 650 !important;
  color: #475569 !important;
  letter-spacing: 0.015em;
}

[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid var(--border); }
[data-testid="stExpander"] details { border-radius: 12px; border: 1px solid var(--border); background: #FFFFFF; }
[data-testid="stExpander"] summary p { font-size: 0.82rem; font-weight: 600; color: #334155; }
[data-testid="stAlert"] { border-radius: 12px; font-size: 0.83rem; }
[data-testid="stFileUploader"] section { border-radius: 12px; border: 1.5px dashed #CBD5E1; background: #FBFCFE; padding: 1.1rem; }

/* Chat & Assistant */
[data-testid="stChatMessage"] {
  background: #FFFFFF;
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 1rem 1.15rem !important;
  margin-bottom: 0.75rem;
  box-shadow: var(--shadow-card);
}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p { font-size: 0.885rem; line-height: 1.62; color: #1E293B; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] li { font-size: 0.87rem; line-height: 1.58; color: #334155; }
[data-testid="stChatMessage"] .stButton > button {
  white-space: normal !important;
  text-align: left !important;
  height: auto !important;
  min-height: 2.3rem !important;
  line-height: 1.32 !important;
  padding: 0.42rem 0.68rem !important;
  font-size: 0.76rem !important;
  font-weight: 550 !important;
  color: #334155 !important;
  background: #F8FAFC !important;
  border-color: #E2E8F0 !important;
}
[data-testid="stChatMessage"] .stButton > button:hover {
  background: #EEF2FF !important;
  border-color: #818CF8 !important;
  color: #4338CA !important;
}
[data-testid="stChatInput"] {
  border-radius: 14px;
  box-shadow: 0 8px 24px -16px rgba(15, 23, 42, 0.25);
}
[data-testid="stChatInput"] textarea { font-size: 0.9rem; }

/* Report preview typography */
.st-key-report_summary_card h1 { font-size: 1.48rem !important; font-weight: 800 !important; letter-spacing: -0.025em; margin-top: 0.2rem !important; color: #0F172A !important; }
.st-key-report_summary_card h2 { font-size: 1.05rem !important; font-weight: 700 !important; margin-top: 1.15rem !important; padding-bottom: 0.3rem; border-bottom: 1px solid #EEF2F7; color: #1E293B !important; }
.st-key-report_summary_card p, .st-key-report_summary_card li { font-size: 0.855rem !important; line-height: 1.62 !important; color: #334155 !important; }

.streamlit-expanderHeader { font-size: 0.84rem; }
hr { border-color: var(--border); }

.empty-state { text-align: center; padding: 2.2rem 1rem; border: 1.5px dashed #CBD5E1; border-radius: 16px; background: #FBFCFE; }
.empty-title { font-weight: 700; color: #334155; font-size: 0.95rem; }
.empty-hint { color: #94A3B8; font-size: 0.8rem; margin-top: 0.3rem; }

.chat-meta { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; margin: 0.55rem 0 0.25rem; }
.chat-meta .meta-text { font-size: 0.7rem; color: #94A3B8; }
.suggestion-label { font-size: 0.65rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: #64748B; margin: 0.75rem 0 0.3rem; }
.flow-step { display: flex; gap: 0.6rem; align-items: flex-start; margin-bottom: 0.6rem; }
.flow-step:last-child { margin-bottom: 0.1rem; }
.flow-num {
  width: 22px; height: 22px; border-radius: 7px;
  background: #EEF2FF; color: #4338CA; border: 1px solid #DCE3FF;
  font-size: 0.7rem; font-weight: 750; display: flex; align-items: center; justify-content: center; flex: none;
}
.flow-text { font-size: 0.76rem; color: #475569; line-height: 1.46; }
.flow-text b { color: #0F172A; }

.app-footer {
  text-align: center; color: #94A3B8; font-size: 0.72rem;
  margin-top: 2.2rem; padding-top: 1rem; border-top: 1px solid rgba(226, 232, 240, 0.75);
}

.hero-strip {
  display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
  background: linear-gradient(120deg, #111C3A 0%, #312E81 55%, #4F46E5 100%);
  border-radius: 18px; padding: 1.15rem 1.35rem; color: #E0E7FF; margin-bottom: 1rem;
  box-shadow: 0 22px 44px -28px rgba(49, 46, 129, 0.8);
}
.hero-strip .hero-title { color: #FFFFFF; font-weight: 750; font-size: 1.02rem; letter-spacing: -0.01em; }
.hero-strip .hero-text { color: #C7D2FE; font-size: 0.8rem; margin-top: 0.2rem; max-width: 640px; line-height: 1.5; }
.hero-strip .hero-mark { width: 40px; height: 40px; border-radius: 12px; background: rgba(255,255,255,0.12); display: flex; align-items: center; justify-content: center; color: #A5B4FC; flex: none; }
.hero-strip .hero-left { display: flex; align-items: center; gap: 0.8rem; }

/* Responsive tweak */
@media (max-width: 960px) {
  .login-hero { min-height: 360px; padding: 1.8rem 1.5rem; }
  .login-hero h1 { font-size: 1.75rem; }
  .kpi-value { font-size: 1.4rem; }
  .page-title { font-size: 1.6rem; }
}
"""
