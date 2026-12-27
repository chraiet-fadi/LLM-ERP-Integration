"""Design system: palette, inline SVG icons and global CSS for the Streamlit UI."""
from __future__ import annotations

PALETTE = {
    "bg": "#F4F6FB",
    "surface": "#FFFFFF",
    "ink": "#0F172A",
    "muted": "#64748B",
    "border": "#E8ECF4",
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
  --ink: #0F172A;
  --muted: #64748B;
  --border: #E8ECF4;
  --bg: #F4F6FB;
}

html, body, .stApp, [class*="css"] {
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
}

.stApp {
  background:
    radial-gradient(1100px 520px at 88% -12%, rgba(199, 210, 254, 0.55) 0%, rgba(244, 246, 251, 0) 60%),
    radial-gradient(900px 480px at -10% 10%, rgba(186, 230, 253, 0.35) 0%, rgba(244, 246, 251, 0) 55%),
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
  padding-top: 2.1rem !important;
  padding-bottom: 4rem !important;
  max-width: 1500px;
}

/* ---------------------------------------------------------------- Sidebar */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0B1220 0%, #111A33 52%, #0F172A 100%);
  border-right: 1px solid rgba(148, 163, 184, 0.12);
}
[data-testid="stSidebar"] > div:first-child { padding-top: 1.1rem; }
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label { color: #CBD5E1; }
[data-testid="stSidebar"] .stRadio > div { gap: 0.1rem; }
[data-testid="stSidebar"] .stRadio label {
  padding: 0.48rem 0.7rem;
  border-radius: 10px;
  transition: background 0.15s ease, color 0.15s ease;
  width: 100%;
  margin: 0;
}
[data-testid="stSidebar"] .stRadio label:hover { background: rgba(99, 102, 241, 0.16); }
[data-testid="stSidebar"] .stRadio label:has(input:checked) {
  background: linear-gradient(90deg, rgba(79, 70, 229, 0.95), rgba(99, 102, 241, 0.62));
  box-shadow: 0 10px 24px -14px rgba(99, 102, 241, 0.9);
}
[data-testid="stSidebar"] .stRadio label:has(input:checked) p { color: #FFFFFF !important; font-weight: 650; }
[data-testid="stSidebar"] .stRadio label p { font-size: 0.86rem; font-weight: 500; }
[data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child { display: none; }
[data-testid="stSidebar"] .stButton > button {
  background: rgba(148, 163, 184, 0.08);
  color: #E2E8F0;
  border: 1px solid rgba(148, 163, 184, 0.2);
  border-radius: 10px;
  font-size: 0.82rem;
  font-weight: 600;
  width: 100%;
}
[data-testid="stSidebar"] .stButton > button:hover {
  background: rgba(99, 102, 241, 0.24);
  border-color: rgba(129, 140, 248, 0.55);
  color: #FFFFFF;
}
[data-testid="stSidebar"] .stDownloadButton > button {
  background: rgba(148, 163, 184, 0.08);
  color: #E2E8F0;
  border: 1px solid rgba(148, 163, 184, 0.2);
  font-size: 0.8rem;
}

.side-brand { display: flex; align-items: center; gap: 0.7rem; padding: 0.15rem 0.3rem 0.85rem; }
.side-brand-mark {
  width: 40px; height: 40px; border-radius: 12px;
  background: linear-gradient(135deg, #6366F1 0%, #22D3EE 100%);
  display: flex; align-items: center; justify-content: center;
  color: #FFFFFF; box-shadow: 0 10px 24px -10px rgba(99, 102, 241, 0.85);
  flex: none;
}
.side-brand-name { color: #F8FAFC !important; font-weight: 750; font-size: 1.02rem; letter-spacing: -0.02em; line-height: 1.15; }
.side-brand-sub { color: #94A3B8 !important; font-size: 0.64rem; letter-spacing: 0.13em; text-transform: uppercase; font-weight: 600; margin-top: 2px; }
.side-label { color: #64748B !important; font-size: 0.64rem; font-weight: 700; letter-spacing: 0.15em; text-transform: uppercase; margin: 0.95rem 0.35rem 0.3rem; }
.side-divider { height: 1px; background: rgba(148, 163, 184, 0.14); margin: 0.9rem 0.3rem; }
.side-user {
  background: rgba(148, 163, 184, 0.08);
  border: 1px solid rgba(148, 163, 184, 0.14);
  border-radius: 12px; padding: 0.65rem 0.75rem; margin: 0.6rem 0.1rem 0.2rem;
  display: flex; align-items: center; gap: 0.6rem;
}
.side-avatar {
  width: 32px; height: 32px; border-radius: 9px; flex: none;
  background: rgba(99, 102, 241, 0.25); color: #C7D2FE !important;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 0.78rem;
}
.side-user-name { color: #E2E8F0 !important; font-weight: 600; font-size: 0.8rem; line-height: 1.2; }
.side-user-role { color: #94A3B8 !important; font-size: 0.68rem; margin-top: 1px; }
.side-status { display: flex; align-items: center; gap: 0.45rem; font-size: 0.72rem; color: #94A3B8 !important; margin: 0.45rem 0.3rem 0; }
.side-status b { color: #CBD5E1 !important; font-weight: 600; }
.side-dot { width: 7px; height: 7px; border-radius: 50%; background: #34D399; box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.16); flex: none; }
.side-dot.off { background: #FBBF24; box-shadow: 0 0 0 3px rgba(251, 191, 36, 0.16); }

/* ---------------------------------------------------------------- Headers */
.page-eyebrow { font-size: 0.7rem; font-weight: 700; letter-spacing: 0.15em; text-transform: uppercase; color: #6366F1; margin-bottom: 0.35rem; }
.page-title { font-size: 1.95rem; font-weight: 800; letter-spacing: -0.035em; color: #0F172A; line-height: 1.12; margin: 0 0 0.4rem 0; }
.page-subtitle { color: #64748B; font-size: 0.93rem; line-height: 1.55; max-width: 880px; margin-bottom: 1.15rem; }

.section-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; margin: 1.5rem 0 0.7rem; }
.section-title { font-size: 1.06rem; font-weight: 700; letter-spacing: -0.015em; color: #0F172A; }
.section-sub { font-size: 0.8rem; color: #64748B; margin-top: 0.18rem; }
.section-title-sm { font-size: 0.92rem; font-weight: 700; color: #0F172A; letter-spacing: -0.01em; margin: 0.1rem 0 0.2rem; }
.section-sub-sm { font-size: 0.76rem; color: #94A3B8; margin-bottom: 0.3rem; }

/* --------------------------------------------------------------- KPI cards */
.kpi-card {
  background: #FFFFFF; border: 1px solid var(--border); border-radius: 16px;
  padding: 1rem 1.05rem 0.95rem 1.15rem; position: relative; overflow: hidden; height: 100%;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03), 0 14px 32px -26px rgba(15, 23, 42, 0.35);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.kpi-card:hover { transform: translateY(-2px); box-shadow: 0 18px 40px -26px rgba(15, 23, 42, 0.45); }
.kpi-card::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--accent, #4F46E5); }
.kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.55rem; }
.kpi-label { font-size: 0.72rem; font-weight: 650; letter-spacing: 0.05em; text-transform: uppercase; color: #64748B; }
.kpi-icon {
  width: 30px; height: 30px; border-radius: 9px; flex: none;
  display: flex; align-items: center; justify-content: center;
  background: var(--icon-bg, #EEF2FF); color: var(--accent, #4F46E5);
}
.kpi-value { font-size: 1.62rem; font-weight: 800; letter-spacing: -0.035em; color: #0F172A; line-height: 1.1; }
.kpi-delta { display: inline-flex; align-items: center; gap: 0.25rem; margin-top: 0.5rem; font-size: 0.72rem; font-weight: 650; padding: 0.15rem 0.5rem; border-radius: 999px; white-space: nowrap; }
.kpi-delta.up, .kpi-delta.good { color: #047857; background: #ECFDF5; }
.kpi-delta.down, .kpi-delta.bad { color: #B91C1C; background: #FEF2F2; }
.kpi-delta.warn { color: #92400E; background: #FFFBEB; }
.kpi-delta.flat { color: #475569; background: #F1F5F9; }
.kpi-note { font-size: 0.71rem; color: #94A3B8; margin-top: 0.42rem; line-height: 1.35; }

/* ------------------------------------------------------------------ Pills */
.pill { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.22rem 0.62rem; border-radius: 999px; font-size: 0.7rem; font-weight: 650; border: 1px solid transparent; white-space: nowrap; }
.pill-demo { background: #FEF3C7; color: #92400E; border-color: #FDE68A; }
.pill-online { background: #DCFCE7; color: #166534; border-color: #BBF7D0; }
.pill-info { background: #EEF2FF; color: #4338CA; border-color: #C7D2FE; }
.pill-critical { background: #FEE2E2; color: #B91C1C; border-color: #FECACA; }
.pill-high { background: #FFEDD5; color: #C2410C; border-color: #FED7AA; }
.pill-medium { background: #FEF9C3; color: #A16207; border-color: #FEF08A; }
.pill-low { background: #DCFCE7; color: #166534; border-color: #BBF7D0; }
.pill-neutral { background: #F1F5F9; color: #475569; border-color: #E2E8F0; }

/* ---------------------------------------------------------------- Alerts */
.alert-row { display: flex; gap: 0.7rem; padding: 0.7rem 0.8rem; border: 1px solid #EEF2F7; border-radius: 12px; background: #FBFCFE; margin-bottom: 0.45rem; }
.alert-dot { width: 8px; height: 8px; border-radius: 50%; margin-top: 0.42rem; flex: none; }
.alert-dot.Critical, .alert-dot.High { background: #EF4444; box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.12); }
.alert-dot.Medium { background: #F59E0B; box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.14); }
.alert-dot.Low { background: #10B981; box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.14); }
.alert-head { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
.alert-title { font-weight: 650; font-size: 0.84rem; color: #0F172A; }
.alert-module { font-size: 0.64rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #94A3B8; }
.alert-msg { font-size: 0.78rem; color: #64748B; line-height: 1.45; margin-top: 0.15rem; }

/* -------------------------------------------------------- Insight / recs */
.rec-card { background: #FFFFFF; border: 1px solid var(--border); border-radius: 14px; padding: 0.85rem 0.95rem; margin-bottom: 0.6rem; box-shadow: 0 8px 24px -22px rgba(15, 23, 42, 0.35); }
.rec-head { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; margin-bottom: 0.3rem; }
.rec-title { font-weight: 700; font-size: 0.88rem; color: #0F172A; letter-spacing: -0.01em; }
.rec-line { font-size: 0.79rem; color: #475569; line-height: 1.5; margin-top: 0.18rem; }
.rec-line b { color: #0F172A; font-weight: 650; }
.insight { border-radius: 14px; padding: 0.85rem 0.95rem; border: 1px solid #E0E7FF; background: linear-gradient(135deg, #F5F7FF 0%, #FFFFFF 100%); }
.insight.warn { border-color: #FDE68A; background: linear-gradient(135deg, #FFFBEB 0%, #FFFFFF 100%); }
.insight.danger { border-color: #FECACA; background: linear-gradient(135deg, #FEF2F2 0%, #FFFFFF 100%); }
.insight.success { border-color: #BBF7D0; background: linear-gradient(135deg, #F0FDF4 0%, #FFFFFF 100%); }
.insight-title { font-weight: 700; font-size: 0.86rem; color: #0F172A; margin-bottom: 0.25rem; display: flex; align-items: center; gap: 0.4rem; }
.insight-body { font-size: 0.8rem; color: #475569; line-height: 1.55; }
.insight-body b { color: #0F172A; }

/* ----------------------------------------------------------- Login screen */
.login-hero {
  background: linear-gradient(150deg, #0B1220 0%, #1E1B4B 48%, #4338CA 100%);
  border-radius: 22px; padding: 2.5rem 2.3rem; min-height: 600px; color: #E2E8F0;
  position: relative; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 30px 60px -30px rgba(30, 27, 75, 0.6);
}
.login-hero::before {
  content: ""; position: absolute; width: 380px; height: 380px; border-radius: 50%;
  right: -120px; top: -120px; background: radial-gradient(circle, rgba(34, 211, 238, 0.32), transparent 65%);
}
.login-hero::after {
  content: ""; position: absolute; width: 320px; height: 320px; border-radius: 50%;
  left: -100px; bottom: -120px; background: radial-gradient(circle, rgba(129, 140, 248, 0.35), transparent 65%);
}
.login-hero > * { position: relative; z-index: 1; }
.login-hero h1 { color: #FFFFFF !important; font-size: 2.2rem; font-weight: 800; letter-spacing: -0.035em; line-height: 1.12; margin: 1.2rem 0 0.8rem; }
.login-hero p { color: #C7D2FE !important; font-size: 0.95rem; line-height: 1.6; max-width: 440px; }
.login-feature { display: flex; gap: 0.7rem; align-items: flex-start; margin-top: 0.85rem; }
.login-feature-icon { width: 34px; height: 34px; border-radius: 10px; flex: none; background: rgba(255, 255, 255, 0.1); border: 1px solid rgba(255, 255, 255, 0.14); display: flex; align-items: center; justify-content: center; color: #A5B4FC; }
.login-feature-title { color: #F8FAFC !important; font-weight: 650; font-size: 0.86rem; }
.login-feature-text { color: #A5B4FC !important; font-size: 0.77rem; line-height: 1.45; }
.login-brand { display: flex; align-items: center; gap: 0.65rem; }
.login-brand-mark { width: 38px; height: 38px; border-radius: 11px; background: linear-gradient(135deg, #6366F1, #22D3EE); display: flex; align-items: center; justify-content: center; color: #fff; }
.login-brand-name { color: #F8FAFC !important; font-weight: 750; font-size: 1rem; letter-spacing: -0.01em; }
.login-title { font-size: 1.45rem; font-weight: 800; letter-spacing: -0.03em; color: #0F172A; }
.login-sub { color: #64748B; font-size: 0.86rem; margin: 0.25rem 0 1rem; }
.demo-creds { margin-top: 0.9rem; background: #F8FAFC; border: 1px dashed #CBD5E1; border-radius: 12px; padding: 0.7rem 0.8rem; font-size: 0.76rem; color: #475569; line-height: 1.6; }
.demo-creds b { color: #0F172A; }
.demo-creds code { background: #EEF2FF; color: #4338CA; padding: 0.05rem 0.35rem; border-radius: 5px; font-size: 0.74rem; }

/* ------------------------------------------------------- Streamlit widgets */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
  border-radius: 10px; font-weight: 600; font-size: 0.84rem;
  border: 1px solid #E2E8F0; background: #FFFFFF; color: #0F172A;
  transition: all 0.15s ease; min-height: 2.3rem;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #4F46E5; color: #4F46E5; background: #F8FAFF;
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
  background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
  border: none; color: #FFFFFF;
  box-shadow: 0 10px 22px -12px rgba(79, 70, 229, 0.85);
}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
  background: linear-gradient(135deg, #4338CA 0%, #4F46E5 100%); color: #FFFFFF;
}

[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF;
  border: 1px solid var(--border) !important;
  border-radius: 16px !important;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03), 0 16px 36px -30px rgba(15, 23, 42, 0.35);
  padding: 0.35rem 0.55rem 0.5rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {
  box-shadow: none; border-radius: 12px !important;
}

.stTabs [data-baseweb="tab-list"] { gap: 0.2rem; border-bottom: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] {
  height: auto; padding: 0.55rem 0.85rem; font-size: 0.84rem; font-weight: 600;
  color: #64748B; background: transparent; border-radius: 10px 10px 0 0;
}
.stTabs [data-baseweb="tab"]:hover { color: #4F46E5; background: #F8FAFF; }
.stTabs [aria-selected="true"] { color: #4F46E5 !important; background: #EEF2FF; }
.stTabs [data-baseweb="tab-highlight"] { background-color: #4F46E5; height: 2px; }
.stTabs [data-baseweb="tab-border"] { background-color: transparent; }

[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  border-radius: 10px !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color: #6366F1 !important; box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.12) !important;
}
[data-testid="stWidgetLabel"] p { font-size: 0.76rem !important; font-weight: 600 !important; color: #475569 !important; letter-spacing: 0.01em; }

[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid var(--border); }
[data-testid="stExpander"] details { border-radius: 12px; border: 1px solid var(--border); background: #FFFFFF; }
[data-testid="stExpander"] summary p { font-size: 0.82rem; font-weight: 600; color: #334155; }
[data-testid="stAlert"] { border-radius: 12px; font-size: 0.82rem; }
[data-testid="stFileUploader"] section { border-radius: 12px; border: 1px dashed #CBD5E1; background: #FBFCFE; }
[data-testid="stChatMessage"] { background: transparent; padding: 0.15rem 0; }
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p { font-size: 0.89rem; line-height: 1.6; }
[data-testid="stChatInput"] { border-radius: 14px; }
[data-testid="stChatInput"] textarea { font-size: 0.9rem; }

.streamlit-expanderHeader { font-size: 0.84rem; }
hr { border-color: var(--border); }

.empty-state { text-align: center; padding: 2.2rem 1rem; border: 1px dashed #CBD5E1; border-radius: 16px; background: #FBFCFE; }
.empty-title { font-weight: 700; color: #334155; font-size: 0.95rem; }
.empty-hint { color: #94A3B8; font-size: 0.8rem; margin-top: 0.3rem; }

.chat-meta { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; margin: 0.35rem 0 0.2rem; }
.chat-meta .meta-text { font-size: 0.68rem; color: #94A3B8; }
.suggestion-label { font-size: 0.68rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #94A3B8; margin: 0.7rem 0 0.25rem; }
.flow-step { display: flex; gap: 0.55rem; align-items: flex-start; margin-bottom: 0.55rem; }
.flow-num { width: 20px; height: 20px; border-radius: 6px; background: #EEF2FF; color: #4338CA; font-size: 0.68rem; font-weight: 700; display: flex; align-items: center; justify-content: center; flex: none; }
.flow-text { font-size: 0.76rem; color: #475569; line-height: 1.45; }
.flow-text b { color: #0F172A; }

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
"""
