"""
advanced_analytics.py
---------------------
Advanced Data Analytics engines for Retail Sales Insights & Business Performance
Dashboard (pure NumPy, Pandas, and OpenPyXL — zero unnecessary dependencies):

1. What-If Discount Simulator ("Profit Recovery Calculator")
2. Monthly Sales Forecasting (Seasonal Linear Trend + 95% Prediction Interval)
3. RFM Customer Segmentation (Recency, Frequency, Monetary scoring)
4. Market Basket / Frequently Bought Together Analysis (Support, Confidence, Lift)
5. Automated Anomaly Detection (Monthly Z-Score + Multi-Metric Transaction Outliers)
6. Styled Multi-Sheet Executive Excel Report Generator
"""

from collections import Counter
from itertools import combinations
import io
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

try:
    from src.analysis import (
        compute_overall_kpis,
        compute_statistical_summary,
        discount_impact_analysis,
        monthly_revenue_trend,
        revenue_by_category,
        revenue_by_country,
        revenue_by_region,
        top_n_products,
    )
except ImportError:
    from analysis import (
        compute_overall_kpis,
        compute_statistical_summary,
        discount_impact_analysis,
        monthly_revenue_trend,
        revenue_by_category,
        revenue_by_country,
        revenue_by_region,
        top_n_products,
    )


# =====================================================================
# 1. WHAT-IF DISCOUNT SIMULATOR ("PROFIT RECOVERY CALCULATOR")
# =====================================================================

def simulate_discount_cap(df: pd.DataFrame, max_discount_pct: float = 20.0) -> dict:
    """
    Simulate capping line-item discounts at `max_discount_pct` (0 to 80%).
    For every row where Discount > cap:
      list_price = Sales / (1 - Discount)
      cost       = Sales - Profit
      new_sales  = list_price * (1 - cap)
      new_profit = new_sales - cost
    """
    if "Discount" not in df.columns or "Profit" not in df.columns or df.empty:
        return {"available": False, "reason": "Requires both Discount and Profit columns."}

    cap = max(0.0, min(0.80, float(max_discount_pct) / 100.0))
    sales = df["Sales"].to_numpy(dtype=float)
    profit = df["Profit"].to_numpy(dtype=float)
    disc = np.clip(df["Discount"].to_numpy(dtype=float), 0.0, 0.95)

    affected = disc > cap
    list_price = sales / np.where(disc < 0.99, 1.0 - disc, 0.01)
    implied_cost = sales - profit

    sim_sales = np.where(affected, list_price * (1.0 - cap), sales)
    sim_profit = np.where(affected, sim_sales - implied_cost, profit)

    curr_rev = float(sales.sum())
    curr_prof = float(profit.sum())
    proj_rev = float(sim_sales.sum())
    proj_prof = float(sim_profit.sum())

    curr_loss_items = int((profit < 0).sum())
    proj_loss_items = int((sim_profit < 0).sum())

    return {
        "available": True,
        "cap_pct": round(cap * 100.0, 1),
        "affected_items": int(affected.sum()),
        "affected_pct": round((int(affected.sum()) / len(df)) * 100.0, 2),
        "current_revenue": round(curr_rev, 2),
        "projected_revenue": round(proj_rev, 2),
        "revenue_lift": round(proj_rev - curr_rev, 2),
        "current_profit": round(curr_prof, 2),
        "projected_profit": round(proj_prof, 2),
        "profit_recovered": round(proj_prof - curr_prof, 2),
        "current_margin_pct": round((curr_prof / curr_rev) * 100.0, 2) if curr_rev else 0.0,
        "projected_margin_pct": round((proj_prof / proj_rev) * 100.0, 2) if proj_rev else 0.0,
        "current_loss_items": curr_loss_items,
        "projected_loss_items": proj_loss_items,
        "losses_eliminated": curr_loss_items - proj_loss_items,
    }


# =====================================================================
# 2. SALES FORECASTING (SEASONAL LINEAR TREND + 95% PREDICTION BAND)
# =====================================================================

def forecast_monthly_sales(df: pd.DataFrame, horizon: int = 6) -> dict:
    """
    Forecast future monthly revenue for `horizon` months using:
      1. OLS linear trend (y_trend = slope * t + intercept)
      2. Multiplicative month-of-year seasonal index (when >= 12 months exist)
      3. Residual standard deviation for 95% confidence interval (+/- 1.96 * sigma)
    """
    horizon = max(1, min(24, int(horizon)))
    monthly = monthly_revenue_trend(df)
    n = len(monthly)
    if n < 3:
        return {"available": False, "reason": "Need at least 3 months of history to forecast.", "forecast": []}

    t = np.arange(n, dtype=float)
    y = monthly["Total_Revenue"].to_numpy(dtype=float)

    slope, intercept = np.polyfit(t, y, 1)
    trend_in = np.maximum(1.0, slope * t + intercept)

    # Seasonal factors per calendar month (1..12) when at least 12 months are available
    month_nums = pd.to_datetime(monthly["Order_Year_Month"] + "-01").dt.month.to_numpy()
    seasonal_map = {m: 1.0 for m in range(1, 13)}
    if n >= 12:
        ratios = y / trend_in
        for m in range(1, 13):
            vals = ratios[month_nums == m]
            if len(vals) > 0:
                seasonal_map[m] = float(np.mean(vals))
        mean_factor = np.mean(list(seasonal_map.values())) or 1.0
        seasonal_map = {m: f / mean_factor for m, f in seasonal_map.items()}

    fitted = np.array([trend_in[i] * seasonal_map[month_nums[i]] for i in range(n)])
    residuals = y - fitted
    rmse = float(np.sqrt(np.mean(residuals ** 2)))
    mape = float(np.mean(np.abs(residuals / np.where(y > 0, y, 1.0))) * 100.0)

    last_period = pd.Period(monthly["Order_Year_Month"].iloc[-1], freq="M")
    forecast_rows = []
    for step in range(1, horizon + 1):
        fut_t = float(n - 1 + step)
        fut_period = last_period + step
        cal_month = fut_period.month
        base_pred = max(0.0, (slope * fut_t + intercept) * seasonal_map[cal_month])
        # Prediction interval widens modestly with horizon
        band = 1.96 * rmse * np.sqrt(1.0 + step / max(n, 6))
        forecast_rows.append({
            "Order_Year_Month": str(fut_period),
            "Forecast_Revenue": round(float(base_pred), 2),
            "Lower_95": round(float(max(0.0, base_pred - band)), 2),
            "Upper_95": round(float(base_pred + band), 2),
            "Seasonal_Index": round(float(seasonal_map[cal_month]), 3),
        })

    return {
        "available": True,
        "horizon": horizon,
        "monthly_trend_slope": round(float(slope), 2),
        "rmse": round(rmse, 2),
        "mape_pct": round(mape, 2),
        "total_forecast_revenue": round(sum(r["Forecast_Revenue"] for r in forecast_rows), 2),
        "forecast": forecast_rows,
    }


# =====================================================================
# 3. RFM CUSTOMER SEGMENTATION
# =====================================================================

def _score_quintile(series: pd.Series, reverse: bool = False) -> pd.Series:
    """Rank-based 1-5 quintile scoring resilient to duplicate values and small datasets."""
    pct_rank = series.rank(method="first", pct=True)
    scores = np.ceil(pct_rank * 5).astype(int).clip(1, 5)
    return (6 - scores) if reverse else scores


def _assign_rfm_segment(row) -> str:
    r, f, m = int(row["R_Score"]), int(row["F_Score"]), int(row["M_Score"])
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if f >= 4 and r >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 3:
        return "Potential Loyalists"
    if r == 3 and m >= 3:
        return "Need Attention"
    if r <= 2 and (f >= 3 or m >= 3):
        return "At Risk"
    return "Hibernating"


RFM_ACTIONS = {
    "Champions": "Reward with VIP perks, early access, and referral incentives.",
    "Loyal Customers": "Cross-sell high-margin Appliances & Technology bundles.",
    "Potential Loyalists": "Convert with targeted second-purchase offers & loyalty tiers.",
    "Need Attention": "Send personalized re-engagement campaigns before churn.",
    "At Risk": "Urgent win-back outreach; offer shipping perks instead of heavy discounts.",
    "Hibernating": "Low-cost automated email reactivation or seasonal clearance.",
}


def compute_rfm_segmentation(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute Recency, Frequency, Monetary (RFM) customer table and segment summary.
    Returns (segment_summary_df, customer_rfm_df).
    """
    if df.empty or df["Customer_Name"].nunique() < 3:
        return pd.DataFrame(), pd.DataFrame()

    ref_date = df["Order_Date"].max() + pd.Timedelta(days=1)
    has_profit = "Profit" in df.columns

    agg_spec = {
        "Last_Order_Date": ("Order_Date", "max"),
        "Frequency": ("Order_ID", "nunique"),
        "Monetary": ("Sales", "sum"),
        "Segment_Type": ("Segment", "first"),
    }
    if has_profit:
        agg_spec["Total_Profit"] = ("Profit", "sum")

    rfm = df.groupby("Customer_Name", as_index=False).agg(**agg_spec)
    rfm["Recency_Days"] = (ref_date - rfm["Last_Order_Date"]).dt.days.astype(int)
    rfm["R_Score"] = _score_quintile(rfm["Recency_Days"], reverse=True)
    rfm["F_Score"] = _score_quintile(rfm["Frequency"], reverse=False)
    rfm["M_Score"] = _score_quintile(rfm["Monetary"], reverse=False)
    rfm["RFM_Score"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]
    rfm["RFM_Segment"] = rfm.apply(_assign_rfm_segment, axis=1)
    rfm["Monetary"] = rfm["Monetary"].round(2)
    rfm["Last_Order_Date"] = rfm["Last_Order_Date"].dt.strftime("%Y-%m-%d")
    if has_profit:
        rfm["Total_Profit"] = rfm["Total_Profit"].round(2)

    rfm = rfm.sort_values(["Monetary", "RFM_Score"], ascending=False).reset_index(drop=True)

    seg_agg = {
        "Customers": ("Customer_Name", "count"),
        "Total_Revenue": ("Monetary", "sum"),
        "Avg_Monetary": ("Monetary", "mean"),
        "Avg_Frequency": ("Frequency", "mean"),
        "Avg_Recency_Days": ("Recency_Days", "mean"),
    }
    if has_profit:
        seg_agg["Total_Profit"] = ("Total_Profit", "sum")

    summary = rfm.groupby("RFM_Segment", as_index=False).agg(**seg_agg)
    total_rev = summary["Total_Revenue"].sum() or 1.0
    total_cust = summary["Customers"].sum() or 1
    summary["Customer_Share_Pct"] = ((summary["Customers"] / total_cust) * 100.0).round(2)
    summary["Revenue_Share_Pct"] = ((summary["Total_Revenue"] / total_rev) * 100.0).round(2)
    summary["Total_Revenue"] = summary["Total_Revenue"].round(2)
    summary["Avg_Monetary"] = summary["Avg_Monetary"].round(2)
    summary["Avg_Frequency"] = summary["Avg_Frequency"].round(2)
    summary["Avg_Recency_Days"] = summary["Avg_Recency_Days"].round(1)
    if has_profit:
        summary["Total_Profit"] = summary["Total_Profit"].round(2)
    summary["Recommended_Action"] = summary["RFM_Segment"].map(RFM_ACTIONS)
    summary = summary.sort_values("Total_Revenue", ascending=False).reset_index(drop=True)

    return summary, rfm


# =====================================================================
# 4. MARKET BASKET / FREQUENTLY BOUGHT TOGETHER ANALYSIS
# =====================================================================

def compute_market_basket(df: pd.DataFrame, item_col: str = "Sub_Category", top_n: int = 12) -> pd.DataFrame:
    """
    Discover frequently co-purchased pairs inside multi-item orders (same Order_ID).
    Computes Co-Orders, Support (%), Confidence A->B (%), and Lift.
    """
    if df.empty or item_col not in df.columns:
        return pd.DataFrame()

    baskets = df.groupby("Order_ID")[item_col].apply(lambda s: sorted(set(s.dropna().astype(str))))
    total_orders = len(baskets)
    if total_orders == 0:
        return pd.DataFrame()

    item_counts: Counter = Counter()
    pair_counts: Counter = Counter()

    for items in baskets:
        for it in items:
            item_counts[it] += 1
        if len(items) >= 2:
            for a, b in combinations(items, 2):
                pair_counts[(a, b)] += 1

    if not pair_counts:
        return pd.DataFrame()

    rows = []
    for (a, b), co_orders in pair_counts.items():
        if co_orders < 2 and total_orders >= 50:
            continue
        support = co_orders / total_orders
        p_a = item_counts[a] / total_orders
        p_b = item_counts[b] / total_orders
        conf_a_to_b = co_orders / item_counts[a]
        conf_b_to_a = co_orders / item_counts[b]
        lift = support / (p_a * p_b) if (p_a * p_b) > 0 else 0.0

        rows.append({
            "Item_A": a,
            "Item_B": b,
            "Co_Orders": int(co_orders),
            "Support_Pct": round(support * 100.0, 2),
            "Confidence_A_to_B_Pct": round(conf_a_to_b * 100.0, 2),
            "Confidence_B_to_A_Pct": round(conf_b_to_a * 100.0, 2),
            "Lift": round(lift, 2),
        })

    if not rows:
        return pd.DataFrame()

    basket_df = pd.DataFrame(rows)
    basket_df = basket_df.sort_values(["Co_Orders", "Lift"], ascending=[False, False]).head(top_n).reset_index(drop=True)
    return basket_df


# =====================================================================
# 5. AUTOMATED ANOMALY DETECTION (MONTHLY + TRANSACTION LEVEL)
# =====================================================================

def detect_anomalies(df: pd.DataFrame, top_n: int = 20) -> dict:
    """
    Detect:
      A. Monthly revenue anomalies (|Z-score| >= 1.65)
      B. High-risk transaction anomalies using combined Sales/Profit/Discount Z-scores
         with human-readable reason tags.
    """
    if df.empty:
        return {"monthly_anomalies": [], "transaction_anomalies": [], "total_flagged": 0}

    # A. Monthly Anomalies
    monthly = monthly_revenue_trend(df)
    monthly_anomalies = []
    if len(monthly) >= 6:
        rev = monthly["Total_Revenue"].to_numpy(dtype=float)
        mu, sd = float(np.mean(rev)), float(np.std(rev, ddof=1)) or 1.0
        z_scores = (rev - mu) / sd
        for idx, z in enumerate(z_scores):
            if abs(z) >= 1.65:
                row = monthly.iloc[idx]
                direction = "Revenue Spike" if z > 0 else "Revenue Drop"
                monthly_anomalies.append({
                    "Order_Year_Month": row["Order_Year_Month"],
                    "Total_Revenue": round(float(row["Total_Revenue"]), 2),
                    "Z_Score": round(float(z), 2),
                    "Type": direction,
                    "Explanation": f"{direction}: {row['Total_Revenue']:,.0f} vs monthly avg {mu:,.0f} ({z:+.2f}σ)",
                })
        monthly_anomalies.sort(key=lambda r: abs(r["Z_Score"]), reverse=True)

    # B. Transaction-Level Anomalies
    work = df.copy()
    has_profit = "Profit" in work.columns
    has_discount = "Discount" in work.columns

    s_mu, s_sd = float(work["Sales"].mean()), float(work["Sales"].std(ddof=1)) or 1.0
    work["Sales_Z"] = (work["Sales"] - s_mu) / s_sd

    if has_profit:
        p_mu, p_sd = float(work["Profit"].mean()), float(work["Profit"].std(ddof=1)) or 1.0
        work["Profit_Z"] = (work["Profit"] - p_mu) / p_sd
    else:
        work["Profit_Z"] = 0.0

    work["Severity"] = np.maximum(work["Sales_Z"].abs(), work["Profit_Z"].abs())
    flagged = work[work["Severity"] >= 2.8].sort_values("Severity", ascending=False)
    total_flagged = int(len(flagged))

    tx_rows = []
    for row in flagged.head(top_n).itertuples(index=False):
        reasons = []
        if has_profit and getattr(row, "Profit") < 0 and getattr(row, "Profit_Z") <= -2.5:
            disc_txt = f" ({getattr(row, 'Discount') * 100:.0f}% disc)" if has_discount else ""
            reasons.append(f"Severe Loss{disc_txt}")
        if getattr(row, "Sales_Z") >= 2.8:
            reasons.append(f"High-Value Order (+{getattr(row, 'Sales_Z'):.1f}σ)")
        if has_profit and getattr(row, "Profit_Z") >= 2.8:
            reasons.append(f"Profit Spike (+{getattr(row, 'Profit_Z'):.1f}σ)")
        if not reasons:
            reasons.append(f"Statistical Outlier ({getattr(row, 'Severity'):.1f}σ)")

        tx_rows.append({
            "Order_ID": str(row.Order_ID),
            "Order_Date": str(row.Order_Date)[:10],
            "Country": str(row.Country),
            "Category": str(row.Category),
            "Product_Name": str(row.Product_Name),
            "Sales": round(float(row.Sales), 2),
            "Profit": round(float(row.Profit), 2) if has_profit else None,
            "Discount_Pct": round(float(row.Discount) * 100.0, 1) if has_discount else None,
            "Severity_Sigma": round(float(row.Severity), 2),
            "Reason": " · ".join(reasons),
        })

    return {
        "monthly_anomalies": monthly_anomalies,
        "transaction_anomalies": tx_rows,
        "total_flagged": total_flagged,
    }


# =====================================================================
# 6. STYLED MULTI-SHEET EXECUTIVE EXCEL REPORT BUILDER
# =====================================================================

def _write_styled_sheet(wb: Workbook, title: str, df: pd.DataFrame) -> None:
    ws = wb.create_sheet(title=title[:31])
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="Segoe UI", size=10, color="1E293B")

    if df.empty:
        ws.append(["No data available for current filter selection."])
        return

    cols = list(df.columns)
    ws.append(cols)
    for col_idx in range(1, len(cols) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in df.itertuples(index=False, name=None):
        clean_row = [str(v) if isinstance(v, pd.Categorical) else (None if pd.isna(v) else v) for v in row]
        ws.append(clean_row)

    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, len(cols) + 1):
            ws.cell(row=row_idx, column=col_idx).font = body_font

    for col_idx, col_name in enumerate(cols, start=1):
        max_len = max(
            len(str(col_name)),
            *(len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(2, min(ws.max_row + 1, 200))),
        )
        ws.column_dimensions[get_column_letter(col_idx)].width = min(42, max(12, max_len + 3))

    ws.freeze_panes = "A2"


def generate_excel_report_bytes(df: pd.DataFrame) -> bytes:
    """Build a styled multi-sheet Excel Executive Workbook in memory and return raw bytes."""
    wb = Workbook()
    wb.remove(wb.active)  # Remove blank default sheet

    kpis = compute_overall_kpis(df)
    kpi_df = pd.DataFrame([{"Metric": k.replace("_", " ").title(), "Value": v} for k, v in kpis.items()])
    _write_styled_sheet(wb, "Executive_KPIs", kpi_df)
    _write_styled_sheet(wb, "Category_Summary", revenue_by_category(df))
    _write_styled_sheet(wb, "Region_Summary", revenue_by_region(df))
    _write_styled_sheet(wb, "Country_Summary", revenue_by_country(df))
    _write_styled_sheet(wb, "Top_20_Products", top_n_products(df, n=20))

    rfm_summary, _ = compute_rfm_segmentation(df)
    if not rfm_summary.empty:
        _write_styled_sheet(wb, "RFM_Segments", rfm_summary)

    disc_df = discount_impact_analysis(df)
    if not disc_df.empty:
        disc_copy = disc_df.copy()
        disc_copy["Discount_Band"] = disc_copy["Discount_Band"].astype(str)
        _write_styled_sheet(wb, "Discount_Impact", disc_copy)

    fc = forecast_monthly_sales(df, horizon=6)
    if fc["available"]:
        _write_styled_sheet(wb, "Sales_Forecast_6M", pd.DataFrame(fc["forecast"]))

    anoms = detect_anomalies(df, top_n=25)
    if anoms["transaction_anomalies"]:
        _write_styled_sheet(wb, "Anomalies", pd.DataFrame(anoms["transaction_anomalies"]))

    _write_styled_sheet(wb, "Statistics_IQR", compute_statistical_summary(df))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
