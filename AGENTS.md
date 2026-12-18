# Proyecto: Retail Intelligence — MCPs Locales (Figma + Power BI)

## MCPs configurados

### 1. Figma Console MCP (traído de `Figma_tablero_PBI_1`)
- Config local (opencode): `opencode.json` → servidor `figma-console` (`npx -y figma-console-mcp@latest`)
- Plugin Antigravity: `figma-console` (`C:\Users\DELL\.gemini\config\plugins\figma-console\`)
- Lanzador del plugin: `scripts/launch.mjs`
- Token: `~/.secrets/figma-token` (fuera del proyecto; nunca commitear ni escribir en el chat)
- Plugin Desktop Bridge en Figma Desktop: `C:\Users\DELL\.figma-console-mcp\plugin\manifest.json`
  - Abrir en Figma Desktop: `Plugins → Development → Figma Desktop Bridge`
- Puerto WebSocket: `9223` (fallback `9224–9232`)
- Validación rápida: llamar `figma_get_status` con `probe: true`.

### 2. Power BI Modeling MCP (`microsoft/powerbi-modeling-mcp`)
- Config local (opencode): `opencode.json` → servidor `powerbi-modeling-mcp` (`npx -y @microsoft/powerbi-modeling-mcp@latest --start`)
- Config global Antigravity: `C:\Users\DELL\.gemini\config\mcp_config.json`
- EULA de Microsoft requerida antes del primer uso: https://go.microsoft.com/fwlink/?LinkId=2381247
  - Revisar y aceptar explícitamente antes de ejecutar `accept_eula` (o pasar `--accept-eula` / `PBI_MODELING_MCP_ACCEPT_EULA=true`).
- Validación rápida: con Power BI Desktop abierto en un `.pbix`, usar `connection_operations` con `operation: "ListLocalInstances"`.

## Lienzo Figma existente (referencia de `Figma_tablero_PBI_1`)

- Archivo: `Retail_Intelligence` (fileKey `kMTeJkAvDNzzQdb7cKWRAe`)
- Página: `Page 1`
- Frame activo: `Dashboard Retail Intelligence · HUD 1280×720` (node ID `7:4`, `x: 640, y: -460`)
- Frame anterior (respaldo): `Dashboard Power BI · 1080×920` (node ID `2:2`)
- Tamaño activo: `1280 × 720 px` (Power BI 16:9), padding `20`, gap `12`
- Paleta Dark HUD: fondo `#141126`; tarjetas `#1D2035` / `#181A2E`; track `#2A2F4D`; acentos degradado cian `#00E5D1` / `#14F1D9` → azul `#2563EB` / `#3B82F6`; texto `#F8FAFC` / `#909DBE`
- Tipografía: `Space Grotesk` (display/KPIs) + `Inter` (etiquetas/filtros)

### Estructura actual del frame `7:4`
1. `01 · Header` (`1240 × 56`): título `RETAIL INTELLIGENCE`, filtros, badge y fecha.
2. `02 · KPIs` (`1240 × 98`): 4 tarjetas con métrica, delta y anillo circular.
3. `03 · Fila media` (`1240 × 268`): 3 visuales (`7:69`, `7:72`, `7:75`).
4. `04 · Fila inferior` (`1240 × 222`): 3 visuales (`7:79`, `7:82`, `7:85`).

## Flujo de trabajo

- **Figma**: crear/modificar con `figma_execute`; tras cambios visuales ejecutar `figma_capture_screenshot` para verificar alineación y espaciado.
- **Power BI**: importar los 10 CSVs de `data/processed/powerbi/` (9 tablas del modelo estrella + `rfm_segments.csv`) en `powerbi/retail_intelligence.pbix`, luego construir relaciones, medidas DAX y visuales con `powerbi-modeling-mcp`.
- **Seguridad**: nunca escribir tokens ni credenciales en archivos del repositorio ni en el chat.
