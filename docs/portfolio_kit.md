# Kit de Publicación y Portafolio — Retail Intelligence

Guía lista para copiar y pegar con los **3 últimos pasos externos** que requieren tu cuenta personal (Power BI Service, sitio web de portafolio, CV y LinkedIn).

---

## 1. Publicar en Power BI Service (*Publish to web*)

1. En **Power BI Desktop** con [`powerbi/Retail_Intelligence.pbip`](../powerbi/Retail_Intelligence.pbip) abierto y guardado, pulsa **Inicio → Publicar → Mi área de trabajo** (cuenta personal gratuita).
2. En **Power BI Service** (`https://app.powerbi.com`), abre el informe `Retail_Intelligence` y ve a **Archivo → Insertar informe → Publicar en la web (público)**.
3. Copia la URL pública generada y reemplaza `<pendiente de publicar desde Power BI Desktop>` en:
   - `README.md` (sección **Demo y Notebooks**).
   - Tu portafolio web (`demoUrl` abajo).

> **Nota:** El dataset Olist es público (CC BY-NC-SA 4.0) y no contiene datos sensibles. Si tu tenant corporativo bloquea *Publish to web*, usa una cuenta personal o el respaldo PDF en [`powerbi/retail_intelligence.pdf`](retail_intelligence.pdf).

---

## 2. Entrada lista para tu portafolio web (`constants.ts` / `types.ts`)

```ts
export interface Project {
  id: string;
  title: string;
  description: string;
  tags: string[];
  imageUrl: string;
  updatedAt: string;
  category: ProjectCategory;
  demoUrl?: string;
  repoUrl?: string;
  notebookUrl?: string;
  docsUrl?: string;
  impact?: string[];
  dataset?: string;
}

// Agregar en el array de proyectos (constants.ts)
{
  id: '7',
  title: 'Retail Intelligence — E-commerce Analytics End-to-End',
  description:
    'Análisis end-to-end sobre 96.478 pedidos entregados de Olist (Brasil, 2016–2018): modelo estrella SQL/DuckDB (9 tablas), dashboard ejecutivo de 5 páginas en Power BI Dark HUD (HTML Content Secure + segmentadores nativos sincronizados + tooltips), sincronizado con Figma, segmentación RFM + K-Means por cliente único, predicción balanceada de retrasos (Random Forest + SHAP) y análisis de sentimiento NLP (TF-IDF + Regresión Logística).',
  tags: ['SQL', 'DuckDB', 'Power BI', 'DAX', 'Figma', 'Python', 'Machine Learning', 'SHAP', 'NLP', 'Streamlit'],
  imageUrl: 'https://res.cloudinary.com/dowmf68wy/image/upload/v1797693847/dashboard_01_resumen_omf4os.png',
  updatedAt: 'Dic 2026',
  category: 'Power BI',
  demoUrl: 'https://app.powerbi.com/view?r=eyJrIjoiMzdjODE0NjUtYWMyNC00YzAxLWEyMmYtOTAwNWIxN2E2YTQ0IiwidCI6IjZjYTM0YWUxLTQ2NmYtNDRiYy1hN2FhLTBhYzVhNzhjNjFiMSIsImMiOjR9',
  repoUrl: 'https://github.com/Alejndromaldonado/retail-intelligence',
  notebookUrl: 'https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/03_delay_prediction.ipynb',
  docsUrl: 'https://github.com/Alejndromaldonado/retail-intelligence/blob/main/powerbi/retail_intelligence.pdf',
  impact: [
    '96.478 pedidos entregados y R$ 15,42M analizados con modelo estrella SQL/DuckDB (9 tablas)',
    'Dashboard Power BI de 5 páginas Dark HUD replicado en Figma, con segmentadores nativos sincronizados y 39 tooltips',
    '4 segmentos RFM sobre 93.358 clientes únicos (Champions = 2,6% de la base / 18,2% de ingresos)',
    'Modelo balanceado de retrasos: ROC-AUC 0.763 + explicabilidad SHAP (umbral OOB 0.239)',
    'NLP sobre 37.420 reseñas: Accuracy 93%, F1 Negativo 0.87 e identificación de drivers de quejas',
  ],
  dataset: 'Olist Brazilian E-Commerce (Kaggle · CC BY-NC-SA 4.0)',
}
```

### Enlaces verificados de `nbviewer`
- **01 — EDA:** `https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/01_eda.ipynb`
- **02 — RFM + K-Means:** `https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/02_rfm_segmentation.ipynb`
- **03 — Predicción de retrasos (ML + SHAP):** `https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/03_delay_prediction.ipynb`
- **04 — Análisis de sentimiento (NLP):** `https://nbviewer.org/github/Alejndromaldonado/retail-intelligence/blob/main/notebooks/04_sentiment_analysis.ipynb`

---

## 3. Bullets listos para tu CV

> **Retail Intelligence — E-commerce Analytics End-to-End** | Python, SQL/DuckDB, Power BI, DAX, Figma, Scikit-Learn, SHAP, NLP
> - Diseñé y validé un **modelo estrella** de 9 tablas en DuckDB/SQL sobre **96.478 pedidos entregados** (`R$ 15,42M`) con pruebas automatizadas (`pytest`).
> - Construí un **dashboard ejecutivo Power BI de 5 páginas** (Dark HUD con `HTML Content Secure`, segmentadores nativos sincronizados, 39 tooltips y medidas DAX 100% dinámicas) replicado en Figma.
> - Segmenté **93.358 clientes únicos** (`customer_unique_id`) con **RFM + K-Means**, detectando que el **2,6% (`Champions`) genera el 18,2% de los ingresos** (ticket medio `R$ 1.161`).
> - Entrené un **Random Forest balanceado** para predicción de retrasos (**ROC-AUC 0.763**, umbral óptimo OOB `0.239`, explicabilidad **SHAP**) y un modelo **NLP (TF-IDF + Regresión Logística)** con **93% de accuracy** sobre **37.420 reseñas**, cuantificando que los retrasos multiplican ×5,9 las calificaciones negativas (`54,0%` vs `9,2%`).

---

## 4. Borrador de publicación para LinkedIn

> 🚀 Acabo de publicar **Retail Intelligence**, un proyecto *end-to-end* de analítica e-commerce sobre el dataset público **Olist (Brasil, 2016–2018)** con **96.478 pedidos entregados** y **`R$ 15,42M`** en ingresos analizados.
>
> **¿Qué construí?**
> 1️⃣ **Data Warehouse / SQL (DuckDB):** modelo estrella de 9 tablas, 5 queries analíticas (tendencias, categorías, retrasos, RFM real y cohortes) y suite de calidad con `pytest`.
> 2️⃣ **Power BI + Figma (Dark HUD · 5 páginas):** diseño replicado en Figma y llevado a Power BI con `HTML Content Secure`, segmentadores nativos sincronizados, 39 tooltips explicativos y tarjetas KPI sin métricas redundantes.
> 3️⃣ **Segmentación RFM + K-Means:** agrupada por `customer_unique_id` real (`93.358` personas). Hallazgo clave: el **2,6% (`Champions`) concentra el 18,2% de las ventas** con ticket medio `7×` superior al resto.
> 4️⃣ **ML + SHAP y NLP:** Random Forest balanceado para riesgo de retraso (**ROC-AUC 0.763** + explicabilidad SHAP) y análisis de sentimiento sobre `37.420` reseñas (**93% accuracy**), demostrando que un retraso cae la nota media de **4,29★ a 2,57★**.
> 5️⃣ **App interactiva local (Streamlit)** para explorar datos y probar el predictor de retrasos en vivo.
>
> 💻 Código y notebooks: https://github.com/Alejndromaldonado/retail-intelligence
> 📊 Dashboard Power BI: https://app.powerbi.com/view?r=eyJrIjoiMzdjODE0NjUtYWMyNC00YzAxLWEyMmYtOTAwNWIxN2E2YTQ0IiwidCI6IjZjYTM0YWUxLTQ2NmYtNDRiYy1hN2FhLTBhYzVhNzhjNjFiMSIsImMiOjR9
>
> #DataAnalytics #PowerBI #SQL #MachineLearning #NLP #Python #Portfolio
