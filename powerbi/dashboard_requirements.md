# Power BI Interactive Dashboard — Design Blueprint & Build Guide

**Dashboard Title:** Retail Sales Insights & Business Performance Dashboard  
**Data Source:** `data/processed/cleaned_retail_sales.csv` (8,045 cleaned records, 2011–2014)  
**Theme File:** `powerbi/corporate_theme.json`  
**DAX Reference:** `powerbi/dax_measures.md`

---

## 1. Visual Design System (Corporate Analytics Theme)

To make the dashboard look like an executive BI report rather than a cluttered template:
- **Canvas Size:** Standard 16:9 (`1280 × 720 px`)
- **Canvas Background:** Soft light grey `#F5F7FA`
- **Card / Visual Surface:** Crisp white `#FFFFFF` with `8 px` rounded corners, subtle `#E2E8F0` border, and `12–16 px` uniform gutter spacing
- **Color Palette:**
  - **Primary Headings / Dark Accents:** Deep Navy `#0F2942`
  - **Primary Revenue Accent:** Corporate Blue `#1D6FA5`
  - **Profit / Positive Trend Accent:** Teal `#0F9D8A`
  - **Warning / Watchlist Accent:** Amber `#E08E0B`
  - **Negative / Loss Alert:** Coral Red `#D9534F`
- **Typography:** `Segoe UI` (`20 pt Bold` page header, `13 pt Semibold` visual titles, `26 pt Bold` KPI callouts, `10 pt` axis labels)
- **Apply Automatically:** In Power BI Desktop, go to **View → Themes → Browse for themes** and import `powerbi/corporate_theme.json`.

---

## 2. Data Import & Star-Schema Setup

1. Open **Power BI Desktop → Get Data → Text/CSV** and select `data/processed/cleaned_retail_sales.csv`.
2. In **Power Query Editor**, verify column data types:
   - `Order_Date` → **Date**
   - `Sales`, `Profit`, `Discount`, `Unit_Price`, `Profit_Margin_Pct` → **Decimal Number**
   - `Quantity`, `Order_Year`, `Order_Month` → **Whole Number**
   - `Feedback` → **True/False**
3. Click **Close & Apply**.
4. Create `DateTable`, calculated columns (`Discount Band`, `Discount Band Sort`, `Sales Bucket`), and the `_Measures` table from `powerbi/dax_measures.md`.
5. In **Model View**, connect `DateTable[Date]` (1) → `cleaned_retail_sales[Order_Date]` (*), and mark `DateTable` as the Date Table.

---

## 3. Multi-Page Dashboard Architecture

### Page 1: Executive Overview
**Goal:** Give leadership an immediate 10-second health check on sales, profit, order volume, and key drivers.

```text
+------------------------------------------------------------------------------+
| RETAIL SALES INSIGHTS — EXECUTIVE OVERVIEW     [Date Slicer] [Region] [Seg]  |
+--------------+--------------+--------------+--------------+------------------+
| Total Sales  | Total Profit | Profit Mgn % | Total Orders | Avg Order Value  |
|  2,348,361   |   283,202    |    12.06%    |    4,117     |     570.41       |
+--------------+--------------+--------------+--------------+------------------+
|  [Line Chart: Monthly Sales Trend (DateTable[Year-Month] vs Total Sales)]    |
|  (Width: 100% — shows 2011–2014 upward trend & seasonal peaks)               |
+--------------------------------------+---------------------------------------+
| [Clustered Bar: Sales & Profit by    | [Clustered Bar / Donut: Sales by      |
|  Category (Technology, Office, Furn)]|  Region (Central, South, North)]      |
+--------------------------------------+---------------------------------------+
```

**Visuals & Field Mappings:**
1. **Top Header Bar:** Navy banner (`#0F2942`) with white title + 3 compact dropdown slicers (`DateTable[Date]` Between slider, `Region`, `Segment`).
2. **KPI Card Row (5 or 6 Cards):** `Total Sales`, `Total Profit`, `Profit Margin %`, `Total Orders`, `Total Quantity`, `Average Order Value`.
3. **Monthly Sales Trend (Line Chart):** X-axis = `DateTable[Year-Month]`, Y-axis = `[Total Sales]` (Secondary or Tooltip = `[Total Profit]`, `[MoM Sales Growth %]`). Enable data markers and subtle area shading.
4. **Sales by Category (Clustered Bar Chart):** Y-axis = `Category`, X-axis = `[Total Sales]` and `[Total Profit]`, Tooltip = `[Profit Margin %]`.
5. **Sales by Region (Clustered Column or Donut Chart):** Legend/Axis = `Region`, Values = `[Total Sales]`, Tooltip = `[Total Profit]`, `[Profit Margin %]`.

---

### Page 2: Product Performance
**Goal:** Identify star products, high-margin subcategories, and low-margin volume traps.

**Visuals & Field Mappings:**
1. **Top Slicers:** `Category`, `Sub_Category`, `DateTable[Year]`.
2. **Top 10 Products (Horizontal Bar Chart):**
   - Y-axis = `Product_Name`, X-axis = `[Total Sales]`
   - Filter pane: `Product_Name` → **Top N** → Top `10` by `[Total Sales]`
   - Data color: Conditional formatting using `[Profit Status Color]` or Legend = `Category`
   - Tooltips: `[Total Profit]`, `[Profit Margin %]`, `[Total Quantity]`
3. **Category-Wise Revenue & Profit (Clustered Column Chart):** X-axis = `Category`, Values = `[Total Sales]`, `[Total Profit]`.
4. **Sub-Category Performance (Horizontal Bar or Matrix Table):** Rows = `Sub_Category`, Values = `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]` (conditional font color), `[Average Discount %]`.
5. **Quantity vs. Revenue (Scatter Chart):**
   - Details = `Sub_Category`, Legend = `Category`
   - X-axis = `[Total Quantity]`, Y-axis = `[Total Sales]`, Size = `[Total Profit]` (or absolute value)
   - Clearly separates high-volume/low-price Office Supplies from high-ticket Technology & Furniture!
6. **Product Comparison Table:** Searchable table with `Product_Name`, `Category`, `Sub_Category`, `[Total Orders]`, `[Total Quantity]`, `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`.

---

### Page 3: Regional Analysis
**Goal:** Compare geographic markets across Europe (3 Regions, 15 Countries, 127 States).

**Visuals & Field Mappings:**
1. **Top Slicers:** `Region`, `Country`, `State`, `DateTable[Year]`.
2. **Regional KPI Strip:** `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`, `[Total Orders]` (reacts dynamically when a region/country is selected).
3. **Regional Sales & Profit Comparison (Clustered Column Chart):** X-axis = `Region`, Values = `[Total Sales]` (Navy), `[Total Profit]` (Teal).
4. **European Geographic Map (Filled Map / Map Visual):**
   - Location = `Country` (drill down to `State` and `City`)
   - Bubble Size = `[Total Sales]`, Color Saturation = `[Profit Margin %]` (Diverging: Coral Red → White → Teal)
5. **Country Performance Table:** Columns = `Country`, `Region`, `[Total Orders]`, `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`, `[Average Discount %]`, sorted descending by `[Total Sales]` (highlights France, Germany, UK at the top, and low-margin countries clearly).

---

### Page 4: Business Insights & Discount Diagnostics
**Goal:** Explain *why* margins shifted from 2011 to 2014 and surface actionable management recommendations.

**Visuals & Field Mappings:**
1. **Monthly Growth Chart (Line & Clustered Column Chart):**
   - X-axis = `DateTable[Year-Month]`
   - Column Values = `[Total Sales]`
   - Line Values = `[MoM Sales Growth %]` (or switchable via Field Parameter / Yearly YoY card showing `+32.5%`, `+14.8%`, `+19.8%`)
2. **Sales Distribution (Clustered Column Chart):**
   - X-axis = `cleaned_retail_sales[Sales Bucket]` (`0 - 100`, `101 - 250`, `251 - 500`, `501 - 1,000`, `Above 1,000`)
   - Y-axis = `Count of Order_ID` (line items) — visually shows the right-skewed sales distribution!
3. **Discount Impact Analysis (Clustered Column + Line Chart):**
   - X-axis = `cleaned_retail_sales[Discount Band]` (`0%`, `1% - 20%`, `21% - 40%`, `Above 40%`)
   - Column Values = `[Total Profit]` (conditional fill: Teal if `>= 0`, Coral Red if `< 0`)
   - Line Values = `[Loss Rate %]` (jumps from `0.0%` at 0% discount to `96.9%` above 40% discount!)
4. **Key Business Observations Card (Text Box / Smart Narrative):**
   - **Growth vs. Margin Trade-off:** Annual revenue rose `+82.2%` from 2011 (`414,348`) to 2014 (`755,030`), yet overall margin declined from `13.15%` to `11.30%`.
   - **Primary Profit Leak:** Discounts above `20%` (`1,426` items) generated `-143,852` in net losses; capping discretionary discounts at `20%` is the highest-impact margin lever.
   - **Category Focus:** Office Supplies delivers the highest profit (`124,914`, `15.17%` margin); Furniture requires discount governance (`7.79%` margin, `15.50%` avg discount).
   - **Regional Opportunity:** North (`13.85%` margin) outperforms South (`10.47%` margin) on nearly identical revenue; replicate North's pricing discipline across South & Central markets.

---

## 4. Verification Checklist Before Publishing Power BI Report

When you finish building the `.pbix` in Power BI Desktop (with no slicers active), verify these exact benchmark figures:

| Measure | Expected Exact Value |
| :--- | :---: |
| `Total Sales` | `2,348,361` |
| `Total Profit` | `283,202` |
| `Profit Margin %` | `12.06%` |
| `Total Orders` | `4,117` |
| `Total Quantity` | `30,348` |
| `Average Order Value` | `570.41` |
| `Loss-Making Items` | `1,734` (`21.55%`) |
| `2014 YoY Sales Growth %` | `+19.82%` |
