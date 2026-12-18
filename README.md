# Retail Intelligence — E-commerce Analytics End-to-End

Análisis *end-to-end* sobre el dataset público **Olist Brazilian E-Commerce** (~100k pedidos, 2016–2018):
**SQL / DuckDB (modelo estrella)** + **Power BI (5 páginas Dark HUD con HTML Content + DAX)** + **Figma** + **ML (predicción de retraso y RFM K-Means)** + **NLP (sentimiento de reviews)** + **Streamlit**.

![Arquitectura Retail Intelligence](docs/architecture.png)

## 🎯 Preguntas de negocio
1. ¿Cuál es la tendencia de ventas y ticket medio por mes/estado?
2. ¿Qué categorías generan más ingresos y cuáles tienen mejor/peor review?
3. ¿Dónde se concentra la logística lenta (retrasos por estado/vendedor)?
4. ¿Qué segmentos de clientes (RFM) aportan el mayor valor e ingresos?
5. ¿Podemos predecir si un pedido se retrasará antes de enviarlo?
6. ¿Qué dicen los clientes en las reviews negativas (temas recurrentes)?

## 📊 Dashboard Power BI (Dark HUD · 5 páginas)

Construido como Power BI Project en `powerbi/Retail_Intelligence.pbip` (TMDL + PBIR v2.0.0) usando el visual **HTML Content** con medidas DAX 100% dinámicas (`powerbi/dax/HUD_01..05_*.dax`), replicando el diseño Dark HUD de Figma (`Retail_Intelligence`, página `Olist · Dashboard HUD`).

| Página | Vista |
|---|---|
| **1. Resumen Ejecutivo** | ![Resumen Ejecutivo](docs/dashboard_01_resumen.png) |
| **2. Ventas y Categorías** | ![Ventas y Categorías](docs/dashboard_02_ventas.png) |
| **3. Logística y Entregas** | ![Logística y Entregas](docs/dashboard_03_logistica.png) |
| **4. Clientes RFM** | ![Clientes RFM](docs/dashboard_04_rfm.png) |
| **5. Reviews y Sentimiento** | ![Reviews y Sentimiento](docs/dashboard_05_reviews.png) |

## 🔗 Demo y Notebooks
- **Power BI Project:** [`powerbi/Retail_Intelligence.pbip`](powerbi/Retail_Intelligence.pbip) (respaldo PDF 5 páginas: [`powerbi/retail_intelligence.pdf`](powerbi/retail_intelligence.pdf))
- **App interactiva local:** `streamlit run app/streamlit_app.py`
- **Notebooks en nbviewer:**
  - [01 — EDA](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/01_eda.ipynb)
  - [02 — Segmentación RFM + K-Means](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/02_rfm_segmentation.ipynb)
  - [03 — Predicción de retraso (ML)](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/03_delay_prediction.ipynb)
  - [04 — Análisis de sentimiento (NLP)](https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/04_sentiment_analysis.ipynb)
- **Publicación Power BI Service (*Publish to web*):** `<pendiente de publicar desde Power BI Desktop>`

## 🛠️ Stack
Python 3.11, DuckDB, SQL, Power BI (TMDL / PBIR / DAX / HTML Content), Figma Console MCP, Power BI Modeling MCP, scikit-learn, TF-IDF, Streamlit, Playwright, pytest.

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
- **Modelo de retraso (`class_weight="balanced"` + umbral óptimo OOB `0.239`):** ROC-AUC `0.7631`, Precision `0.360`, Recall `0.355`, F1 `0.357` (vs. umbral `0.500`: Precision `0.593`, Recall `0.192`, F1 `0.290`) — `notebooks/03_delay_prediction.ipynb`
- **NLP (TF-IDF + LogisticRegression, 37.420 reseñas):** Accuracy `93%`, F1 Neg `0.87`, F1 Pos `0.95`. Top términos negativos: `não recomendo`, `não recebi`, `péssima`, `ruim`, `péssimo`, `diferente`, `demora`, `não chegou`, `quebrado`, `inferior` — `notebooks/04_sentiment_analysis.ipynb`

## 🗂️ Estructura
```text
Retail_Intelligence/
├── app/streamlit_app.py              # Demo interactiva (5 tabs + predictor ML)
├── docs/                             # architecture.png + capturas HUD 01..05
├── notebooks/                        # 01_eda, 02_rfm, 03_delay, 04_sentiment
├── powerbi/
│   ├── Retail_Intelligence.pbip      # Power BI Project (SemanticModel + Report PBIR)
│   ├── dax/                          # Medidas DAX HTML Content standalone
│   └── retail_intelligence.pdf       # Export 5 páginas (respaldo)
├── sql/                              # DDL modelo estrella + queries q01..q05
├── src/                              # load_data, build_star_model, features, train, export_powerbi
└── tests/test_data_quality.py        # 5 tests pytest (raw, estrella, RFM, exports)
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
