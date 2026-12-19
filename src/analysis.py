"""
analysis.py
-----------
Schema-adaptive Exploratory Data Analysis (EDA) and Statistical Analysis module.
Works on EuroMart Stores as well as any user-provided retail dataset (with or
without Profit and Discount columns).
"""

import numpy as np
import pandas as pd

try:
    from src.data_loader import load_cleaned_data
except ImportError:
    from data_loader import load_cleaned_data


# =====================================================================
# PART A: EXPLORATORY DATA ANALYSIS (EDA)
# =====================================================================

def compute_overall_kpis(df: pd.DataFrame) -> dict:
    """Calculate top-level business performance KPIs (adapts if Profit is absent)."""
    has_profit = "Profit" in df.columns
    total_revenue = float(df["Sales"].sum())
    total_orders = int(df["Order_ID"].nunique())
    total_line_items = int(len(df))
    total_quantity = int(df["Quantity"].sum())
    total_customers = int(df["Customer_Name"].nunique())
    total_products = int(df["Product_Name"].nunique())
    avg_order_value = total_revenue / total_orders if total_orders else 0.0
    avg_line_sales = float(df["Sales"].mean())

    kpis = {
        "total_revenue": round(total_revenue, 2),
        "total_profit": None,
        "profit_margin_pct": None,
        "total_orders": total_orders,
        "total_line_items": total_line_items,
        "total_quantity_sold": total_quantity,
        "average_order_value": round(avg_order_value, 2),
        "average_line_item_sales": round(avg_line_sales, 2),
        "total_customers": total_customers,
        "total_products": total_products,
        "loss_making_items": None,
        "loss_making_pct": None,
    }

    if has_profit:
        total_profit = float(df["Profit"].sum())
        loss_count = int((df["Profit"] < 0).sum())
        kpis["total_profit"] = round(total_profit, 2)
        kpis["profit_margin_pct"] = round((total_profit / total_revenue) * 100, 2) if total_revenue else 0.0
        kpis["loss_making_items"] = loss_count
        kpis["loss_making_pct"] = round((loss_count / total_line_items) * 100, 2) if total_line_items else 0.0

    return kpis


def _aggregate_by(df: pd.DataFrame, group_cols: list[str] | str, sort_by: str = "Total_Revenue") -> pd.DataFrame:
    """Aggregate revenue, orders, quantity, plus profit/discount if those columns exist."""
    has_profit = "Profit" in df.columns
    has_discount = "Discount" in df.columns

    agg_spec = {
        "Total_Revenue": ("Sales", "sum"),
        "Total_Quantity": ("Quantity", "sum"),
        "Total_Orders": ("Order_ID", "nunique"),
        "Line_Items": ("Order_ID", "count"),
    }
    if has_profit:
        agg_spec["Total_Profit"] = ("Profit", "sum")
    if has_discount:
        agg_spec["Avg_Discount"] = ("Discount", "mean")

    grouped = df.groupby(group_cols, as_index=False).agg(**agg_spec)

    if has_profit:
        grouped["Profit_Margin_Pct"] = np.where(
            grouped["Total_Revenue"] > 0,
            (grouped["Total_Profit"] / grouped["Total_Revenue"]) * 100,
            0.0,
        ).round(2)
        grouped["Total_Profit"] = grouped["Total_Profit"].round(2)

    if has_discount:
        grouped["Avg_Discount"] = (grouped["Avg_Discount"] * 100).round(2)

    total_rev_sum = grouped["Total_Revenue"].sum()
    grouped["Revenue_Share_Pct"] = (
        (grouped["Total_Revenue"] / total_rev_sum) * 100 if total_rev_sum else 0.0
    ).round(2)
    grouped["Total_Revenue"] = grouped["Total_Revenue"].round(2)

    if sort_by in grouped.columns:
        grouped = grouped.sort_values(sort_by, ascending=False).reset_index(drop=True)
    return grouped


def revenue_by_category(df: pd.DataFrame) -> pd.DataFrame:
    return _aggregate_by(df, "Category")


def revenue_by_subcategory(df: pd.DataFrame) -> pd.DataFrame:
    return _aggregate_by(df, ["Category", "Sub_Category"])


def revenue_by_region(df: pd.DataFrame) -> pd.DataFrame:
    return _aggregate_by(df, "Region")


def revenue_by_country(df: pd.DataFrame) -> pd.DataFrame:
    return _aggregate_by(df, "Country")


def revenue_by_segment(df: pd.DataFrame) -> pd.DataFrame:
    return _aggregate_by(df, "Segment")


def revenue_by_product(df: pd.DataFrame) -> pd.DataFrame:
    return _aggregate_by(df, "Product_Name")


def top_n_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return revenue_by_product(df).head(n).reset_index(drop=True)


def monthly_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    has_profit = "Profit" in df.columns
    agg_spec = {
        "Total_Revenue": ("Sales", "sum"),
        "Total_Quantity": ("Quantity", "sum"),
        "Total_Orders": ("Order_ID", "nunique"),
    }
    if has_profit:
        agg_spec["Total_Profit"] = ("Profit", "sum")

    monthly = (
        df.groupby("Order_Year_Month", as_index=False)
        .agg(**agg_spec)
        .sort_values("Order_Year_Month")
        .reset_index(drop=True)
    )
    if has_profit:
        monthly["Profit_Margin_Pct"] = ((monthly["Total_Profit"] / monthly["Total_Revenue"]) * 100).round(2)
        monthly["Total_Profit"] = monthly["Total_Profit"].round(2)
    monthly["MoM_Growth_Pct"] = (monthly["Total_Revenue"].pct_change() * 100).round(2)
    monthly["Total_Revenue"] = monthly["Total_Revenue"].round(2)
    return monthly


def yearly_revenue_trend(df: pd.DataFrame) -> pd.DataFrame:
    has_profit = "Profit" in df.columns
    agg_spec = {
        "Total_Revenue": ("Sales", "sum"),
        "Total_Quantity": ("Quantity", "sum"),
        "Total_Orders": ("Order_ID", "nunique"),
        "Unique_Customers": ("Customer_Name", "nunique"),
    }
    if has_profit:
        agg_spec["Total_Profit"] = ("Profit", "sum")

    yearly = (
        df.groupby("Order_Year", as_index=False)
        .agg(**agg_spec)
        .sort_values("Order_Year")
        .reset_index(drop=True)
    )
    if has_profit:
        yearly["Profit_Margin_Pct"] = ((yearly["Total_Profit"] / yearly["Total_Revenue"]) * 100).round(2)
        yearly["Total_Profit"] = yearly["Total_Profit"].round(2)
    yearly["YoY_Growth_Pct"] = (yearly["Total_Revenue"].pct_change() * 100).round(2)
    yearly["Avg_Order_Value"] = (yearly["Total_Revenue"] / yearly["Total_Orders"]).round(2)
    yearly["Total_Revenue"] = yearly["Total_Revenue"].round(2)
    return yearly


def customer_purchasing_summary(df: pd.DataFrame, top_n: int = 10) -> tuple[dict, pd.DataFrame]:
    """Analyze customer order frequency, repeat rate, and top customers by revenue."""
    has_profit = "Profit" in df.columns
    agg_spec = {
        "Total_Orders": ("Order_ID", "nunique"),
        "Total_Line_Items": ("Order_ID", "count"),
        "Total_Revenue": ("Sales", "sum"),
        "Total_Quantity": ("Quantity", "sum"),
    }
    if has_profit:
        agg_spec["Total_Profit"] = ("Profit", "sum")

    cust = (
        df.groupby("Customer_Name", as_index=False)
        .agg(**agg_spec)
        .sort_values("Total_Revenue", ascending=False)
        .reset_index(drop=True)
    )
    cust["Avg_Order_Value"] = (cust["Total_Revenue"] / cust["Total_Orders"]).round(2)
    cust["Total_Revenue"] = cust["Total_Revenue"].round(2)
    if has_profit:
        cust["Total_Profit"] = cust["Total_Profit"].round(2)

    repeat_customers = int((cust["Total_Orders"] > 1).sum())
    total_customers = int(len(cust))
    summary = {
        "total_customers": total_customers,
        "repeat_customers": repeat_customers,
        "repeat_customer_pct": round((repeat_customers / total_customers) * 100, 2) if total_customers else 0.0,
        "avg_orders_per_customer": round(float(cust["Total_Orders"].mean()), 2) if total_customers else 0.0,
        "avg_revenue_per_customer": round(float(cust["Total_Revenue"].mean()), 2) if total_customers else 0.0,
    }
    return summary, cust.head(top_n)


def discount_impact_analysis(df: pd.DataFrame) -> pd.DataFrame:
    """Group transactions into discount bands (returns empty DataFrame if Discount/Profit absent)."""
    if "Discount" not in df.columns or "Profit" not in df.columns:
        return pd.DataFrame()

    temp = df.copy()
    bins = [-0.01, 0.0, 0.20, 0.40, 1.0]
    labels = ["0% (No Discount)", "1% - 20%", "21% - 40%", "Above 40%"]
    temp["Discount_Band"] = pd.cut(temp["Discount"], bins=bins, labels=labels)

    band_df = (
        temp.groupby("Discount_Band", observed=False, as_index=False)
        .agg(
            Line_Items=("Order_ID", "count"),
            Total_Revenue=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Avg_Profit_Per_Item=("Profit", "mean"),
            Loss_Making_Items=("Profit", lambda s: int((s < 0).sum())),
        )
    )
    band_df["Profit_Margin_Pct"] = np.where(
        band_df["Total_Revenue"] > 0,
        (band_df["Total_Profit"] / band_df["Total_Revenue"]) * 100,
        0.0,
    ).round(2)
    band_df["Loss_Rate_Pct"] = np.where(
        band_df["Line_Items"] > 0,
        (band_df["Loss_Making_Items"] / band_df["Line_Items"]) * 100,
        0.0,
    ).round(2)
    band_df["Total_Revenue"] = band_df["Total_Revenue"].round(2)
    band_df["Total_Profit"] = band_df["Total_Profit"].round(2)
    band_df["Avg_Profit_Per_Item"] = band_df["Avg_Profit_Per_Item"].fillna(0.0).round(2)
    return band_df


# =====================================================================
# PART B: STATISTICAL ANALYSIS (NumPy + Pandas)
# =====================================================================

def compute_statistical_summary(df: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    """
    Calculate descriptive statistics and IQR outlier bounds for available numeric columns.
    Automatically adapts if Profit or Discount are absent in a custom dataset.
    """
    if columns is None:
        preferred = ["Sales", "Profit", "Quantity", "Discount", "Unit_Price"]
        columns = [c for c in preferred if c in df.columns]
    else:
        columns = [c for c in columns if c in df.columns]

    records = []
    for col in columns:
        series = df[col].dropna()
        if series.empty:
            continue
        arr = series.to_numpy(dtype=float)
        ddof = 1 if len(arr) > 1 else 0

        mean_val = float(np.mean(arr))
        median_val = float(np.median(arr))
        mode_series = series.mode()
        mode_val = float(mode_series.iloc[0]) if not mode_series.empty else np.nan
        variance_val = float(np.var(arr, ddof=ddof))
        std_val = float(np.std(arr, ddof=ddof))
        min_val = float(np.min(arr))
        max_val = float(np.max(arr))

        q1, q2, q3 = [float(x) for x in np.percentile(arr, [25, 50, 75])]
        iqr_val = q3 - q1
        lower_fence = q1 - 1.5 * iqr_val
        upper_fence = q3 + 1.5 * iqr_val

        outlier_mask = (arr < lower_fence) | (arr > upper_fence)
        outlier_count = int(np.sum(outlier_mask))
        outlier_pct = (outlier_count / len(arr)) * 100 if len(arr) else 0.0

        records.append({
            "Metric": col,
            "Count": len(arr),
            "Mean": round(mean_val, 2),
            "Median": round(median_val, 2),
            "Mode": round(mode_val, 2),
            "Variance": round(variance_val, 2),
            "Std_Dev": round(std_val, 2),
            "Min": round(min_val, 2),
            "Q1_25%": round(q1, 2),
            "Q2_50%": round(q2, 2),
            "Q3_75%": round(q3, 2),
            "Max": round(max_val, 2),
            "IQR": round(iqr_val, 2),
            "Lower_Fence": round(lower_fence, 2),
            "Upper_Fence": round(upper_fence, 2),
            "Outlier_Count": outlier_count,
            "Outlier_Pct": round(outlier_pct, 2),
        })

    return pd.DataFrame(records)


def detect_outliers_iqr(df: pd.DataFrame, column: str = "Sales") -> tuple[pd.DataFrame, dict]:
    """Return all rows classified as outliers for a column using the 1.5 * IQR rule."""
    if column not in df.columns:
        return pd.DataFrame(), {"column": column, "outlier_count": 0, "outlier_pct": 0.0}

    arr = df[column].dropna().to_numpy(dtype=float)
    q1, q3 = [float(x) for x in np.percentile(arr, [25, 75])]
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outliers = df[(df[column] < lower) | (df[column] > upper)].copy()
    outliers = outliers.sort_values(column, ascending=False).reset_index(drop=True)

    bounds = {
        "column": column,
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(iqr, 2),
        "lower_fence": round(lower, 2),
        "upper_fence": round(upper, 2),
        "outlier_count": int(len(outliers)),
        "outlier_pct": round((len(outliers) / len(df)) * 100, 2) if len(df) else 0.0,
    }
    return outliers, bounds


def compute_correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Compute Pearson correlation matrix among available numeric performance variables."""
    cols = ["Sales", "Profit", "Quantity", "Discount", "Unit_Price", "Profit_Margin_Pct"]
    available = [c for c in cols if c in df.columns and df[c].nunique(dropna=True) > 1]
    if len(available) < 2:
        return pd.DataFrame()
    return df[available].corr().round(3)


if __name__ == "__main__":
    data = load_cleaned_data()
    print("=" * 65)
    print("OVERALL BUSINESS KPIs")
    print("=" * 65)
    for k, v in compute_overall_kpis(data).items():
        print(f"  {k:26s}: {v}")

    print("\n" + "=" * 65)
    print("CATEGORY PERFORMANCE")
    print("=" * 65)
    print(revenue_by_category(data).to_string(index=False))

    print("\n" + "=" * 65)
    print("REGION PERFORMANCE")
    print("=" * 65)
    print(revenue_by_region(data).to_string(index=False))

    print("\n" + "=" * 65)
    print("YEARLY PERFORMANCE")
    print("=" * 65)
    print(yearly_revenue_trend(data).to_string(index=False))

    print("\n" + "=" * 65)
    print("STATISTICAL SUMMARY & IQR OUTLIERS")
    print("=" * 65)
    print(compute_statistical_summary(data).to_string(index=False))
