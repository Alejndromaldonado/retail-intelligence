# Retail Intelligence — E-commerce Analytics End-to-End

Análisis *end-to-end* sobre el dataset público **Olist Brazilian E-Commerce** (~100k pedidos, 2016–2018):
**SQL / DuckDB (modelo estrella)** + **Power BI (5 páginas Dark HUD con HTML Content Secure + segmentadores nativos + DAX)** + **Figma** + **ML (predicción balanceada de retrasos + SHAP y RFM K-Means)** + **NLP (sentimiento de reviews)** + **Streamlit**.

![Arquitectura Retail Intelligence](docs/architecture.png)

## 🎯 Preguntas de negocio
1. ¿Cuál es la tendencia de ventas y ticket medio por mes/estado?
2. ¿Qué categorías generan más ingresos y cuáles tienen mejor/peor review?
3. ¿Dónde se concentra la logística lenta (retrasos por estado/vendedor)?
4. ¿Qué segmentos de clientes (RFM) aportan el mayor valor e ingresos?
5. ¿Podemos predecir si un pedido se retrasará antes de enviarlo?
6. ¿Qué dicen los clientes en las reviews negativas (temas recurrentes)?

## 📊 Dashboard Power BI (Dark HUD · 5 páginas)

Construido como Power BI Project en `powerbi/Retail_Intelligence.pbip` (TMDL + PBIR) usando el visual **HTML Content Secure** (`htmlContent443BE3AD55E043BF878BED274D3A6865`) con medidas DAX 100% dinámicas (`powerbi/dax/HUD_*.dax`), replicado en **Figma** (`Retail_Intelligence`, página `Olist · Dashboard HUD`):
- **3 segmentadores nativos Dropdown sincronizados** entre las 5 páginas (`Año`, `Estado`, `Segmento RFM`).
- **Versión móvil nativa (`PBIR` `mobile.json`):** 5 layouts verticales portrait (`320px` de ancho, ≤ `323px` máx.) con slicers sincronizados y medidas dedicadas `HUD_01_Mobile`..`HUD_05_Mobile` (2×2 KPIs + gráficos apilados legibles en teléfono).
- **39 tooltips explicativos DOMPurify-safe** con la definición y fuente de cada gráfico/KPI.
- **Tarjetas KPI sin redundancia (3 modos visuales):** `ring_metric` (arco real `0–100%` con etiqueta de 1 palabra), `ring_icon` (arco real + ícono cuando el valor ya es `%`) y `emblem` (emblema circular punteado para conteos, días y estrellas).
- **100% métricas de negocio dinámicas** en el tablero ejecutivo (la evaluación técnica ML/NLP vive en notebooks y Streamlit).

| Página | Vista |
|---|---|
| **1. Resumen Ejecutivo** | ![Resumen Ejecutivo](docs/dashboard_01_resumen.png) |
| **2. Ventas y Categorías** | ![Ventas y Categorías](docs/dashboard_02_ventas.png) |
| **3. Logística y Entregas** | ![Logística y Entregas](docs/dashboard_03_logistica.png) |
| **4. Clientes RFM** | ![Clientes RFM](docs/dashboard_04_rfm.png) |
| **5. Reviews y Sentimiento** | ![Reviews y Sentimiento](docs/dashboard_05_reviews.png) |

## 🔗 Demo y Notebooks
- **Power BI Project:** [`powerbi/Retail_Intelligence.pbip`](powerbi/Retail_Intelligence.pbip) (respaldo PDF 5 páginas: [`powerbi/retail_intelligence.pdf`](powerbi/retail_intelligence.pdf))
- **App interactiva Dark HUD (6 tabs + Predictor ML & SHAP):** `streamlit run app/streamlit_app.py` (tema `.streamlit/config.toml`, 3 filtros sincronizados incluyendo `Segmento RFM`, simulador Haversine en vivo con 3 escenarios, explicación TreeSHAP local, plan de acción operativo y calculadora de ROI mensual)
- **Notebooks en nbviewer:**
  - [01 — EDA](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/01_eda.ipynb)
  - [02 — Segmentación RFM + K-Means](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/02_rfm_segmentation.ipynb)
  - [03 — Predicción de retraso (ML)](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/03_delay_prediction.ipynb)
  - [04 — Análisis de sentimiento (NLP)](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/04_sentiment_analysis.ipynb)
- **Kit de publicación, portafolio, CV y LinkedIn:** [`docs/portfolio_kit.md`](docs/portfolio_kit.md)
- **Publicación Power BI Service (*Publish to web*):** [Dashboard interactivo en Power BI Service](https://app.powerbi.com/view?r=eyJrIjoiMzdjODE0NjUtYWMyNC00YzAxLWEyMmYtOTAwNWIxN2E2YTQ0IiwidCI6IjZjYTM0YWUxLTQ2NmYtNDRiYy1hN2FhLTBhYzVhNzhjNjFiMSIsImMiOjR9)

## 🛠️ Stack
Python 3.11, DuckDB, SQL, Power BI (TMDL / PBIR / Mobile Layout / DAX / HTML Content Secure), Figma Console MCP, Power BI Modeling MCP, XGBoost, scikit-learn, SHAP, TF-IDF, Streamlit, Playwright, pytest.

## 📈 Resultados clave (verificados en DuckDB y Power BI)
- **Revenue total (pedidos entregados):** R\$ 15.419.773,75 (`fact_order_items[total_value]`, coincidencia exacta en DuckDB y Power BI; total todos los estados: R\$ 15.843.553,24)
- **Pedidos entregados:** 96.478 (97,0% del total de 99.441)
- **Ticket medio:** R\$ 159,83
- **% pedidos retrasados:** 8,11% (7.826 pedidos) | **A tiempo:** 91,89%
- **Tiempo medio de entrega:** 12,5 días
- **Estado con mayor % de retraso (≥50 pedidos):** AL (23,93%, 24,5 días avg)
- **Score promedio de reviews:** 4,09 ★ (99.224 reseñas; retrasos caen a 2,57 ★ vs. 4,29 ★ a tiempo)
- **4 segmentos RFM sobre 93.358 clientes únicos** (`customer_unique_id`, 2.801 con recompra real, `notebooks/02_rfm_segmentation.ipynb`):
  - `Promising`: 50.721 clientes (54,3%) / 44,2% revenue (R\$ 6,81M)
  - `At Risk / Lost`: 37.449 clientes (40,1%) / 32,4% revenue (R\$ 5,00M)
  - `Champions`: 2.416 clientes (2,6%) / 18,2% revenue (R\$ 2,81M, ticket medio R\$ 1.161,25)
  - `Loyal`: 2.772 clientes (3,0%) / 5,2% revenue (R\$ 0,80M, frecuencia media 2,11)
- **Modelo de retraso pre-envío (`XGBoost (Hist)`, 96.470 pedidos únicos, 52 features sin leakage):** ROC-AUC `0.7934`, PR-AUC `0.3054`, F1 `0.3666` (Precision `0.313`, Recall `0.443`), Brier `0.0650` (probabilidades calibradas). El Top 20% de mayor riesgo captura **58,5%** de los retrasos (Lift **2,93×**); latencia TreeSHAP `46,7 ms`/pedido. Comparativa completa vs. `HistGradientBoosting` (`ROC-AUC 0.7928`) y `RandomForest (Balanced)` (`ROC-AUC 0.7924`) en [`src/train.py`](src/train.py) y `notebooks/03_delay_prediction.ipynb`.
- **NLP (TF-IDF + LogisticRegression, 37.420 reseñas):** Accuracy `93%`, F1 Neg `0.87`, F1 Pos `0.95`. Top términos negativos: `não recomendo`, `não recebi`, `péssima`, `ruim`, `péssimo`, `diferente`, `demora`, `não chegou`, `quebrado`, `inferior` — `notebooks/04_sentiment_analysis.ipynb`

## 🧮 Queries SQL analíticas (`sql/queries/`)

Modelo estrella documentado en [`sql/03_star_model.sql`](sql/03_star_model.sql) (5 dimensiones + 4 tablas de hechos) y 5 consultas verificadas en DuckDB:

| Query | Propósito | Resultado clave verificado |
|---|---|---|
| [`q01_sales_trend.sql`](sql/queries/q01_sales_trend.sql) | Tendencia mensual de pedidos, ingresos y ticket medio | 23 meses (`2016-09` a `2018-08`); pico en Noviembre 2017 (`7.289` pedidos entregados, R\$ 1.153.364,20) |
| [`q02_top_categories.sql`](sql/queries/q02_top_categories.sql) | Top 15 categorías por ingresos, rating y días de entrega | Líderes: `health_beauty` (R\$ 1,45M, `4,14★`), `watches_gifts` (R\$ 1,31M), `bed_bath_table` (R\$ 1,26M) |
| [`q03_delivery_delays.sql`](sql/queries/q03_delivery_delays.sql) | Tasa de retraso y tiempo medio por estado | Mayores retrasos: `AL` (`23,93%`, `24,5d`), `MA` (`19,67%`, `21,5d`), `PI` (`15,97%`, `19,4d`) |
| [`q04_rfm_base.sql`](sql/queries/q04_rfm_base.sql) | Base RFM por cliente único real (`customer_unique_id`) | `93.358` clientes únicos entregados (`2.801` con recompra real) |
| [`q05_cohorts.sql`](sql/queries/q05_cohorts.sql) | Cohortes mensuales de retención por cliente único | `23` cohortes mensuales (`1.836` recompras en meses posteriores `month_number > 0`) |

## 🔬 Explicabilidad ML (SHAP) y Segmentación RFM

| Segmentación RFM + K-Means (`customer_unique_id`) | Explicabilidad de retrasos (SHAP + Lift · XGBoost) |
|---|---|
| ![Segmentos RFM](docs/rfm_segments.png) | ![SHAP Summary](docs/shap_summary.png) |

## 🗂️ Estructura
```text
Retail_Intelligence/
├── .agents/skills/                   # Skill reutilizable figma-powerbi-hud-dashboard
├── app/streamlit_app.py              # Demo Dark HUD (6 tabs + Predictor ML, SHAP y ROI)
├── .streamlit/config.toml            # Tema Dark HUD (#141126 / #1D2035 / #14F1D9)
├── docs/                             # architecture.png, capturas HUD 01..05, SHAP, RFM y portfolio_kit.md
├── notebooks/                        # 01_eda, 02_rfm, 03_delay (+SHAP), 04_sentiment
├── powerbi/
│   ├── Retail_Intelligence.pbip      # Power BI Project (SemanticModel + Report PBIR)
│   ├── dax/                          # Medidas DAX HTML Content Secure standalone
│   └── retail_intelligence.pdf       # Export 5 páginas (respaldo)
├── sql/                              # DDL modelo estrella + queries q01..q05
├── src/                              # load_data, build_star_model, features, train, export_powerbi
├── tests/test_data_quality.py        # 7 tests pytest (raw, estrella, RFM, exports, ML, Power BI Mobile)
└── AGENTS.md                         # Convenciones del proyecto y MCPs locales
```

## 🚀 Cómo reproducir
1. Descargar el dataset Olist en `data/raw/` (ver licencia abajo)
2. `pip install -r requirements.txt`
3. `python src/load_data.py` (carga CSVs crudos a DuckDB)
4. `python src/build_star_model.py` (construye modelo estrella)
5. Ejecutar notebooks en `notebooks/` (genera `rfm_segments.csv` y `models/delay_model.pkl`)
6. `python src/export_powerbi.py` (exporta los 10 CSVs a `data/processed/powerbi/`)
7. `pytest -q` (valida calidad de datos)
8. Abrir `powerbi/Retail_Intelligence.pbip` en Power BI Desktop y pulsar **Actualizar** (o `streamlit run app/streamlit_app.py`)

## 📄 Licencia del dataset
CC BY-NC-SA 4.0 (Olist) — https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
