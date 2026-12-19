# Dark HUD SVG Chart Catalog (Inspired by 100.datavizproject.com)

Use this catalog to choose visually varied, executive-ready SVG charts rendered directly inside DAX measures. Always write **plain, educational Spanish titles** describing the business insight — never expose chart-type jargon inside visible `<text>` nodes.

## Layout Grid (`1280×720`, Body `viewBox='0 82 1280 638'`)

- Top bar (`y: 12..76`, `h: 64`): left header (`x: 20, w: 484`), 3 native slicers (`514/660/834`), right badge (`1040, w: 220`).
- KPI row (`y: 88..186`, `h: 98`): 4 cards (`w: 301`, `gap: 12`, `x: 20, 333, 646, 959`).
- Main content (`y: 198..700`, `h: 502`): mix full-height (`h: 502`) or split (`h: 268/262` + `gap: 12` + `h: 222/228`) cards with `12px` radius, `#1D2035` fill, and `url(#cardStroke)` border.

## Pattern Catalog

| Inspiration | Business Use | Educational Title Example | DAX / SVG Implementation Tip |
| :--- | :--- | :--- | :--- |
| **Icon Treemap** | Share of 4 payment methods / channels | *Cómo pagan los clientes* | Split card width proportionally with clamped min/max widths so tiny slices stay readable; add minimal inline stroke icons. |
| **Concentric Radial Bars** | Top 4 categories + 3 mini-metrics | *Categorías que más venden* | Draw 4 arcs starting at 270° with straight horizontal leader lines to right-side labels; place 3 circular mini-KPI badges below labels. |
| **Layered Area Spline** | 6-month revenue decomposition (Total/Prod/Freight) | *Evolución mensual* | Smooth cubic Bezier curve `C` between monthly points + vertical alpha gradients + dynamic peak marker pill clamped inside card bounds. |
| **Proportional Bubble Cluster** | Top 6 regions/states by revenue | *Ventas por estado (Top 6)* | Scale radius by `SQRT(value / max)` (area-proportional, never linear radius!). Connect bubbles with subtle dashed lines. |
| **Isotype / Pictogram Matrix** | Revenue share across 4 customer segments | *Ingresos por tipo de cliente (RFM)* | 10 simplified human icons per row (`GENERATESERIES(1, 10, 1)`), 1 icon ≈ 10%. Add compact monetary pill boxes below. |
| **270° Segmented Gauge + Bullet Bars** | On-time SLA vs. target + Real vs. Promised days | *Cumplimiento de entregas (SLA)* | 270° arc rotated `135°` (`230.91 / 307.88`) with radial tick marks + 3 bullet bars with white target lines + dynamic `SLA` comparison badge. |
| **Cleveland Lollipop + Bubble Dot** | Top 10 ranking with 3 variables (value, volume, rating) | *Top 10 categorías por ingresos* | Horizontal stem + translucent volume halo + rating-colored dot + dashed vertical average line with label pill. |
| **Nightingale Rose / Coxcomb** | Comparing 6 leading categories | *Comparativa de las 6 categorías líderes* | Equal angular wedges with radius scaled by sales + right-side legend table showing exact value and score. |
| **10×10 Waffle Matrix** | Installment / bucket percentage share | *Preferencia de cuotas de pago* | 100 rounded rectangles (`20×5` grid) colored by bucket proportion + compact summary legend cards below. |
| **Dumbbell Gap Plot** | Regional metric vs. national average | *Estados con más retrasos vs. media* | Hollow dot at national baseline, colored solid dot at state rate, halo scaled by avg delivery days, right columns (`RATE`, `DELTA`, `AVG`). |
| **Continuous Spectrum Density** | Delivery-day bucket distribution | *Distribución de tiempos de entrega* | Smooth Bezier curve colored with horizontal multi-stop gradient (`#14F1D9` → `#EF4444`), vertical mean line, peak callout pill, and 6 summary chips. |
| **Monthly Trend + SLA Ceiling** | Dynamic 6-month delay % vs. 10% threshold | *Evolución mensual de retrasos* | Cubic Bezier trend line with amber area fill, dashed horizontal SLA ceiling (`10%`), dots colored red above ceiling / cyan below, peak pill + min/max footer. |
| **Dual-Ring Pareto Donut** | `% Customers` (inner) vs. `% Revenue` (outer) | *Concentración de ingresos vs. clientes* | Concentric `stroke-dasharray` rings rotated `-90°` + side-by-side table highlighting the highest-multiplier row (`VALOR/CLI`). |
| **Parallel Coordinates** | Multi-metric comparison across segments | *Perfil comparativo de cada segmento* | 4 vertical normalized axes (`Recency` inverted so up = better) with smooth Bezier ribbons connecting each segment. |
| **Quadrant Bubble Matrix** | Recency vs. Monetary + CRM action cards | *Mapa de valor y retención de clientes* | 4 subtly tinted quadrants with crosshair midlines, dashed outer revenue halo + solid inner customer dot, paired with 4 action cards below. |
| **Diverging Likert + Dot Matrix** | 1–5★ balance (detractors / neutral / promoters) | *Balance de calificaciones (1 a 5 estrellas)* | Top 3-segment horizontal bar + 5 rows of 20 dots (each dot ≈ 5%) with exact counts and percentages. |
| **Dual Slopegraph** | On-time vs. Late impact on rating & negative rate | *Cómo afecta un retraso a la satisfacción* | Two side-by-side slope panels linking `A Tiempo` → `Retrasados` with delta pill (`-1.73★`, `×5.9`). |
| **Radial Bar Fan (Polar Burst)** | Top 10 complaint terms normalized `0–100` | *Motivos principales de quejas en comentarios* | Symmetric arc of rounded polar bars with elbow leader lines to left/right labels (`Índice X/100`), **dynamic** inner core (`DETRACTORES %`), and 3 business summary cards below. |

## Writing Clean Educational Copy

- **Avoid in visible `<text>`:** `TreeChart`, `Radial Bars`, `Spline`, `Bezier`, `Isotype`, `Pictograma`, `Bullet Chart`, `Cleveland`, `Lollipop`, `Nightingale`, `Waffle`, `Dumbbell`, `Donut Pareto`, `Parallel Coordinates`, `Likert`, `Slopegraph`, `Radial Bar Burst`, `ROC-AUC`, `OOB`, `F1`, `TF-IDF`, `LogReg`, `NLP Model`, `coef -`, notebook filenames.
- **Keep in tooltips (`title='...'`):** plain explanation of what the chart measures, how to read size/color/reference line, and the source table (`Fuente: fact_orders`, etc.).
