# Data Directory Guide

This folder strictly separates **raw** source data from **processed** analytics-ready data.

## Folder Policy
- `data/raw/Capstone1C_EuroMart Stores-1.xlsx` — Original unmodified Kaggle dataset (**EuroMart Stores**). Never edit or overwrite files in `data/raw/`.
- `data/processed/cleaned_retail_sales.csv` — Cleaned, validated, feature-enriched dataset produced by `src/data_cleaning.py` and `notebooks/02_Data_Cleaning.ipynb`.

## Raw Dataset Summary (`Order Data` Sheet)
- **Workbook Sheets**: `Sheet1` (6x2 segment pivot summary — ignored) and `Order Data` (full transaction table — used).
- **Raw Dimensions**: `8,047` rows x `17` columns (`4,117` unique orders, `792` customers, `1,810` products, `15` European countries, `3` regions).
- **Date Coverage**: `2011-01-01` to `2014-12-31` (4 full years).
- **Data Quality Findings**:
  - `0` missing values across all 17 columns.
  - `2` exact duplicate rows (`AZ-2012-5907386` and `AZ-2013-5637964`) removed during cleaning.
  - `0` invalid sales (`<= 0`), invalid quantities (`<= 0`), or out-of-range discounts.
  - `1,734` loss-making line items (`Profit < 0`) retained as genuine business records.

## Cleaned Dataset Schema (`cleaned_retail_sales.csv` — 8,045 rows x 24 columns)

| Column | Type | Source / Description |
| :--- | :--- | :--- |
| `Order_ID` | string | Transaction / Order identifier |
| `Order_Date` | datetime | Order date (`YYYY-MM-DD`) |
| `Customer_Name` | string | Customer full name |
| `Country`, `State`, `City`, `Region` | string | Geographic hierarchy (15 countries, 3 regions: Central, North, South) |
| `Segment` | string | Customer segment (`Consumer`, `Corporate`, `Home Office`) |
| `Ship_Mode` | string | Shipping mode (`Economy`, `Economy Plus`, `Priority`, `Immediate`) |
| `Category`, `Sub_Category`, `Product_Name` | string | Product hierarchy (3 categories, 17 subcategories, 1,810 products) |
| `Discount` | float | Discount fraction (`0.00` to `0.85`) |
| `Sales` | float | Line-item revenue |
| `Profit` | float | Net profit or loss |
| `Quantity` | int | Units ordered |
| `Feedback` | bool | Customer feedback indicator (renamed from `Feedback?`) |
| `Order_Year`, `Order_Month`, `Order_Month_Name`, `Order_Year_Month`, `Order_Quarter` | int / string | Derived calendar features for trend analysis |
| `Unit_Price` | float | Derived (`Sales / Quantity`) |
| `Profit_Margin_Pct` | float | Derived (`(Profit / Sales) * 100`) |
