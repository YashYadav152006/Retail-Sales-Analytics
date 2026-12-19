# Final Project Report: Retail Sales Insights & Business Performance Dashboard

**Project Type:** End-to-End Data Analytics Curriculum Project (BCA)  
**Dataset:** EuroMart Stores Retail Transactions (`2011-01-01` to `2014-12-31`)  
**Tech Stack:** Python 3, NumPy, Pandas, Jupyter Notebook, SQLite (SQL), Matplotlib, Seaborn, Power BI Desktop, Git & GitHub

---

## 1. Introduction

Modern retail organizations generate thousands of sales transactions across multiple product lines, regions, shipping channels, and customer segments. Without structured analytics, raw transactional spreadsheets hide critical profitability leaks, regional pricing imbalances, and seasonal demand spikes.

The **Retail Sales Insights & Business Performance Dashboard** project demonstrates a complete, industry-standard Data Analytics workflow — taking unmodified retail transaction data (`Capstone1C_EuroMart Stores-1.xlsx`) through Python data exploration and cleaning, descriptive and IQR statistical analysis, a normalized 3NF SQLite relational database, publication-grade Matplotlib/Seaborn visualizations, and a 4-page Power BI executive dashboard specification.

---

## 2. Problem Statement

Management at EuroMart Stores experienced steady top-line revenue growth from 2011 to 2014, yet faced narrowing overall profit margins and a high share of unprofitable order line items. Key business questions requiring data-backed answers included:
1. How are total sales, profit, order volume, and Average Order Value (AOV) evolving across months and years?
2. Which categories, subcategories, and products generate the highest revenue vs. the strongest profit margins?
3. How does sales and profitability vary across European regions (`Central`, `North`, `South`) and individual countries?
4. How skewed is the transaction value distribution, and which orders represent statistical outliers?
5. What operational factor is driving negative-profit transactions, and what actions can improve overall margin?

---

## 3. Project Objectives

- Inspect, validate, and clean raw retail sales data while keeping raw and processed datasets strictly separated.
- Perform comprehensive Exploratory Data Analysis (EDA) across time, product, geography, customer, and discount dimensions.
- Apply descriptive statistics (Mean, Median, Mode, Variance, Standard Deviation, Quartiles, IQR) and IQR outlier detection using NumPy and Pandas.
- Design and populate a normalized SQLite relational database and verify all business KPIs through 10 analytical SQL queries.
- Create clear, executive-ready Matplotlib and Seaborn charts saved in `visualizations/`.
- Design a corporate 4-page Power BI interactive dashboard backed by schema-accurate DAX measures.
- Deliver evidence-based business recommendations derived strictly from verified dataset results.

---

## 4. Tools and Technologies

| Layer | Technologies Used | Purpose |
| :--- | :--- | :--- |
| **Programming & Analysis** | Python 3.14, NumPy 2.5, Pandas 3.1, OpenPyXL | Data ingestion, cleaning, EDA, feature engineering, statistics |
| **Interactive Notebooks** | Jupyter Notebook (`nbformat`, `ipykernel`) | Step-by-step reproducible notebooks (`01` to `04`) |
| **Database & Querying** | SQLite 3 (`sqlite3`), SQL | Normalized 5-table 3NF schema & 10 business queries |
| **Data Visualization** | Matplotlib 3.11, Seaborn 0.13 | 8 high-resolution (300 DPI) business & statistical charts |
| **Business Intelligence** | Power BI Desktop, DAX, JSON Theme | 4-page interactive dashboard blueprint, DAX measures, corporate theme |
| **Version Control** | Git & GitHub | Project tracking, documentation, and portfolio hosting |

---

## 5. Dataset Description

The source dataset (`data/raw/Capstone1C_EuroMart Stores-1.xlsx`, sheet **`Order Data`**) contains retail order line items from **EuroMart Stores** spanning four full calendar years (**January 1, 2011 – December 31, 2014**):

- **Raw Volume:** `8,047` line items × `17` columns (`Sheet1` in the Excel file is a small 6×2 summary pivot table and was excluded from transactional processing).
- **Cleaned Volume:** `8,045` line items × `24` columns (`17` standardized core columns + `7` derived calendar and financial features).
- **Business Scope:** `4,117` distinct customer orders, `792` unique customers, `1,810` unique products, `3` categories, `17` subcategories, `15` European countries, and `3` regions (`Central`, `North`, `South`).
- **Key Fields:** `Order_ID`, `Order_Date`, `Customer_Name`, `Country`, `State`, `City`, `Region`, `Segment`, `Ship_Mode`, `Category`, `Sub_Category`, `Product_Name`, `Discount`, `Sales`, `Profit`, `Quantity`, `Feedback`.

---

## 6. Data Collection

The Kaggle dataset (`archive.zip`) was extracted cleanly into `data/raw/Capstone1C_EuroMart Stores-1.xlsx`. Following analytics best practices:
- The original file inside `data/raw/` remains **completely unmodified**.
- `src/data_loader.py` handles loading raw `.xlsx` / `.csv` files cleanly and loading the cleaned CSV (`data/processed/cleaned_retail_sales.csv`) with parsed datetime columns.
- No synthetic or fabricated records were introduced at any stage.

---

## 7. Data Cleaning

Implemented in `src/data_cleaning.py` and documented step-by-step in `notebooks/02_Data_Cleaning.ipynb`:

1. **Column Standardization:** Renamed headers to clean SQL/Power BI-friendly names (e.g., `Order ID` → `Order_ID`, `Sub-Category` → `Sub_Category`, `Feedback?` → `Feedback`).
2. **Whitespace Trimming:** Stripped leading/trailing whitespace across all string columns.
3. **Missing Value Audit:** Verified `0` missing cells across all 17 columns.
4. **Duplicate Removal:** Identified and removed **2 exact duplicate rows** (`AZ-2012-5907386` and `AZ-2013-5637964`, identical across all 17 fields), reducing rows from `8,047` to **`8,045`**.
5. **Data Type & Range Validation:** Cast `Order_Date` to `datetime64`, validated `Sales > 0` (`0` invalid), `Quantity > 0` (`0` invalid), and `0 <= Discount <= 1` (`0` invalid). Retained all **`1,734` loss-making rows (`Profit < 0`)** as genuine business transactions.
6. **Feature Engineering:** Added `Order_Year`, `Order_Month`, `Order_Month_Name`, `Order_Year_Month`, `Order_Quarter`, `Unit_Price`, and `Profit_Margin_Pct`.
7. **Export & Verification:** Saved to `data/processed/cleaned_retail_sales.csv` and verified reload integrity (`8,045` rows × `24` columns, `0` nulls, `0` duplicates).

---

## 8. Exploratory Data Analysis

Executed via `src/analysis.py` and `notebooks/03_Exploratory_Data_Analysis.ipynb`:

### Overall Performance KPIs
| KPI | Verified Value |
| :--- | :---: |
| **Total Revenue** | `2,348,361.00` |
| **Total Profit** | `283,202.00` |
| **Overall Profit Margin** | `12.06%` |
| **Total Unique Orders** | `4,117` (`8,045` line items) |
| **Total Quantity Sold** | `30,348` units |
| **Average Order Value (AOV)** | `570.41` |
| **Unique Customers / Repeat Rate** | `792` customers (`96.09%` repeat buyers; avg `5.20` orders each) |
| **Loss-Making Line Items** | `1,734` (`21.55%` of all line items) |

### Category Breakdown
| Category | Revenue | Revenue Share | Profit | Profit Margin | Avg Discount |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Technology** | `886,015.00` | `37.73%` | `108,554.00` | `12.25%` | `12.58%` |
| **Office Supplies** | `823,537.00` | `35.07%` | `124,914.00` | `15.17%` | `9.50%` |
| **Furniture** | `638,809.00` | `27.20%` | `49,734.00` | `7.79%` | `15.50%` |

### Sub-Category Highlights
- **Top Revenue Sub-Categories:** Bookcases (`294,396`, `14.83%` margin), Copiers (`290,081`, `14.75%` margin), Phones (`282,559`, `9.78%` margin), Storage (`272,489`, `8.07%` margin), Appliances (`209,900`, `18.06%` margin).
- **Only Loss-Making Sub-Category:** **Tables** (`89,478` revenue, **`-20,731` net loss**, `-23.17%` margin, driven by a **`36.93%` average discount**).

### Regional & Country Performance
| Region | Revenue | Share | Profit | Margin | Avg Discount |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Central** | `1,315,216.00` | `56.01%` | `157,626.00` | `11.98%` | `9.62%` |
| **South** | `517,166.00` | `22.02%` | `54,137.00` | `10.47%` | `10.15%` |
| **North** | `515,979.00` | `21.97%` | `71,439.00` | `13.85%` | `15.25%` |

- **Top Revenue Countries:** France (`609,683`), Germany (`488,681`), United Kingdom (`420,497` — highest profit at `90,382`, `21.49%` margin), Italy (`252,742`), Spain (`249,318`).
- **Loss-Making Countries:** Netherlands (`-37,188`), Sweden (`-17,524`), Portugal (`-8,704`), Ireland (`-6,886`), and Denmark (`-3,608`) — all 5 carry ~`48%–51%` average discounts and account for **`-73,910` in combined losses**.

### Yearly & Monthly Trends
- **Yearly Revenue:** `414,348` (2011) → `548,843` (2012, `+32.46%`) → `630,140` (2013, `+14.81%`) → `755,030` (2014, `+19.82%`).
- **Profit Margin Compression:** Declined from `13.15%` (2011) to `11.30%` (2014) as high-discount items (`> 20%`) nearly doubled from `259` to `505`.
- **Peak / Lowest Month:** Highest revenue in **2014-08** (`107,069`); lowest in **2011-01** (`14,335`).

### Customer Segment & Top Products
- **Segments:** Consumer (`52.64%` share, `579.85` AOV), Corporate (`31.43%` share, highest AOV at `582.13` and highest avg order profit at `73.06`), Home Office (`15.93%` share, `521.59` AOV).
- **Top 3 Products:** *Nokia Smart Phone, Full Size* (`30,645`), *Hamilton Beach Stove, Silver* (`16,890`, `34.21%` margin), *Cisco Smart Phone, Cordless* (`14,723`).

---

## 9. Statistical Analysis

Executed via `src/analysis.py` and `notebooks/04_Statistical_Analysis.ipynb` using NumPy and Pandas:

| Metric | Mean | Median | Mode | Variance | Std Dev | Min | Q1 (25%) | Q3 (75%) | Max | IQR | Upper Fence | Outliers |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Sales** | 291.90 | 117.00 | 27.00 | 235,475.92 | 485.26 | 3.00 | 48.00 | 313.00 | 6,517.00 | 265.00 | 710.50 | `876` (`10.89%`) |
| **Profit** | 35.20 | 14.00 | 0.00 | 31,736.62 | 178.15 | -3,060.00 | 1.00 | 47.00 | 2,476.00 | 46.00 | 116.00 | `1,432` (`17.80%`) |
| **Quantity** | 3.77 | 3.00 | 3.00 | 4.86 | 2.20 | 1.00 | 2.00 | 5.00 | 14.00 | 3.00 | 9.50 | `149` (`1.85%`) |
| **Discount** | 0.11 | 0.00 | 0.00 | 0.03 | 0.18 | 0.00 | 0.00 | 0.10 | 0.85 | 0.10 | 0.25 | `1,426` (`17.73%`) |

- **Skewness Interpretation:** For `Sales`, `Mean (291.90) > Median (117.00) > Mode (27.00)`, proving strong right-skewness where high-value enterprise/bulk orders pull the average above the typical transaction.
- **Correlation Analysis:** `Discount` vs. `Profit_Margin_Pct` shows a very strong negative Pearson correlation of **`r = -0.820`** (and `Discount` vs. `Profit` is `r = -0.351`), while `Sales` vs. `Profit` is moderately positive (`r = +0.441`).

---

## 10. SQL Implementation

Implemented in `sql/database_schema.sql`, `sql/sales_analysis_queries.sql`, and `sql/setup_database.py` using SQLite (`data/processed/retail_sales.db`):

- **3NF Relational Schema (5 Tables):**
  - `customers` (`792` rows)
  - `locations` (`1,001` rows)
  - `products` (`1,810` rows)
  - `orders` (`4,117` rows)
  - `order_items` (`8,045` rows)
- **Analytical Queries (10 Business Queries):** Implemented total revenue/profit, order summary, category breakdown, above-average revenue products (dynamic `HAVING SUM(oi.sales) >= (SELECT AVG(sales) * 10.0 FROM order_items)` filter), region performance (3-table `JOIN`), monthly revenue (`strftime('%Y-%m')`), Top 10 products, segment AOV (`WITH` CTE + `UNION ALL`), top category, and yearly trend with high-discount/loss counters.
- **Verification:** Automated assertions in `sql/setup_database.py` (and the universal runner `run_pipeline.py`) confirmed **100% exact parity** between SQLite query outputs and Python Pandas results across all KPIs.

---

## 11. Data Visualization

Generated 8 publication-grade charts (300 DPI) via `src/visualization.py` inside `visualizations/`:
1. `01_monthly_sales_trend.png` — 48-month revenue trajectory + 3-month moving average + `2014-08` peak annotation.
2. `02_category_sales_profit.png` — Category revenue vs. profit with profit margins.
3. `03_region_sales_comparison.png` — Regional sales & profit with revenue shares and margins.
4. `04_top_10_products.png` — Horizontal bar chart of Top 10 products color-coded by category.
5. `05_sales_distribution_histogram.png` — Histogram + KDE with Median, Mean, and IQR Upper Fence lines.
6. `06_outlier_boxplot.png` — Side-by-side Sales & Profit box plots by category showing IQR outliers.
7. `07_correlation_heatmap.png` — Annotated Pearson correlation matrix (`RdBu_r` diverging scale).
8. `08_discount_impact_profit.png` — Net profit/loss and loss rate across four discount tiers.

---

## 12. Power BI Dashboard

Documented in `powerbi/dashboard_requirements.md`, `powerbi/dax_measures.md`, and `powerbi/corporate_theme.json`:
- **Data Model:** Star schema connecting a calculated `DateTable` (2011–2014) to `cleaned_retail_sales[Order_Date]`.
- **Corporate Theme:** Ready-to-import JSON theme with `#F5F7FA` canvas, `#0F2942` navy headings, `#1D6FA5` blue, `#0F9D8A` teal, and `#D9534F` loss highlights.
- **4 Interactive Pages:** Executive Overview, Product Performance, Regional Analysis, and Business Insights — powered by verified DAX measures (`Total Sales`, `Total Orders`, `Total Quantity`, `Average Order Value`, `Total Profit`, `Profit Margin %`, `Previous Month Sales`, `MoM Growth %`, `YoY Growth %`, and conditional formatting).

---

## 13. Key Findings

1. **Aggressive Discounting Is the #1 Profit Leak:** Transactions with `0%` discount (`4,907` items) achieved **`0.0%` loss rate** and **`+313,131` profit (`25.40%` margin)**. By contrast, discounts of `21%–40%` lost `-28,233` (`76.4%` loss rate) and discounts `> 40%` lost **`-115,619` (`96.9%` loss rate)** — erasing over a third of all healthy profit.
2. **Strong Top-Line Growth Masking Margin Erosion:** Revenue grew `+82.2%` from 2011 to 2014, but doubling the count of deeply discounted items (`259` → `505`) reduced annual profit margin from `13.15%` to `11.30%`.
3. **Tables Drag Down Furniture Profitability:** Furniture delivers the lowest margin (`7.79%`) largely because **Tables** lost `-20,731` (`-23.17%` margin) at a `36.93%` average discount.
4. **Five Countries Operate at Severe Net Losses:** Netherlands, Sweden, Portugal, Ireland, and Denmark averaged `48%–51%` discounts and lost `-73,910` combined — while UK (`21.49%` margin), Spain (`18.87%`), and Germany (`17.66%`) proved highly profitable.
5. **High Customer Loyalty & Corporate Value:** `96.09%` of customers are repeat buyers averaging `5.20` orders each, and the **Corporate** segment achieves the highest AOV (`582.13`) and order profit (`73.06`).

---

## 14. Business Recommendations

1. **Enforce a 20% Discretionary Discount Cap:** Require manager approval for any discount above `20%`. Eliminating or repricing the `> 40%` discount tier alone addresses **`-115,619`** in annualised historical losses.
2. **Restructure Pricing & Bundling for Furniture (Especially Tables):** Reduce average discounts on Tables from `36.93%` toward `<= 15%`, or bundle Tables with high-margin Chairs/Office Supplies rather than offering steep standalone markdowns.
3. **Conduct a Regional Pricing Audit in 5 Loss-Making Countries:** Immediately review promotional pricing in **Netherlands, Sweden, Portugal, Ireland, and Denmark** where ~50% average discounts make almost every sale unprofitable.
4. **Expand High-Margin Star Categories & Products:** Scale inventory and targeted campaigns for **Appliances** (`18.06%` margin), **Bookcases** (`14.83%`), **Copiers** (`14.75%`), and top earners like *Nokia Smart Phone, Full Size* and *Hamilton Beach Stove, Silver*.
5. **Leverage Strong Repeat Buyers with Corporate Loyalty Programs:** With `96.09%` repeat customers and strong Corporate AOV (`582.13`), replace steep blanket discounts with tiered volume rebates or free shipping upgrades (`Economy Plus` / `Priority`) that preserve margin.

---

## 15. Limitations

- **Historical Timeframe:** Data covers `2011–2014`, so trends reflect historical European retail conditions rather than current post-2020 inflation/e-commerce dynamics.
- **Missing Cost & Delivery Timestamps:** The dataset does not include `Ship_Date`, product unit cost breakdown (COGS vs. shipping cost), or marketing acquisition spend, preventing lead-time SLA or CAC/LTV analysis.
- **Currency Units:** Monetary values (`Sales`, `Profit`) are reported without an explicit currency symbol in the raw Excel sheet.

---

## 16. Future Scope

- **Sales Forecasting:** Add time-series forecasting (ARIMA / Prophet / Exponential Smoothing) on the 48-month revenue series to predict 2015 monthly demand and seasonal peaks.
- **Customer Segmentation (RFM / Clustering):** Apply Recency-Frequency-Monetary (RFM) scoring and K-Means clustering on the `792` customers to personalize retention campaigns.
- **Automated Live Pipeline:** Schedule Python ETL + SQLite/PostgreSQL refreshes connected directly to Power BI Service via an on-premises data gateway.
- **Price Elasticity Modeling:** Model optimal discount thresholds per sub-category to maximize total profit rather than raw order volume.

---

## 17. Conclusion

This project successfully delivered an end-to-end **Retail Sales Insights & Business Performance Dashboard** across Python, NumPy, Pandas, Jupyter Notebook, SQLite, Matplotlib, Seaborn, and Power BI. Every metric, statistical boundary, SQL result, and business recommendation was computed and cross-verified directly from the 8,045 cleaned EuroMart Stores transactions. The analysis demonstrates clearly that EuroMart Stores has a strong, growing revenue engine (`+82.2%` over 4 years) and loyal repeat customers (`96.09%`), and that disciplined discount governance (`<= 20%`) represents the single largest lever to dramatically lift net profitability.
