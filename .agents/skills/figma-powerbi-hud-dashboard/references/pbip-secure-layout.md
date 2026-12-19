# PBIP Layout, HTML Content Secure & Pitfall Reference

## 1. Visual Versions & Palette Tokens

- **HTML Content Secure visual type:** `htmlContent443BE3AD55E043BF878BED274D3A6865`
- **Schema versions:** `report/3.5.0`, `visualContainer/2.7.0`
- **Dark HUD Palette:**
  - Canvas background: `#141126`
  - Primary card fill: `#1D2035`
  - Recessed inner surface / pills: `#181A2E`
  - Track / inactive element: `#2A2F4D`
  - Slicer border: `#22596B`
  - Primary gradient: `#00E5D1` / `#14F1D9` → `#2563EB` / `#3B82F6`
  - Warning gradient: `#F59E0B` → `#EF4444` (text `#FBBF24` / `#F87171`)
  - Secondary accent: `#8B5CF6` (text `#A78BFA`)
  - Primary text: `#F8FAFC` · Secondary text: `#909DBE`
- **Typography:** `Segoe UI, Inter, Arial, sans-serif` (Space Grotesk / Inter in Figma).

## 2. Exact `1280×720` Page Geometry

| Visual | `x` | `y` | `width` | `height` | Type |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `v_hdr_left` | `20` | `12` | `484` | `64` | HTML Content Secure (`HUD_0X_Header_L`) |
| `v_slicer_anio` | `514` | `12` | `136` | `64` | Native Dropdown Slicer (`syncGroup: sg_anio`) |
| `v_slicer_estado` | `660` | `12` | `164` | `64` | Native Dropdown Slicer (`syncGroup: sg_estado`) |
| `v_slicer_segmento` | `834` | `12` | `196` | `64` | Native Dropdown Slicer (`syncGroup: sg_segmento`) |
| `v_hdr_right` | `1040` | `12` | `220` | `64` | HTML Content Secure (`HUD_0X_Header_R`) |
| `v_hud_body` | `0` | `82` | `1280` | `638` | HTML Content Secure (`HUD_0X_*`) |

### Native Slicer Styling
- Mode: `Dropdown` (`singleSelect: false`, `selectAllCheckboxEnabled` optional).
- `syncGroup`: same `groupName` across all pages with `fieldChanges: true, filterChanges: true`.
- Padding: `top: 5D, bottom: 5D, left: 10D, right: 10D` so header label and dropdown sit comfortably inside `64px`.
- Background `#1D2035`, border `#22596B` (`10px` radius), dropdown box `#181A2E`, value text `#14F1D9`.

## 3. Anti-Squishing Header Pattern (HTML Content Secure)

**Problem:** `.htmlViewerEntry` wraps content with `height: auto`. A `<div style='height:100%;padding:0 16px;'>` flex header collapses vertically to the inner 32px cyan bar.

**Fix:** Render headers as self-proportioned inline `<svg>` with explicit `viewBox`:

```html
<div style='width:100%;margin:0;padding:0;overflow:hidden;background:#141126;font-family:Segoe UI,Inter,Arial,sans-serif;' title='...'>
  <svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 484 60' width='100%' height='100%' preserveAspectRatio='xMidYMid meet' style='display:block;'>
    <rect x='1' y='1' width='482' height='58' rx='12' fill='#1D2035' stroke='#00E5D1' stroke-opacity='0.42' stroke-width='1'/>
    <rect x='16' y='14' width='4' height='32' rx='2' fill='url(#hlBar)'/>
    <text x='32' y='28' fill='#F8FAFC' font-size='15.5' font-weight='700' letter-spacing='0.7'>TITLE</text>
    <text x='32' y='45' fill='#909DBE' font-size='10.2'>Subtitle</text>
  </svg>
</div>
```

## 4. DOMPurify-Safe Hover Tooltips

HTML Content Secure sanitizes `<style>` blocks and inline JS. Use transparent HTML overlay `<div>`s positioned in `%` relative to the body wrapper (`0, 82, 1280, 638`):

```python
left = (x / 1280.0) * 100.0
top = ((y - 82) / 638.0) * 100.0
width = (w / 1280.0) * 100.0
height = (h / 638.0) * 100.0
safe_tip = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "&#10;")
# Never include ' or " inside tooltip copy!
f"<div style='position:absolute;left:{left:.2f}%;top:{top:.2f}%;width:{width:.2f}%;height:{height:.2f}%;cursor:help;' title='{safe_tip}'></div>"
```

Set `pointer-events:none;` on the body `<svg>` so overlays capture hover smoothly.

## 5. KPI Card Clarity Rule (3 Right-Side Modes)

Never render redundant or unexplained percentages inside KPI rings, and never inflate arcs with fake multipliers (`*3`, `*4`, `*10`) or arbitrary denominators (`95000`, `500`, `1500`, `75`). Use three clean right-side modes (all centered at `cx = x + 257, cy = 137, r = 24` inside a `301×98` card):

| Mode | When to use | Visual behavior |
| :--- | :--- | :--- |
| `ring_metric` | Big value is NOT a `%`, and a complementary **true `0–100%` share** adds real context (e.g., `%` delivered, `%` positive reviews, `%` of total revenue). | True `0–100%` arc (`MIN(1, MAX(0.03, real_pct)) * 150.80`) + 2-line center: value (`font-size='11'`, `y='136'`) + 1-word caption (`font-size='7.2'`, `y='147'`, e.g., `entr.`, `pos.`, `total`, `base`, `ingr.`). |
| `ring_icon` | Big value IS already a `%` (e.g., `91.9%`, `8.11%`, `77.1%`, `41.3%`). | True `0–100%` arc around an inner disc (`r='18' fill='#181A2E'`) with a crisp stroke icon (`check`, `alert`, `chat`) instead of repeating the percentage. |
| `emblem` | Counts, durations, or scores without a natural `0–100%` denominator (e.g., unique customers, units sold, active categories, avg days, avg stars). | Circular soft-glow emblem (`r='24'`) + dashed inner ring (`r='19'`) with a crisp stroke icon (`users`, `box`, `grid`, `clock`, `calendar`, `star`) and **no** fake progress arc. |

## 6. Known Pitfalls Checklist

- **DAX decimal separator:** always use `SUBSTITUTE(FORMAT(x, "0.0"), ",", ".")` for SVG coordinates, `stroke-dasharray`, and display decimals if needed.
- **DAX `CONTAINSSTRING` is case-insensitive:** checking `"NaN"` matches Spanish words like `"dominan"`. Validate with case-sensitive Python regex.
- **Unexpanded Python templates:** inside `build_dax.py`, assert `"{" not in expr`, `'f"<' not in expr`, and `"info_badge_svg" not in expr`.
- **Multiple Power BI Desktop instances:** always match `MainWindowTitle` before killing/restarting `PBIDesktop` + `msmdsrv` so unrelated `.pbix/.pbip` files stay open.
- **Figma localhost fetch blocked:** `fetch('http://127.0.0.1:...')` throws `Failed to fetch` inside Figma's sandbox. Always pass the inline SVG string directly in `figma_execute`.
- **Figma multi-file targeting:** always pass `fileKey` explicitly on every `figma_execute` call and run a final persistence check verifying `page.children.length` and backup frames.
- **PowerShell 5.1 syntax:** never use `&&` / `||` or backtick-escaped triple quotes inside double-quoted strings; put complex scripts in standalone `.py` files.
- **Markdown KaTeX collision:** wrap currency values containing `$` in backticks (e.g., `` `R$ 5.77M` ``) in chat responses so two `$` signs don't trigger math mode.
