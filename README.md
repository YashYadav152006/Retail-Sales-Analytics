# Retail Sales Insights & Business Performance Dashboard

An end-to-end **Data Analytics** project analyzing four years of European retail transaction data (**EuroMart Stores**, `2011–2014`) using **Python, NumPy, Pandas, Jupyter Notebook, SQL (SQLite), Matplotlib, Seaborn, and Power BI**.

---

## Executive Snapshot (Verified Results)

| Metric | Result |
| :--- | :--- |
| **Cleaned Records** | `8,045` line items (`4,117` unique orders, `792` customers, `1,810` products) |
| **Date Range** | `2011-01-01` to `2014-12-31` (15 European countries, 3 regions) |
| **Total Revenue** | `2,348,361.00` |
| **Total Profit** | `283,202.00` (**12.06%** overall profit margin) |
| **Average Order Value (AOV)** | `570.41` |
| **4-Year Revenue Growth** | `+82.2%` (`414,348` in 2011 → `755,030` in 2014) |
| **Top Revenue Category** | **Technology** (`886,015`, `37.73%` share) |
| **Most Profitable Category** | **Office Supplies** (`124,914` profit, `15.17%` margin) |
| **Primary Profit Leak** | Discounts `> 20%` generated `-143,852` in net losses (`Discount` vs. `Profit Margin` correlation: `r = -0.82`) |

---

## Project Folder Structure

```text
Retail-Sales-Analytics/
├── data/
│   ├── raw/
│   │   └── Capstone1C_EuroMart Stores-1.xlsx   # Original unmodified Kaggle dataset
│   ├── processed/
│   │   ├── cleaned_retail_sales.csv            # 8,045 cleaned & enriched rows
│   │   └── retail_sales.db                     # Normalized 5-table 3NF SQLite DB
│   └── README.md
├── notebooks/
│   ├── 01_Data_Exploration.ipynb               # Structure, nulls, duplicates, sanity checks
│   ├── 02_Data_Cleaning.ipynb                  # Cleaning pipeline & feature engineering
│   ├── 03_Exploratory_Data_Analysis.ipynb      # KPIs, trends, categories, regions, discounts
│   └── 04_Statistical_Analysis.ipynb           # Mean, Median, Mode, Std, IQR, Outliers
├── sql/
│   ├── database_schema.sql                     # 3NF relational schema (5 tables + indexes)
│   ├── sales_analysis_queries.sql              # 10 core business analysis queries
│   └── setup_database.py                       # Builds SQLite DB & verifies SQL vs Python
├── src/
│   ├── __init__.py
│   ├── data_loader.py                          # Universal loader (.csv/.tsv/.xlsx/.xls/.json)
│   ├── data_cleaning.py                        # Adaptive cleaning & alias auto-mapping
│   ├── analysis.py                             # EDA & statistical analysis functions
│   ├── advanced_analytics.py                   # Forecast, What-If Simulator, RFM, Market Basket, Anomalies, Excel export
│   ├── pro_analytics.py                        # ABC/Pareto, Cohort Retention & CLV, YoY Deltas, Data Quality, Ask-Your-Data NL-SQL
│   └── visualization.py                        # Generates 8 Indigo-Emerald 300-DPI PNG charts
├── tests/
│   └── test_analytics.py                       # Automated 10-test unittest verification suite
├── .github/workflows/
│   └── ci.yml                                  # GitHub Actions CI pipeline (runs pipeline + unit tests)
├── dashboard/
│   └── index.html                              # 7-tab interactive BI web dashboard (Light & Dark modes)
├── visualizations/
│   ├── 01_monthly_sales_trend.png
│   ├── 02_category_sales_profit.png
│   ├── 03_region_sales_comparison.png
│   ├── 04_top_10_products.png
│   ├── 05_sales_distribution_histogram.png
│   ├── 06_outlier_boxplot.png
│   ├── 07_correlation_heatmap.png
│   └── 08_discount_impact_profit.png
├── powerbi/
│   ├── dashboard_requirements.md               # 4-page executive Power BI build blueprint
│   ├── dax_measures.md                         # Verified DAX measures & DateTable
│   └── corporate_theme.json                    # Importable Power BI corporate color theme
├── reports/
│   └── final_project_report.md                 # Complete 17-section final project report
├── dashboard.py                                # Interactive BI server (http://127.0.0.1:8050)
├── start_dashboard.bat                         # One-click Windows dashboard launcher
├── run_pipeline.py                             # Single-command runner for any retail dataset
├── requirements.txt
├── .gitignore
└── README.md
```

---

## How to Run & Reproduce Everything

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Run on ANY Retail Dataset (Single Command)
The pipeline automatically detects file format (`.csv`, `.tsv`, `.xlsx`, `.xls`, `.json`), picks the main Excel sheet, maps common column aliases (`Revenue` → `Sales`, `Invoice` → `Order_ID`, `Dept` → `Category`, `Zone` → `Region`, etc.), strips currency symbols, and adapts gracefully when optional columns like `Profit` or `Discount` are absent:

```powershell
# Run end-to-end on the default dataset in data/raw/
python run_pipeline.py

# Run end-to-end on ANY custom user retail file
python run_pipeline.py --input "C:\path\to\your_sales_data.csv"

# Optional: specify an Excel sheet name and print all 10 SQL query tables
python run_pipeline.py --input "C:\path\to\your_sales_data.xlsx" --sheet "Orders" --show-sql
```

You can also run each module individually:
```powershell
python src/data_cleaning.py
python src/analysis.py
python sql/setup_database.py
python src/visualization.py
```

### 3. Open Jupyter Notebooks
```powershell
python -m notebook notebooks/
```

### 4. Build the Power BI Dashboard
1. Open **Power BI Desktop** → **Get Data → Text/CSV** → select `data/processed/cleaned_retail_sales.csv`.
2. Import the corporate theme: **View → Themes → Browse for themes** → select `powerbi/corporate_theme.json`.
3. Create `DateTable` and measures from `powerbi/dax_measures.md`.
4. Follow the 4-page layout and KPI verification checklist in `powerbi/dashboard_requirements.md`.

---

## Git & GitHub Upload + Free Live Hosting on Render

### 1. Push to GitHub
```powershell
cd "c:\Users\hp\Downloads\python\pandey project\Retail-Sales-Analytics"
git init
git add .
git commit -m "Complete Pro-level Retail Sales Insights & Business Performance Dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/Retail-Sales-Analytics.git
git push -u origin main
```

### 2. Deploy Live on Render (Full Python + SQLite + Excel + Upload)
This repository includes a ready-to-use `render.yaml` Blueprint and slim `requirements-render.txt`:
1. Sign in to https://dashboard.render.com with your GitHub account.
2. Click **New + → Blueprint** (or **Web Service**) and select your `Retail-Sales-Analytics` repo.
   - If using **Blueprint**, Render reads `render.yaml` automatically — just click **Apply**!
   - If using **Web Service** manually:
     - **Build Command:** `pip install -r requirements-render.txt`
     - **Start Command:** `python dashboard.py --no-browser`
     - **Health Check Path:** `/health`
     - **Instance Type:** `Free`
3. Wait ~1–2 minutes for the build to complete and open your live `https://retail-sales-insights-dashboard.onrender.com` URL!

---

## Development Progress Checklist
- [x] **Phase 1**: Environment inspection, folder setup, package installation, and Kaggle dataset extraction (`Capstone1C_EuroMart Stores-1.xlsx`)
- [x] **Phase 2**: Data Exploration and Cleaning (`src/data_loader.py`, `src/data_cleaning.py`, Notebooks `01` & `02`, `data/processed/cleaned_retail_sales.csv`)
- [x] **Phase 3**: Exploratory Data Analysis and Statistical Analysis (`src/analysis.py`, Notebooks `03` & `04`)
- [x] **Phase 4**: SQLite Relational Database and Business Queries (`sql/database_schema.sql`, `sql/sales_analysis_queries.sql`, `sql/setup_database.py`, `data/processed/retail_sales.db`)
- [x] **Phase 5**: Matplotlib and Seaborn Visualizations (`src/visualization.py`, 8 PNG charts in `visualizations/`)
- [x] **Phase 6**: Power BI Dashboard Blueprint, DAX Measures & Corporate Theme (`powerbi/`)
- [x] **Phase 7**: Final 17-Section Project Report (`reports/final_project_report.md`), polished `README.md`, and GitHub preparation
