# Proyecto: Retail Intelligence (Olist E-Commerce Brasil)

## Resumen del proyecto
Análisis end-to-end del dataset **Olist Brazilian E-Commerce (2016–2018)** con **96.478 pedidos entregados** y **93.358 clientes únicos** (`customer_unique_id`).
- **Modelo estrella y export:** `data/processed/powerbi/` (9 tablas del modelo estrella + `rfm_segments.csv`), generado desde `src/export_powerbi.py`.
- **Notebooks analíticos y ML/NLP:** `notebooks/` (EDA, segmentación RFM por cliente único, predicción pre-envío de retrasos a nivel de pedido único con `XGBoost (Hist)` — benchmark vs `HistGradientBoosting` y `RandomForest (Balanced)` — `ROC-AUC 0.7934`, `PR-AUC 0.3054`, `F1 0.3666`, `Brier 0.0650`, captura Top-20% `58.5%` / Lift `2.93×`, TreeSHAP nativo `46.7 ms`/pedido; y sentimiento TF-IDF + Regresión Logística).
- **App interactiva Dark HUD:** `app/streamlit_app.py` + `.streamlit/config.toml` (6 tabs, 3 filtros sincronizados incluyendo `Segmento RFM`, simulador Haversine en vivo con 3 escenarios, gauge de riesgo calibrado, explicación SHAP local en español, plan de acción operativo y calculadora ROI mensual). Los KPIs técnicos de evaluación ML/NLP viven en notebooks, `src/train.py` y Streamlit — **no** en el tablero ejecutivo de Power BI.
- **Tablero Power BI:** `powerbi/Retail_Intelligence.pbip` (5 páginas `1280×720` Dark HUD + versión móvil portrait `320px` con `mobile.json` y `HUD_01_Mobile`..`HUD_05_Mobile`) + `powerbi/retail_intelligence.pdf` + capturas 2× en `docs/dashboard_01_resumen.png`..`05`.
- **Skill reutilizable:** `.agents/skills/figma-powerbi-hud-dashboard/` (replicado en `~/.gemini/config/skills/figma-powerbi-hud-dashboard/`).

## MCPs locales configurados

### 1. Figma Console MCP
- Config local (opencode): `opencode.json` → servidor `figma-console` (`npx -y figma-console-mcp@latest`).
- Plugin Antigravity: `figma-console` (`C:\Users\DELL\.gemini\config\plugins\figma-console\`).
- Token: `~/.secrets/figma-token` (fuera del repositorio; **nunca** commitear ni mostrar en chat).
- Plugin Desktop Bridge en Figma Desktop: `C:\Users\DELL\.figma-console-mcp\plugin\manifest.json` (`Plugins → Development → Figma Desktop Bridge`).
- Puerto WebSocket: `9223` (fallback `9224–9232`).
- Validación rápida: `figma_get_status` con `probe: true`. Con múltiples archivos abiertos, pasar siempre `fileKey: "kMTeJkAvDNzzQdb7cKWRAe"` en `figma_execute` y **no** tocar archivos ajenos (p. ej., `SECOP II`).

### 2. Power BI Modeling MCP (`microsoft/powerbi-modeling-mcp`)
- Config local (opencode): `opencode.json` → servidor `powerbi-modeling-mcp` (`npx -y @microsoft/powerbi-modeling-mcp@latest --start`).
- Config global Antigravity: `C:\Users\DELL\.gemini\config\mcp_config.json`.
- EULA de Microsoft: https://go.microsoft.com/fwlink/?LinkId=2381247
- Validación rápida: con Power BI Desktop abierto en `powerbi/Retail_Intelligence.pbip`, usar `connection_operations` con `operation: "ListLocalInstances"`. Verificar `MainWindowTitle` antes de conectar o reiniciar para **nunca** tocar otras instancias abiertas (p. ej., `ContratacionColombia`).

## Arquitectura Power BI (`powerbi/Retail_Intelligence.pbip`)

- **Visual personalizado:** **HTML Content Secure** (`htmlContent443BE3AD55E043BF878BED274D3A6865`), esquemas `report/3.5.0` y `visualContainer/2.7.0`.
- **Distribución por página (`1280×720`, 16:9):**
  - **Barra superior (`y: 12, height: 64`):** `v_hdr_left` (`x: 20, w: 484`), 3 segmentadores nativos Dropdown sincronizados entre las 5 páginas (`AÑO` / `sg_anio`, `ESTADO` / `sg_estado`, `SEGMENTO RFM` / `sg_segmento`) y `v_hdr_right` (`x: 1040, w: 220`).
  - **Encabezados anti-colapso:** `HUD_0X_Header_L` y `HUD_0X_Header_R` usan `<svg>` inline autoproporcionado (`viewBox 484×60` y `220×60`) porque `.htmlViewerEntry` colapsa contenedores flex `height:100%`.
  - **Cuerpo (`x: 0, y: 82, w: 1280, h: 638`):** visual único `v_hud_body` (`viewBox='0 82 1280 638'`).
  - **Layout Móvil (`PBIR` `visualContainerMobileState/2.7.0`, `320px` ≤ `323px` máx.):** 25 archivos `mobile.json` en `p01..p05` (`v_hdr_left`, 3 segmentadores nativos Dropdown y `v_hud_mobile` enlazado a `HUD_01_Mobile`..`HUD_05_Mobile`, `displayFolder: HUD_Mobile`). En Desktop `v_hud_mobile` queda oculto detrás de `v_hud_body` (`z: 1` vs `z: 500`); en Móvil se excluyen `v_hud_body` y `v_hdr_right`.
- **Principios de visualización y contenido:**
  - Gráficos SVG inspirados en [100.datavizproject.com](https://100.datavizproject.com/).
  - **100% métricas de negocio dinámicas con filtros** (sin métricas estáticas de evaluación ML/NLP como `ROC-AUC`, `OOB`, `F1` o `coef -` en las páginas ejecutivas).
  - **Títulos simples y educativos** sin jerga de tipos de gráfico.
  - **Tarjetas KPI sin redundancia (3 modos visuales):**
    - `ring_metric`: arco estrictamente proporcional `0–100%` (`MIN(1, MAX(0.03, pct)) * 150.80`) con 2 líneas (`valor` + etiqueta de 1 palabra: `entr.`, `pos.`, `total`, `base`, `ingr.`).
    - `ring_icon`: arco estrictamente proporcional `0–100%` alrededor de un ícono de trazo (`check`, `alert`, `chat`) cuando el valor grande **ya es un `%`** (cero duplicación de porcentajes).
    - `emblem`: emblema circular punteado con ícono (`users`, `box`, `grid`, `clock`, `calendar`, `star`) y **sin** arco de progreso falso para conteos, días o calificaciones sin denominador natural `0–100%`.
    - Prohibido usar multiplicadores artificiales (`*3`, `*4`, `*10`) o topes arbitrarios (`95000`, `115000`, `75`, `500`, `1500`) en anillos KPI.
  - **Tooltips DOMPurify-safe:** ícono `?` en cada gráfico + capas HTML `<div>` transparentes con `title='...'` (explicación + fuente; `39` tooltips en total: `10` P1, `7` P2, `8` P3, `7` P4, `7` P5).
  - **Decimales seguros para SVG:** usar `SUBSTITUTE(FORMAT(val, "0.0"), ",", ".")`.
  - **Medidas DAX fuente:** `powerbi/dax/HUD_*.dax` sincronizadas en `powerbi/Retail_Intelligence.SemanticModel/definition/tables/_Medidas.tmdl`.

### Páginas del tablero
1. `01 · Resumen Ejecutivo` — Ingresos, entregas a tiempo, clientes únicos, calificación media, medios de pago, top 4 categorías, evolución mensual, top 6 estados, ingresos RFM y cumplimiento SLA (`Real` vs. `Promesa`).
2. `02 · Ventas y Categorías` — Venta de productos, flete, unidades, categorías activas, top 10 categorías por ingresos, comparativa de las 6 líderes y preferencia de cuotas.
3. `03 · Logística y Entregas` — Pedidos con retraso, tiempo de entrega, estado más lento, entregas a tiempo (`Promesa` y margen), brecha por estado vs. media nacional, distribución de tiempos, evolución mensual de retrasos (techo SLA 10%) y origen de vendedores.
4. `04 · Clientes RFM` — Clientes únicos, frecuentes, días sin comprar, ticket VIP, concentración de ingresos vs. clientes, perfil comparativo y mapa de valor con acciones CRM.
5. `05 · Reviews y Sentimiento` — Calificación media, positivas, negativas, con comentario, balance 1–5★, impacto de retrasos en satisfacción y motivos principales de quejas (escala `0–100`, centro dinámico `DETRACTORES %` y tarjeta `IMPACTO DEL RETRASO`).

## Lienzo Figma (`Retail_Intelligence`, `fileKey: kMTeJkAvDNzzQdb7cKWRAe`)

- **Página activa:** `Olist · Dashboard HUD` (`id: 14:2`) — **5 frames `1280×720`** (`gap: 80px`, `y: 0`):
  - `24:2230` — `01 · Resumen Ejecutivo` (`x: 0`)
  - `24:2684` — `02 · Ventas y Categorías` (`x: 1360`)
  - `24:3021` — `03 · Logística y Entregas` (`x: 2720`)
  - `25:3313` — `04 · Clientes RFM` (`x: 4080`)
  - `25:3552` — `05 · Reviews y Sentimiento` (`x: 5440`)
- **Página de respaldo (no modificar):** `Page 1` (`0:1`), contiene `2:2` (`1080×920`) y `7:4` (`1280×720`).
- **Paleta Dark HUD:** fondo `#141126`; tarjetas `#1D2035` / `#181A2E`; track `#2A2F4D`; borde slicer `#22596B`; acentos cian `#00E5D1` / `#14F1D9` → azul `#2563EB` / `#3B82F6`; alerta `#F59E0B` → `#EF4444`; secundario `#8B5CF6`; texto `#F8FAFC` / `#909DBE`.

## Flujo de trabajo y verificación

1. Generar/editar medidas DAX (`powerbi/dax/HUD_*.dax`) validando cero `VAR` duplicados, cero jerga técnica/ML y cero plantillas sin expandir.
2. Sincronizar `_Medidas.tmdl`, reiniciar **solo** la instancia `Retail_Intelligence` de Power BI Desktop y ejecutar `RefreshWithXMLA Full`.
3. Ejecutar consultas DAX en vivo (estado base + filtros cruzados, p. ej., `SP` y `2017`), validar XML `<svg>` estricto y ausencia de `NaN`/`Infinity`/`undefined`/`null` (regex sensible a mayúsculas).
4. Renderizar PNGs 2× (`docs/dashboard_01..05_*.png`), PDF vectorial (`powerbi/retail_intelligence.pdf`) y SVGs completos `1280×720` con Playwright; hacer QA visual con `read_file`.
5. Importar SVGs en Figma con `figma_execute` usando **strings SVG inline** (nunca `fetch` local), verificando `exportAsync` y persistencia final de los 5 frames y respaldos en `Page 1`.
6. Correr `pytest -q` y crear commit local en Git (**no hacer `push`** salvo solicitud explícita).
- **Seguridad:** nunca escribir tokens ni credenciales en archivos del repositorio ni en el chat.
