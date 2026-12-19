"""
pro_analytics.py
----------------
Pro-Level Data Analytics & Engineering Engines (pure NumPy, Pandas, SQLite):
  1. Pareto / ABC Product Classification (80/20 Inventory & Revenue Rule)
  2. Cohort Retention Matrix & Customer Lifetime Value (CLV)
  3. Period-over-Period YoY KPI Delta Calculator
  4. Offline "Ask Your Data" Natural-Language to Read-Only SQL Engine
  5. Automated Data Quality Scorecard (0-100 Health Grade)
"""

import re
import numpy as np
import pandas as pd


# =====================================================================
# 1. PARETO / ABC PRODUCT CLASSIFICATION (80 / 15 / 5 RULE)
# =====================================================================

def compute_abc_pareto(df: pd.DataFrame) -> dict:
    """
    Classify products into ABC tiers by cumulative revenue share:
      - Class A: Top products driving up to 80% of revenue (Vital Few)
      - Class B: Next tier driving 80% - 95% of revenue
      - Class C: Remaining long-tail products (> 95% cumulative revenue)
    """
    if df.empty or "Product_Name" not in df.columns:
        return {"available": False, "classes": [], "curve": [], "class_a_top": []}

    has_profit = "Profit" in df.columns
    agg_spec = {
        "Total_Revenue": ("Sales", "sum"),
        "Total_Quantity": ("Quantity", "sum"),
        "Category": ("Category", "first"),
    }
    if has_profit:
        agg_spec["Total_Profit"] = ("Profit", "sum")

    prod = (
        df.groupby("Product_Name", as_index=False)
        .agg(**agg_spec)
        .sort_values("Total_Revenue", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = float(prod["Total_Revenue"].sum()) or 1.0
    total_prods = len(prod)

    prod["Cum_Revenue"] = prod["Total_Revenue"].cumsum()
    prod["Cum_Revenue_Pct"] = (prod["Cum_Revenue"] / total_rev) * 100.0
    # Use previous cumulative share so the product crossing 80% stays in Class A
    prev_cum = prod["Cum_Revenue_Pct"].shift(1, fill_value=0.0)
    prod["ABC_Class"] = np.where(
        prev_cum < 80.0, "Class A",
        np.where(prev_cum < 95.0, "Class B", "Class C")
    )

    class_rows = []
    for cls, desc in [
        ("Class A", "Top revenue drivers (~80% of sales) — prioritize stock & margin protection"),
        ("Class B", "Steady mid-tier performers (~15% of sales) — optimize pricing & promotions"),
        ("Class C", "Long-tail items (~5% of sales) — simplify SKUs or bundle to clear inventory"),
    ]:
        sub = prod[prod["ABC_Class"] == cls]
        rev = float(sub["Total_Revenue"].sum())
        cnt = int(len(sub))
        row = {
            "ABC_Class": cls,
            "Product_Count": cnt,
            "Product_Share_Pct": round((cnt / total_prods) * 100.0, 2) if total_prods else 0.0,
            "Total_Revenue": round(rev, 2),
            "Revenue_Share_Pct": round((rev / total_rev) * 100.0, 2),
            "Avg_Rev_Per_Product": round(rev / cnt, 2) if cnt else 0.0,
            "Strategy": desc,
        }
        if has_profit:
            prof = float(sub["Total_Profit"].sum())
            row["Total_Profit"] = round(prof, 2)
            row["Profit_Margin_Pct"] = round((prof / rev) * 100.0, 2) if rev else 0.0
        class_rows.append(row)

    # Build a clean 21-point Pareto curve (0%, 5%, 10%, ..., 100% of products)
    curve = [{"product_pct": 0.0, "cum_revenue_pct": 0.0}]
    for pct in range(5, 101, 5):
        idx = min(total_prods - 1, max(0, int(np.ceil(total_prods * pct / 100.0)) - 1))
        curve.append({
            "product_pct": float(pct),
            "cum_revenue_pct": round(float(prod.loc[idx, "Cum_Revenue_Pct"]), 2),
        })

    # Exact % of products generating 80% of revenue
    class_a_row = class_rows[0]
    return {
        "available": True,
        "total_products": total_prods,
        "pareto_headline": f"{class_a_row['Product_Share_Pct']:.1f}% of products ({class_a_row['Product_Count']:,} SKUs) generate {class_a_row['Revenue_Share_Pct']:.1f}% of total revenue.",
        "classes": class_rows,
        "curve": curve,
    }


# =====================================================================
# 2. COHORT RETENTION MATRIX & CUSTOMER LIFETIME VALUE (CLV)
# =====================================================================

def compute_cohort_and_clv(df: pd.DataFrame) -> dict:
    """
    Build Yearly Cohort Retention Matrix (or Quarterly if dataset spans 1 year)
    and Customer Lifetime Value (CLV) metrics by Customer Segment.
    """
    if df.empty or df["Customer_Name"].nunique() < 3:
        return {"available": False, "period_unit": "Year", "periods": [], "cohorts": [], "clv_by_segment": [], "overall_clv": {}}

    work = df[["Customer_Name", "Order_Date", "Order_ID", "Sales", "Segment"] + (["Profit"] if "Profit" in df.columns else [])].copy()
    has_profit = "Profit" in work.columns
    distinct_years = sorted(work["Order_Date"].dt.year.unique())

    if len(distinct_years) >= 2:
        period_unit = "Year"
        work["Order_Period"] = work["Order_Date"].dt.year
        first_p = work.groupby("Customer_Name")["Order_Period"].transform("min")
        work["Cohort"] = first_p.astype(str)
        work["Period_Index"] = (work["Order_Period"] - first_p).astype(int)
    else:
        period_unit = "Quarter"
        q_num = work["Order_Date"].dt.year * 4 + work["Order_Date"].dt.quarter
        work["Order_Period"] = q_num
        first_p = work.groupby("Customer_Name")["Order_Period"].transform("min")
        work["Cohort"] = work["Order_Date"].dt.year.astype(str) + "-Q" + work["Order_Date"].dt.quarter.astype(str)
        # Ensure cohort label is first-order quarter
        first_label = work.sort_values("Order_Date").groupby("Customer_Name")["Cohort"].transform("first")
        work["Cohort"] = first_label
        work["Period_Index"] = (work["Order_Period"] - first_p).astype(int)

    cohort_counts = work.groupby(["Cohort", "Period_Index"])["Customer_Name"].nunique().unstack(fill_value=0)
    cohort_counts = cohort_counts.sort_index()
    max_p = min(6, int(cohort_counts.columns.max())) if not cohort_counts.empty else 0
    periods = list(range(0, max_p + 1))

    cohorts_out = []
    for cohort_label, row in cohort_counts.iterrows():
        size = int(row.get(0, 0))
        if size == 0:
            continue
        retention = {}
        for p in periods:
            val = int(row.get(p, 0))
            # Check if this future period actually exists in dataset bounds
            if period_unit == "Year" and (int(cohort_label) + p) > max(distinct_years):
                retention[f"P{p}"] = None
            else:
                retention[f"P{p}"] = round((val / size) * 100.0, 1)
        cohorts_out.append({
            "Cohort": str(cohort_label),
            "Cohort_Size": size,
            "Retention": retention,
        })

    # Customer Lifetime Value (Historical CLV + Annualized Value)
    cust_agg = {
        "Orders": ("Order_ID", "nunique"),
        "Revenue": ("Sales", "sum"),
        "First_Date": ("Order_Date", "min"),
        "Last_Date": ("Order_Date", "max"),
        "Segment": ("Segment", "first"),
    }
    if has_profit:
        cust_agg["Profit"] = ("Profit", "sum")

    cust = work.groupby("Customer_Name", as_index=False).agg(**cust_agg)
    cust["Lifespan_Years"] = np.maximum(0.25, (cust["Last_Date"] - cust["First_Date"]).dt.days / 365.25)
    cust["AOV"] = cust["Revenue"] / cust["Orders"]

    clv_segments = []
    for seg, grp in cust.groupby("Segment"):
        row = {
            "Segment": str(seg),
            "Customers": int(len(grp)),
            "Avg_Orders": round(float(grp["Orders"].mean()), 2),
            "Avg_Order_Value": round(float(grp["AOV"].mean()), 2),
            "Avg_Lifespan_Yrs": round(float(grp["Lifespan_Years"].mean()), 2),
            "Historical_CLV": round(float(grp["Revenue"].mean()), 2),
            "Profit_CLV": round(float(grp["Profit"].mean()), 2) if has_profit else None,
        }
        clv_segments.append(row)
    clv_segments.sort(key=lambda r: r["Historical_CLV"], reverse=True)

    overall_clv = {
        "historical_clv": round(float(cust["Revenue"].mean()), 2),
        "profit_clv": round(float(cust["Profit"].mean()), 2) if has_profit else None,
        "avg_lifespan_yrs": round(float(cust["Lifespan_Years"].mean()), 2),
        "avg_orders": round(float(cust["Orders"].mean()), 2),
    }

    return {
        "available": True,
        "period_unit": period_unit,
        "periods": [f"{period_unit} +{p}" if p > 0 else f"{period_unit} 0" for p in periods],
        "period_keys": [f"P{p}" for p in periods],
        "cohorts": cohorts_out,
        "clv_by_segment": clv_segments,
        "overall_clv": overall_clv,
    }


# =====================================================================
# 3. PERIOD-OVER-PERIOD YoY KPI DELTAS
# =====================================================================

def compute_yoy_deltas(full_df: pd.DataFrame, params: dict) -> dict:
    """
    Compute exact Year-over-Year delta badges for Executive KPI cards.
    - If a specific year (e.g., 2014) is selected, compares that year vs (year - 1).
    - If 'ALL' years is selected, compares the latest year vs the prior year (e.g., 2014 vs 2013).
    """
    df = full_df.copy()
    region = params.get("region", ["ALL"])[0]
    category = params.get("category", ["ALL"])[0]
    segment = params.get("segment", ["ALL"])[0]
    year_param = params.get("year", ["ALL"])[0]

    if region and region != "ALL":
        df = df[df["Region"] == region]
    if category and category != "ALL":
        df = df[df["Category"] == category]
    if segment and segment != "ALL":
        df = df[df["Segment"] == segment]

    years = sorted(int(y) for y in df["Order_Year"].dropna().unique())
    if len(years) < 2:
        return {"available": False, "label": ""}

    curr_year = int(year_param) if (year_param and year_param != "ALL") else years[-1]
    prev_year = curr_year - 1
    if curr_year not in years or prev_year not in years:
        return {"available": False, "label": f"No prior year ({prev_year}) data"}

    c_df = df[df["Order_Year"] == curr_year]
    p_df = df[df["Order_Year"] == prev_year]
    if c_df.empty or p_df.empty:
        return {"available": False, "label": ""}

    def pct_change(curr: float, prev: float) -> float | None:
        if prev == 0:
            return None
        return round(((curr - prev) / abs(prev)) * 100.0, 2)

    c_rev, p_rev = float(c_df["Sales"].sum()), float(p_df["Sales"].sum())
    c_ord, p_ord = int(c_df["Order_ID"].nunique()), int(p_df["Order_ID"].nunique())
    c_qty, p_qty = int(c_df["Quantity"].sum()), int(p_df["Quantity"].sum())
    c_aov = c_rev / c_ord if c_ord else 0.0
    p_aov = p_rev / p_ord if p_ord else 0.0

    deltas = {
        "available": True,
        "label": f"{curr_year} vs {prev_year}",
        "revenue_pct": pct_change(c_rev, p_rev),
        "orders_pct": pct_change(c_ord, p_ord),
        "quantity_pct": pct_change(c_qty, p_qty),
        "aov_pct": pct_change(c_aov, p_aov),
        "profit_pct": None,
        "margin_pp": None,
    }

    if "Profit" in df.columns:
        c_prof, p_prof = float(c_df["Profit"].sum()), float(p_df["Profit"].sum())
        c_m = (c_prof / c_rev) * 100.0 if c_rev else 0.0
        p_m = (p_prof / p_rev) * 100.0 if p_rev else 0.0
        deltas["profit_pct"] = pct_change(c_prof, p_prof)
        deltas["margin_pp"] = round(c_m - p_m, 2)

    return deltas


# =====================================================================
# 4. DATA QUALITY SCORECARD (0 - 100 HEALTH GRADE)
# =====================================================================

def compute_data_quality_scorecard(df: pd.DataFrame) -> dict:
    """
    Evaluate dataset health across 4 engineering pillars (25 points each = 100):
      1. Completeness (non-null cell ratio)
      2. Uniqueness (non-duplicate row ratio)
      3. Validity (positive Sales & Quantity, valid dates, valid Discount bounds)
      4. Schema Richness (availability of key analytical dimensions & financials)
    """
    if df.empty:
        return {"score": 0, "grade": "F", "pillars": [], "columns_audit": []}

    total_cells = df.shape[0] * df.shape[1]
    non_null_ratio = 1.0 - (int(df.isna().sum().sum()) / total_cells) if total_cells else 0.0
    completeness_pts = round(non_null_ratio * 25.0, 2)

    dup_ratio = 1.0 - (int(df.duplicated().sum()) / len(df))
    uniqueness_pts = round(dup_ratio * 25.0, 2)

    valid_mask = (df["Sales"] > 0) & (df["Quantity"] > 0) & df["Order_Date"].notna()
    if "Discount" in df.columns:
        valid_mask &= (df["Discount"] >= 0) & (df["Discount"] <= 1)
    validity_ratio = float(valid_mask.mean())
    validity_pts = round(validity_ratio * 25.0, 2)

    ideal_cols = [
        "Order_ID", "Order_Date", "Customer_Name", "Country", "Region",
        "Segment", "Category", "Sub_Category", "Product_Name", "Sales",
        "Quantity", "Profit", "Discount",
    ]
    present_meaningful = 0
    for c in ideal_cols:
        if c in df.columns:
            # Don't count placeholder-only columns as full richness
            uniq = set(df[c].dropna().astype(str).unique())
            if uniq - {"Not Specified", "General", "Unknown Customer", "Unnamed Product", "All Regions"}:
                present_meaningful += 1
    richness_pts = round((present_meaningful / len(ideal_cols)) * 25.0, 2)

    total_score = round(completeness_pts + uniqueness_pts + validity_pts + richness_pts, 1)
    grade = (
        "A+" if total_score >= 97 else
        "A" if total_score >= 90 else
        "B" if total_score >= 80 else
        "C" if total_score >= 70 else "D"
    )

    pillars = [
        {"name": "Completeness", "score": completeness_pts, "max": 25, "detail": f"{non_null_ratio * 100:.2f}% cells populated"},
        {"name": "Uniqueness", "score": uniqueness_pts, "max": 25, "detail": f"{dup_ratio * 100:.2f}% unique records"},
        {"name": "Validity", "score": validity_pts, "max": 25, "detail": f"{validity_ratio * 100:.2f}% pass range & type rules"},
        {"name": "Schema Richness", "score": richness_pts, "max": 25, "detail": f"{present_meaningful}/{len(ideal_cols)} analytical fields active"},
    ]

    col_audit = []
    for col in df.columns[:17]:
        col_audit.append({
            "column": col,
            "dtype": str(df[col].dtype),
            "nulls": int(df[col].isna().sum()),
            "unique": int(df[col].nunique()),
        })

    return {
        "score": total_score,
        "grade": grade,
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "pillars": pillars,
        "columns_audit": col_audit,
    }


# =====================================================================
# 5. OFFLINE "ASK YOUR DATA" NATURAL-LANGUAGE TO SQL ENGINE
# =====================================================================

def translate_question_to_sql(question: str) -> tuple[str, str]:
    """
    Translate common retail analytics questions in plain English into safe,
    read-only SQLite queries against our 3NF schema (orders, order_items,
    products, locations, customers). Returns (sql_query, explanation).
    """
    q = str(question or "").strip()
    ql = q.lower()
    if not ql:
        raise ValueError("Please type a question (e.g., 'top 5 countries by profit').")

    # Extract optional LIMIT N (e.g., "top 5", "bottom 10")
    m_limit = re.search(r"\b(?:top|bottom|worst|best|highest|lowest)\s+(\d{1,2})\b", ql)
    limit_n = int(m_limit.group(1)) if m_limit else 10
    limit_n = max(1, min(50, limit_n))

    # Extract optional year filter (e.g., 2011..2029)
    m_year = re.search(r"\b(20[0-2]\d)\b", ql)
    year_filter = m_year.group(1) if m_year else None
    where_clause = f"WHERE strftime('%Y', o.order_date) = '{year_filter}'" if year_filter else ""
    year_note = f" in {year_filter}" if year_filter else ""

    # Determine sort direction (ascending for worst/loss/lowest/bottom)
    is_bottom = any(w in ql for w in ["worst", "loss", "losing", "lowest", "bottom", "unprofitable", "negative"])
    sort_dir = "ASC" if is_bottom else "DESC"

    # Determine ranking metric
    if "margin" in ql:
        order_metric = "profit_margin_pct"
        metric_label = "profit margin"
    elif "discount" in ql:
        order_metric = "avg_discount_pct"
        metric_label = "average discount"
    elif any(w in ql for w in ["profit", "loss", "losing", "unprofitable"]):
        order_metric = "total_profit"
        metric_label = "total profit"
    elif any(w in ql for w in ["order", "aov"]):
        order_metric = "avg_order_value" if "aov" in ql or "average order" in ql else "total_orders"
        metric_label = "average order value" if order_metric == "avg_order_value" else "order count"
    elif any(w in ql for w in ["quantity", "units", "volume"]):
        order_metric = "total_quantity"
        metric_label = "quantity sold"
    else:
        order_metric = "total_revenue"
        metric_label = "total revenue"

    # Match target dimension
    if any(w in ql for w in ["country", "countries"]):
        sql = f"""SELECT
    l.country,
    l.region,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(AVG(oi.discount) * 100.0, 2) AS avg_discount_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN locations l ON o.location_id = l.location_id
{where_clause}
GROUP BY l.country, l.region
ORDER BY {order_metric} {sort_dir}
LIMIT {limit_n};"""
        return sql, f"{'Lowest' if is_bottom else 'Top'} {limit_n} countries ranked by {metric_label}{year_note}."

    if any(w in ql for w in ["sub-categor", "subcategor", "sub categor"]):
        sql = f"""SELECT
    p.category,
    p.sub_category,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(AVG(oi.discount) * 100.0, 2) AS avg_discount_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN products p ON oi.product_id = p.product_id
{where_clause}
GROUP BY p.category, p.sub_category
ORDER BY {order_metric} {sort_dir}
LIMIT {limit_n};"""
        return sql, f"{'Lowest' if is_bottom else 'Top'} {limit_n} sub-categories ranked by {metric_label}{year_note}."

    if any(w in ql for w in ["categor"]):
        sql = f"""SELECT
    p.category,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(AVG(oi.discount) * 100.0, 2) AS avg_discount_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN products p ON oi.product_id = p.product_id
{where_clause}
GROUP BY p.category
ORDER BY {order_metric} {sort_dir};"""
        return sql, f"Category performance ranked by {metric_label}{year_note}."

    if any(w in ql for w in ["region", "zone"]):
        sql = f"""SELECT
    l.region,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(AVG(oi.discount) * 100.0, 2) AS avg_discount_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN locations l ON o.location_id = l.location_id
{where_clause}
GROUP BY l.region
ORDER BY {order_metric} {sort_dir};"""
        return sql, f"Regional performance ranked by {metric_label}{year_note}."

    if any(w in ql for w in ["customer", "buyer", "client"]):
        sql = f"""SELECT
    c.customer_name,
    c.segment,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND(SUM(oi.sales) * 1.0 / COUNT(DISTINCT o.order_id), 2) AS avg_order_value
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
{where_clause}
GROUP BY c.customer_id, c.customer_name, c.segment
ORDER BY {order_metric} {sort_dir}
LIMIT {limit_n};"""
        return sql, f"{'Lowest' if is_bottom else 'Top'} {limit_n} customers ranked by {metric_label}{year_note}."

    if any(w in ql for w in ["segment", "aov", "average order"]):
        sql = f"""WITH ot AS (
    SELECT o.order_id, c.segment, SUM(oi.sales) AS rev, SUM(oi.profit) AS prof, SUM(oi.quantity) AS qty
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    {where_clause}
    GROUP BY o.order_id, c.segment
)
SELECT
    segment,
    COUNT(order_id) AS total_orders,
    SUM(qty) AS total_quantity,
    ROUND(SUM(rev), 2) AS total_revenue,
    ROUND(SUM(prof), 2) AS total_profit,
    ROUND(AVG(rev), 2) AS avg_order_value
FROM ot
GROUP BY segment
ORDER BY {order_metric if order_metric in ('total_revenue','total_profit','total_orders','total_quantity','avg_order_value') else 'total_revenue'} {sort_dir};"""
        return sql, f"Customer segment summary ranked by {metric_label}{year_note}."

    if any(w in ql for w in ["month", "monthly", "trend"]):
        sql = f"""SELECT
    strftime('%Y-%m', o.order_date) AS year_month,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
{where_clause}
GROUP BY strftime('%Y-%m', o.order_date)
ORDER BY year_month ASC;"""
        return sql, f"Monthly sales and profit trend{year_note}."

    if any(w in ql for w in ["year", "yearly", "annual"]):
        sql = """SELECT
    strftime('%Y', o.order_date) AS order_year,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY strftime('%Y', o.order_date)
ORDER BY order_year ASC;"""
        return sql, "Yearly sales, profit, and margin progression."

    if any(w in ql for w in ["ship", "delivery", "mode"]):
        sql = f"""SELECT
    o.ship_mode,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
{where_clause}
GROUP BY o.ship_mode
ORDER BY total_revenue DESC;"""
        return sql, f"Performance by shipping mode{year_note}."

    # Default: Product ranking
    sql = f"""SELECT
    p.product_name,
    p.category,
    p.sub_category,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    SUM(oi.quantity) AS total_quantity,
    ROUND(SUM(oi.sales), 2) AS total_revenue,
    ROUND(SUM(oi.profit), 2) AS total_profit,
    ROUND((SUM(oi.profit) * 100.0) / SUM(oi.sales), 2) AS profit_margin_pct,
    ROUND(AVG(oi.discount) * 100.0, 2) AS avg_discount_pct
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN products p ON oi.product_id = p.product_id
{where_clause}
GROUP BY p.product_id, p.product_name, p.category, p.sub_category
ORDER BY {order_metric if order_metric != 'avg_order_value' else 'total_revenue'} {sort_dir}
LIMIT {limit_n};"""
    return sql, f"{'Lowest' if is_bottom else 'Top'} {limit_n} products ranked by {metric_label}{year_note}."
