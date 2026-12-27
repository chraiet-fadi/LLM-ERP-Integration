# Screenshots

All screenshots in `assets/screenshots/` are real captures of the running Streamlit application (synthetic dataset, seed 42, window 2023-01-01 → 2026-11-30) at a 1600 px viewport width.

| File | Page / state | Viewport | Size | Notes |
|---|---|---|---:|---|
| `login.png` | Login page (auth enabled) | 1600 × 1000 | ~426 KB | Brand hero, sign-in card, demo accounts |
| `overview.png` | Executive Dashboard | 1600 × 1750 | ~334 KB | 8 KPI cards, charts, alerts, recommendations, activity |
| `assistant.png` | AI Business Assistant | 1600 × 1550 | ~370 KB | Demo-mode badge, question "Give me a complete business performance analysis.", verified answer, suggestions panel |
| `sales.png` | Sales Management | 1600 × 1450 | ~242 KB | KPIs, trend, region/category/product charts, tables |
| `inventory.png` | Inventory Management | 1600 × 1450 | ~268 KB | Stock KPIs, warehouse chart, status donut, tabs |
| `finance.png` | Financial Management | 1600 × 1500 | ~251 KB | P&L KPIs, trend, expense breakdown, invoice status |
| `hr.png` | Human Resources | 1600 × 1500 | ~222 KB | Workforce KPIs, headcount, salary, attendance, recruitment charts |
| `procurement.png` | Procurement Management | 1600 × 1500 | ~285 KB | Purchase KPIs, spend trend, PO status, supplier scatter/scores |
| `reports.png` | Reports & Exports | 1600 × 1600 | ~381 KB | Report builder, executive summary, KPI snapshot |
| `data_management.png` | Data Management | 1600 × 1400 | ~164 KB | Import CSV tab, database status and sample-data tabs |

## How the screenshots were captured

`scripts/capture_screenshots.py` automates the capture:

1. Ensures the synthetic database exists (`ensure_database`).
2. Starts a temporary Streamlit server with authentication for the login shot, then a second server with `AUTH_ENABLED=false` for the application pages.
3. Launches headless Brave (Flatpak) with a Chrome DevTools Protocol port and reuses it if already running.
4. For each page, opens a new tab at a deep link (`/?page=...`, and `/?page=AI%20Business%20Assistant&ask=...` for the assistant), waits until the expected `.page-title` is present, Streamlit spinners are gone and (for the assistant) at least three chat messages exist, waits for charts/fonts, sets the viewport height and captures a PNG via `Page.captureScreenshot`.
5. Saves the PNGs directly to `assets/screenshots/` and cleanly closes Brave.

```bash
source .venv/bin/activate
python scripts/capture_screenshots.py                  # all screenshots
python scripts/capture_screenshots.py --only overview,assistant
```

Requirements for the capture script: Flatpak Brave (`flatpak run com.brave.Browser`), `websockets`, `requests` and `pillow` (all present in the project environment). On systems without Flatpak Brave, open the app manually and capture screenshots with any screenshot tool; the deep links make this easy:

- `http://localhost:8501/?page=Executive%20Dashboard`
- `http://localhost:8501/?page=AI%20Business%20Assistant&ask=What%20are%20the%20total%20sales%3F`
- `http://localhost:8501/?page=Sales%20Management`
- `http://localhost:8501/?page=Inventory%20Management`
- `http://localhost:8501/?page=Financial%20Management`
- `http://localhost:8501/?page=Human%20Resources`
- `http://localhost:8501/?page=Procurement%20Management`
- `http://localhost:8501/?page=Reports%20%26%20Exports`
- `http://localhost:8501/?page=Data%20Management`

## Verification

The capture script confirms the rendered DOM (expected page title, no spinners, chat message count for the assistant) before saving each file. Captured files were additionally checked programmatically for size, dimensions, colour diversity and the presence of the dark sidebar, confirming they are not blank or loading frames. The screenshots were not visually inspected by the authoring model (text-only model); open the PNGs to review them directly.

> Re-running the generator with a different `RANDOM_SEED`, `DATA_START` or `DATA_END` changes the numbers shown in the screenshots; recapture after changing the dataset configuration.
