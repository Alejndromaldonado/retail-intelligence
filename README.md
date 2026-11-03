# Retail Intelligence — E-commerce Analytics End-to-End

Análisis end-to-end sobre el dataset Olist (e-commerce brasileño, ~100k pedidos):
SQL (modelo estrella) + Power BI (dashboard ejecutivo) + ML (predicción de retraso, segmentación RFM) + NLP (sentimiento de reviews).

## 🎯 Preguntas de negocio
1. ¿Cuál es la tendencia de ventas y ticket medio por mes/estado?
2. ¿Qué categorías generan más ingresos y cuáles tienen peor review?
3. ¿Dónde se concentra la logística lenta (retrasos por estado/vendedor)?
4. ¿Qué segmentos de clientes (RFM) aportan el 80% de ingresos (Pareto)?
5. ¿Podemos predecir si un pedido se retrasará antes de enviarlo?
6. ¿Qué dicen los clientes en las reviews negativas (temas recurrentes)?

## 📊 Demo
- Power BI (público): <URL Publish to web>
- Notebook (nbviewer): <URL>

## 🗂️ Estructura
Ver `PLAN_RETAIL_INTELLIGENCE.md` para el detalle completo.

## 🛠️ Stack
Python, DuckDB/PostgreSQL, Power BI, scikit-learn, SHAP, Streamlit

## 📈 Resultados clave
- Revenue total: R$ 15.843.553,24 (pedidos entregados)
- Pedidos entregados analizados: 96.478
- % pedidos retrasados: 8,11%
- Tiempo medio de entrega: 12,5 dias
- Estado con mayor % de retraso: AL (23,93%)
- 4 segmentos RFM (ver notebooks/02_rfm_segmentation.ipynb)
- Modelo de retraso: ROC-AUC 0.76, Precision 0.65, Recall 0.18, F1 0.28 (notebooks/03_delay_prediction.ipynb)
- NLP: top terminos de reviews negativas (notebooks/04_sentiment_analysis.ipynb)

## 🚀 Cómo reproducir
1. Configurar credenciales de Kaggle en `.env` (KAGGLE_USERNAME, KAGGLE_KEY)
2. `pip install -r requirements.txt`
3. `python src/load_data.py` (carga CSVs crudos a DuckDB)
4. `python src/build_star_model.py` (construye modelo estrella)
5. `python src/export_powerbi.py` (exporta CSVs para Power BI)
6. Abrir `powerbi/retail_intelligence.pbix` (o importar CSVs de `data/processed/powerbi/`)
7. Ejecutar notebooks en `notebooks/`

## 📄 Licencia del dataset
CC BY-NC-SA 4.0 (Olist) — https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
