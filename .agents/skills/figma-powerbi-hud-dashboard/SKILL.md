---
name: figma-powerbi-hud-dashboard
description: >-
  Builds, upgrades, and synchronizes custom Dark HUD Power BI (.pbip) dashboards
  using HTML Content Secure, native synchronized Dropdown slicers, SVG charts
  inspired by 100.datavizproject.com, Power BI Modeling MCP, and Figma Console MCP.
  Use when designing or replicating multi-page executive dashboards across Power BI
  and Figma with custom SVG visuals, hover tooltips, visual QA via Playwright PNG/PDF
  renders, and 100% filter-dynamic business KPIs.
---

# Figma + Power BI Dark HUD Dashboard Workflow

End-to-end runbook for creating executive-grade multi-page Power BI `.pbip` dashboards with **HTML Content Secure**, **native synced Dropdown slicers**, **SVG visualizations inspired by [100.datavizproject.com](https://100.datavizproject.com/)**, and **synchronized Figma frames**.

## Prerequisites & Safety Checks

1. **Verify MCPs before modifying anything:**
   - **Figma Console MCP:** call `figma_get_status` with `{ "probe": true }`. Confirm the target `fileKey` is listed in `connectedFiles`. Always pass `fileKey` explicitly on every `figma_execute` call when multiple Figma files are open.
   - **Power BI Modeling MCP:** call `connection_operations` with `{ "operation": "ListLocalInstances" }`. Note the exact `port` and `processId` of the target `.pbip` window.
2. **Protect unrelated work:** never stop/modify other open `PBIDesktop`/`msmdsrv` instances or unrelated Figma files/backup pages. Never commit or print tokens (`~/.secrets/`).
3. **Version locally first:** create a local Git checkpoint before large edits. Do not push unless the user asks.

## Reference Guides

- Chart catalog & educational Spanish titles (inspired by `100.datavizproject.com`): [references/chart-patterns.md](./references/chart-patterns.md)
- PBIP visual layout, HTML Content Secure container rules, slicer `syncGroup`, tooltips & pitfalls: [references/pbip-secure-layout.md](./references/pbip-secure-layout.md)

## End-to-End 7-Stage Workflow

### 1. Semantic Model & Business-KPI Planning
- Design a clean star schema (`fact_*` + `dim_*` + optional segmentation tables).
- Audit data grain before authoring KPIs (e.g., group repeat customers by persistent person ID, never order-level customer ID).
- **Use 100% filter-dynamic business KPIs on executive dashboards.** Do **not** embed static offline ML/NLP evaluation metrics (`ROC-AUC`, `F1`, `OOB threshold`, `TF-IDF coef`, etc.) into executive KPI cards or chart panels unless explicitly requested — those numbers do not react to slicers and belong in notebooks/ML apps. If keeping text-analysis insights (e.g., top complaint terms), express weights on an intuitive `0–100` scale paired with live dynamic metrics.
- Plan 3–5 focused `1280×720` (16:9) pages, each with 4 KPI cards and 2–6 complementary charts chosen from [references/chart-patterns.md](./references/chart-patterns.md).

### 2. PBIP Scaffold (HTML Content Secure + Native Synced Slicers)
- Use visual type `htmlContent443BE3AD55E043BF878BED274D3A6865` (HTML Content Secure), `report/3.5.0`, and `visualContainer/2.7.0`.
- Split each page into:
  - **Top bar (`y: 12, height: 64`):** left header visual (`x: 20, w: 484`), 3 native Dropdown slicers (`x: 514/660/834`, synced via `syncGroup`), and right badge visual (`x: 1040, w: 220`).
  - **Body visual (`x: 0, y: 82, w: 1280, h: 638`):** single `HTML Content Secure` visual rendering the 4 KPI cards and all page charts inside a `viewBox='0 82 1280 638'` `<svg>`.
- Follow exact JSON/padding/sync specs in [references/pbip-secure-layout.md](./references/pbip-secure-layout.md).

### 3. Generate DAX Measures from Python (`build_dax.py`)
- Generate all `HUD_0X_*` body measures and `HUD_0X_Header_L/R` measures programmatically from Python into `powerbi/dax/HUD_*.dax`.
- Apply these mandatory guardrails inside `build_dax.py`:
  - **Locale-safe SVG numbers:** wrap every decimal coordinate/dasharray/value inside `SUBSTITUTE(FORMAT(val, "0.0"), ",", ".")` so European/LATAM locales never emit invalid SVG commas.
  - **Self-proportioned inline SVG headers:** render `Header_L` (`viewBox='0 0 484 60'`) and `Header_R` (`viewBox='0 0 220 60'`) as inline `<svg>` inside a `<div>`, **not** CSS flex `height:100%` (which collapses vertically inside `.htmlViewerEntry`).
  - **Educational jargon-free titles:** avoid chart-type names (`Lollipop`, `Dumbbell`, `Nightingale`, `Waffle`, `Likert`, `Slopegraph`, `Treemap`, etc.) in visible `<text>` labels. Use plain, educational Spanish titles explaining what the reader learns.
  - **DOMPurify-safe hover tooltips:** place a subtle `?` badge at top-right of each chart card, set `pointer-events:none` on `<svg>`, and overlay transparent `position:absolute` HTML `<div>`s with native `title='...'` attributes (newlines encoded as `&#10;`, no literal quotes inside tooltip copy) explaining metric definition + source table.
  - **Automated assertions:** fail generation on duplicate `VAR` names (case-insensitive), unexpanded Python template braces (`{`, `f"<`, `info_badge_svg`), or forbidden jargon/ML tokens inside visible `<text>` nodes.

### 4. Sync `_Medidas.tmdl` & Verify Live in Power BI Desktop
- Sync generated `powerbi/dax/HUD_*.dax` files into `SemanticModel/definition/tables/_Medidas.tmdl` via a Python script (preserve `lineageTag` and `displayFolder`).
- Restart **only** the target `PBIDesktop` + `msmdsrv` PIDs to reload TMDL cleanly from disk, reconnect via `connection_operations`, and run `model_operations` `{ "operation": "RefreshWithXMLA", "refreshType": "Full" }`.
- Execute live `dax_query_operations` for:
  - All header measures (`Header_L` / `Header_R`).
  - All body measures (default unfiltered state).
  - At least 2 cross-filter queries (e.g., a state filter + a year filter) confirming every KPI, chart value, badge, and center callout recalculates dynamically.
- Validate every returned HTML string:
  - Strict XML parse (`xml.etree.ElementTree.fromstring`) on every `<svg>...</svg>`.
  - Zero literal `NaN`, `Infinity`, `undefined`, or `null` (use case-sensitive matching — case-insensitive `nan` falsely matches Spanish words like `dominan`).
  - Exact expected tooltip `title='` count per page.

### 5. Render 2× PNGs, Vector PDF & Visual QA
- Build a composite HTML page per report page matching exact coordinates (`1280×720`) with header SVG, mocked native Dropdown slicers (`y: 12, height: 64`), and live body output (`y: 82, height: 638`).
- Render via Playwright Chromium (`device_scale_factor=2` for crisp `docs/dashboard_0X_*.png`, plus `page.pdf(width="1280px", height="720px", print_background=True)` for `powerbi/*.pdf`).
- Produce strict-XML combined `1280×720` SVGs (top bar + body) for Figma import.
- Visually inspect **every modified PNG** via `read_file` to verify spacing, pill padding, text legibility, zero overlaps, and clean alignment.

### 6. Synchronize Frames in Figma (`figma-console-mcp`)
- Target a dedicated Figma page (e.g., `Olist · Dashboard HUD`) and leave backup pages untouched.
- Import each `1280×720` SVG **sequentially** via `figma_execute` using an **inline SVG string** (never `fetch('http://127.0.0.1:...')` — Figma's sandbox blocks local HTTP fetches):
  - `await page.loadAsync()`
  - Remove any prior duplicate frame with the same name
  - `const node = figma.createNodeFromSvg(svg); node.name = frameName; node.resize(1280, 720); node.x = targetX; node.y = 0; page.appendChild(node);`
  - Space frames horizontally with `80px` gap (`x = 0, 1360, 2720, 4080, 5440`).
  - Verify `await node.exportAsync({ format: "PNG", constraint: { type: "SCALE", value: 1 } })` returns `bytes.length > 0`.
- Run a final persistence check confirming exact frame count, names, `1280×720` dimensions, coordinates, and that backup pages remain intact.

### 7. Test, Checkpoint & Summarize
- Run project tests (e.g., `pytest -q`).
- Stage only project deliverables and commit locally (`git status -sb; git log -n 5 --oneline`). Do not push unless requested.
- Summarize live verified metrics, Figma frame IDs, commit SHAs, and clickable `file:///` links.
