# Power BI DAX Measures & Data Model Expressions

All DAX expressions below are written specifically for the cleaned EuroMart Stores dataset imported into Power BI Desktop from `data/processed/cleaned_retail_sales.csv`.

> **Table Name Assumption:** When you load `cleaned_retail_sales.csv` into Power BI Desktop, Power BI names the table `cleaned_retail_sales`. If you rename it (e.g., to `SalesData`), replace `cleaned_retail_sales` accordingly.

---

## 1. Dedicated Calendar Table (`DateTable`)

Time-intelligence functions (`PREVIOUSMONTH`, `SAMEPERIODLASTYEAR`, `DATEADD`) require a continuous calendar table marked as a **Date Table**.

In Power BI Desktop, go to **Modeling → New Table** and paste:

```dax
DateTable =
ADDCOLUMNS (
    CALENDAR (
        DATE ( 2011, 1, 1 ),
        DATE ( 2014, 12, 31 )
    ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & FORMAT ( [Date], "Q" ),
    "Month Number", MONTH ( [Date] ),
    "Month Name", FORMAT ( [Date], "MMMM" ),
    "Month Short", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" ),
    "Year-Month Sort", YEAR ( [Date] ) * 100 + MONTH ( [Date] )
)
```

**Model Setup Steps:**
1. Create a **1-to-Many (Single Direction)** relationship: `DateTable[Date]` → `cleaned_retail_sales[Order_Date]`.
2. Right-click `DateTable` → **Mark as date table** → choose `Date`.
3. Select `DateTable[Month Name]` → **Sort by column** → `Month Number`.
4. Select `DateTable[Year-Month]` → **Sort by column** → `Year-Month Sort`.

---

## 2. Helper Calculated Columns (on `cleaned_retail_sales`)

Use **Modeling → New Column** inside `cleaned_retail_sales` to support the Business Insights visuals (Discount Band & Sales Distribution):

### Discount Band
```dax
Discount Band =
SWITCH (
    TRUE (),
    cleaned_retail_sales[Discount] = 0, "0% (No Discount)",
    cleaned_retail_sales[Discount] <= 0.20, "1% - 20%",
    cleaned_retail_sales[Discount] <= 0.40, "21% - 40%",
    "Above 40%"
)
```

### Discount Band Sort Order
```dax
Discount Band Sort =
SWITCH (
    TRUE (),
    cleaned_retail_sales[Discount] = 0, 1,
    cleaned_retail_sales[Discount] <= 0.20, 2,
    cleaned_retail_sales[Discount] <= 0.40, 3,
    4
)
```
*(Sort `Discount Band` by `Discount Band Sort` so columns appear cleanly from 0% to Above 40%.)*

### Sales Bucket (for Sales Distribution Chart)
```dax
Sales Bucket =
SWITCH (
    TRUE (),
    cleaned_retail_sales[Sales] <= 100, "0 - 100",
    cleaned_retail_sales[Sales] <= 250, "101 - 250",
    cleaned_retail_sales[Sales] <= 500, "251 - 500",
    cleaned_retail_sales[Sales] <= 1000, "501 - 1,000",
    "Above 1,000"
)
```

---

## 3. Core Business KPI Measures

Create a dedicated **Measures Table** (`Home → Enter Data → name it "_Measures"`) to keep all KPI measures organized cleanly at the top of the Fields pane.

### Total Sales
Sums total line-item revenue across the active filter context.
```dax
Total Sales =
SUM ( cleaned_retail_sales[Sales] )
```
- **Format:** Currency / Whole Number with thousands separator (`#,##0`)
- **Verified Full-Dataset Value:** `2,348,361`

### Total Orders
Counts distinct customer orders (important because a single `Order_ID` can contain multiple line items).
```dax
Total Orders =
DISTINCTCOUNT ( cleaned_retail_sales[Order_ID] )
```
- **Format:** Whole Number (`#,##0`)
- **Verified Full-Dataset Value:** `4,117`

### Total Quantity
Sums total product units sold.
```dax
Total Quantity =
SUM ( cleaned_retail_sales[Quantity] )
```
- **Format:** Whole Number (`#,##0`)
- **Verified Full-Dataset Value:** `30,348`

### Average Order Value (AOV)
Calculates average revenue generated per distinct order using safe division (`DIVIDE` prevents divide-by-zero errors).
```dax
Average Order Value =
DIVIDE ( [Total Sales], [Total Orders], 0 )
```
- **Format:** Decimal / Currency (`#,##0.00`)
- **Verified Full-Dataset Value:** `570.41`

### Total Profit
Sums net profit (including negative profit from loss-making discounted items).
```dax
Total Profit =
SUM ( cleaned_retail_sales[Profit] )
```
- **Format:** Currency / Whole Number (`#,##0`)
- **Verified Full-Dataset Value:** `283,202`

### Profit Margin %
Measures overall profitability as a percentage of total sales.
```dax
Profit Margin % =
DIVIDE ( [Total Profit], [Total Sales], 0 )
```
- **Format:** Percentage (`0.00%`)
- **Verified Full-Dataset Value:** `12.06%`

---

## 4. Time Intelligence & Growth Measures

### Previous Month Sales
Calculates sales from the immediately preceding calendar month using `DateTable[Date]`.
```dax
Previous Month Sales =
CALCULATE (
    [Total Sales],
    PREVIOUSMONTH ( DateTable[Date] )
)
```

### Month-over-Month (MoM) Growth Amount
```dax
MoM Sales Growth =
IF (
    NOT ISBLANK ( [Previous Month Sales] ),
    [Total Sales] - [Previous Month Sales]
)
```

### Month-over-Month (MoM) Growth %
```dax
MoM Sales Growth % =
DIVIDE (
    [Total Sales] - [Previous Month Sales],
    [Previous Month Sales]
)
```
- **Format:** Percentage (`+0.0%;-0.0%;0.0%`)

### Previous Year Sales
Calculates sales for the same period in the prior calendar year (valid across 2012, 2013, and 2014).
```dax
Previous Year Sales =
CALCULATE (
    [Total Sales],
    SAMEPERIODLASTYEAR ( DateTable[Date] )
)
```

### Year-over-Year (YoY) Growth Amount
```dax
YoY Sales Growth =
IF (
    NOT ISBLANK ( [Previous Year Sales] ),
    [Total Sales] - [Previous Year Sales]
)
```

### Year-over-Year (YoY) Growth %
```dax
YoY Sales Growth % =
DIVIDE (
    [Total Sales] - [Previous Year Sales],
    [Previous Year Sales]
)
```
- **Format:** Percentage (`+0.0%;-0.0%;0.0%`)
- **Verified Annual Benchmarks:** `2012: +32.46%` | `2013: +14.81%` | `2014: +19.82%`

---

## 5. Supporting Analytical & Conditional Formatting Measures

### Average Discount %
```dax
Average Discount % =
AVERAGE ( cleaned_retail_sales[Discount] )
```
- **Format:** Percentage (`0.00%`)
- **Verified Full-Dataset Value:** `11.01%`

### Loss-Making Line Items
```dax
Loss-Making Items =
CALCULATE (
    COUNTROWS ( cleaned_retail_sales ),
    cleaned_retail_sales[Profit] < 0
)
```
- **Verified Full-Dataset Value:** `1,734`

### Loss Rate %
```dax
Loss Rate % =
DIVIDE ( [Loss-Making Items], COUNTROWS ( cleaned_retail_sales ), 0 )
```
- **Format:** Percentage (`0.00%`)
- **Verified Full-Dataset Value:** `21.55%`

### Total Customers
```dax
Total Customers =
DISTINCTCOUNT ( cleaned_retail_sales[Customer_Name] )
```
- **Verified Full-Dataset Value:** `792`

### Profit Margin Color (for Conditional Formatting)
Use this measure inside **Visual → Cell elements / Bars → Font or Fill color → Field value** to highlight profitable items in teal and loss-making items in coral red:
```dax
Profit Status Color =
SWITCH (
    TRUE (),
    [Profit Margin %] < 0, "#D9534F",
    [Profit Margin %] < 0.10, "#E08E0B",
    "#0F9D8A"
)
```
