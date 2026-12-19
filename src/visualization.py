"""
visualization.py
----------------
Schema-adaptive Matplotlib & Seaborn visualization generator.
Works automatically on EuroMart Stores as well as any custom user retail dataset
(adapts colors, date titles, x-limits, and Profit/Discount visuals dynamically).
"""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

try:
    from src.data_loader import DEFAULT_CLEANED_FILE, PROJECT_ROOT, load_cleaned_data
    from src.analysis import (
        compute_correlation_matrix,
        discount_impact_analysis,
        monthly_revenue_trend,
        revenue_by_category,
        revenue_by_region,
        top_n_products,
    )
except ImportError:
    from data_loader import DEFAULT_CLEANED_FILE, PROJECT_ROOT, load_cleaned_data
    from analysis import (
        compute_correlation_matrix,
        discount_impact_analysis,
        monthly_revenue_trend,
        revenue_by_category,
        revenue_by_region,
        top_n_products,
    )

VIZ_DIR = PROJECT_ROOT / "visualizations"

NAVY = "#0F172A"
BLUE = "#4F46E5"
TEAL = "#10B981"
SLATE = "#64748B"
CORAL = "#F43F5E"
AMBER = "#F59E0B"
DYNAMIC_PALETTE = [BLUE, TEAL, "#0EA5E9", AMBER, NAVY, "#8B5CF6", SLATE, CORAL]


def apply_chart_style() -> None:
    """Configure consistent corporate typography, spacing, and gridlines."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.titlecolor": NAVY,
        "axes.labelcolor": "#1E293B",
        "axes.titleweight": "bold",
        "axes.titlesize": 13.5,
        "axes.labelsize": 11,
        "xtick.color": "#334155",
        "ytick.color": "#334155",
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.alpha": 0.75,
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    })


def _category_color_map(categories: list[str]) -> dict[str, str]:
    """Assign consistent corporate colors dynamically to any set of categories."""
    fixed = {"Technology": BLUE, "Office Supplies": TEAL, "Furniture": AMBER}
    cmap = {}
    idx = 0
    for cat in categories:
        if cat in fixed:
            cmap[cat] = fixed[cat]
        else:
            cmap[cat] = DYNAMIC_PALETTE[idx % len(DYNAMIC_PALETTE)]
            idx += 1
    return cmap


def _save_fig(fig: plt.Figure, filename: str, out_dir: Path = VIZ_DIR) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / filename
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path


def plot_monthly_sales_trend(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path:
    """1. Monthly Sales Trend Line Chart (adapts to any date range)."""
    monthly = monthly_revenue_trend(df)
    x = np.arange(len(monthly))
    rolling_3m = monthly["Total_Revenue"].rolling(window=3, min_periods=1).mean()
    min_year = int(df["Order_Year"].min())
    max_year = int(df["Order_Year"].max())
    year_span = f"{min_year} – {max_year}" if min_year != max_year else str(min_year)

    fig, ax = plt.subplots(figsize=(13, 5.5))
    ax.plot(x, monthly["Total_Revenue"], color=BLUE, linewidth=2.2, marker="o", markersize=4, label="Monthly Revenue")
    ax.fill_between(x, monthly["Total_Revenue"], color=BLUE, alpha=0.10)
    if len(monthly) >= 3:
        ax.plot(x, rolling_3m, color=TEAL, linewidth=2.0, linestyle="--", label="3-Month Moving Avg")

    peak_idx = int(monthly["Total_Revenue"].idxmax())
    peak_row = monthly.iloc[peak_idx]
    ax.scatter([peak_idx], [peak_row["Total_Revenue"]], color=CORAL, s=65, zorder=5)
    text_x = max(0, peak_idx - max(2, len(monthly) // 6)) if peak_idx > len(monthly) * 0.6 else min(len(monthly) - 1, peak_idx + 1)
    ax.annotate(
        f"Peak: {peak_row['Order_Year_Month']}\n({peak_row['Total_Revenue']:,.0f})",
        xy=(peak_idx, peak_row["Total_Revenue"]),
        xytext=(text_x, peak_row["Total_Revenue"] * 0.96),
        arrowprops={"arrowstyle": "->", "color": CORAL, "lw": 1.3},
        fontsize=9.5,
        fontweight="bold",
        color=CORAL,
        bbox={"boxstyle": "round,pad=0.35", "fc": "#FFF5F5", "ec": CORAL, "lw": 0.9},
    )

    step = max(1, len(monthly) // 16)
    tick_positions = np.arange(0, len(monthly), step)
    ax.set_xticks(tick_positions)
    ax.set_xticklabels(monthly["Order_Year_Month"].iloc[tick_positions], rotation=45, ha="right", fontsize=9)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_title(f"Monthly Retail Sales Trend ({year_span})", pad=14)
    ax.set_xlabel("Year-Month")
    ax.set_ylabel("Total Revenue")
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    sns.despine(ax=ax)

    return _save_fig(fig, "01_monthly_sales_trend.png", out_dir)


def plot_category_sales(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path:
    """2. Category-Wise Revenue (and Profit if present) Bar Chart."""
    cat = revenue_by_category(df).head(10)
    has_profit = "Total_Profit" in cat.columns
    x = np.arange(len(cat))
    max_rev = max(float(cat["Total_Revenue"].max()), 1.0)

    fig, ax = plt.subplots(figsize=(max(9.5, len(cat) * 1.4), 5.4))
    if has_profit:
        width = 0.36
        bars_rev = ax.bar(x - width / 2, cat["Total_Revenue"], width=width, color=BLUE, label="Total Revenue")
        bars_prof = ax.bar(x + width / 2, cat["Total_Profit"], width=width, color=TEAL, label="Total Profit")
        for bar in bars_rev:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + max_rev * 0.018, f"{h:,.0f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
        for idx, bar in enumerate(bars_prof):
            h = bar.get_height()
            margin = cat.loc[idx, "Profit_Margin_Pct"]
            y_pos = h + max_rev * 0.018 if h >= 0 else h - max_rev * 0.06
            ax.text(bar.get_x() + bar.get_width() / 2, y_pos, f"{h:,.0f}\n({margin:.1f}%)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=TEAL if h >= 0 else CORAL)
        ax.set_title("Category-Wise Revenue vs. Profit (with Profit Margin %)", pad=14)
    else:
        bars_rev = ax.bar(x, cat["Total_Revenue"], width=0.52, color=BLUE, label="Total Revenue")
        for idx, bar in enumerate(bars_rev):
            h = bar.get_height()
            share = cat.loc[idx, "Revenue_Share_Pct"]
            ax.text(bar.get_x() + bar.get_width() / 2, h + max_rev * 0.018, f"{h:,.0f}\n({share:.1f}%)", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
        ax.set_title("Category-Wise Total Revenue", pad=14)

    ax.set_xticks(x)
    ax.set_xticklabels(cat["Category"], fontsize=10.5, fontweight="bold", rotation=15 if len(cat) > 5 else 0)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    min_y = min(0.0, float(cat["Total_Profit"].min()) * 1.25) if has_profit else 0.0
    ax.set_ylim(min_y, max_rev * 1.20)
    ax.set_xlabel("Product Category")
    ax.set_ylabel("Amount")
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    sns.despine(ax=ax)

    return _save_fig(fig, "02_category_sales_profit.png", out_dir)


def plot_region_sales(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path:
    """3. Region-Wise Sales (and Profit if present) Comparison."""
    reg = revenue_by_region(df).head(10)
    has_profit = "Total_Profit" in reg.columns
    x = np.arange(len(reg))
    max_rev = max(float(reg["Total_Revenue"].max()), 1.0)

    fig, ax = plt.subplots(figsize=(max(9.8, len(reg) * 1.6), 5.4))
    if has_profit:
        width = 0.34
        bars_rev = ax.bar(x - width / 2 - 0.02, reg["Total_Revenue"], width=width, color=NAVY, label="Total Revenue")
        bars_prof = ax.bar(x + width / 2 + 0.02, reg["Total_Profit"], width=width, color=TEAL, label="Total Profit")
        for idx, bar in enumerate(bars_rev):
            h = bar.get_height()
            share = reg.loc[idx, "Revenue_Share_Pct"]
            ax.text(bar.get_x() + bar.get_width() / 2, h + max_rev * 0.018, f"{h:,.0f}\n({share:.1f}% share)", ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)
        for idx, bar in enumerate(bars_prof):
            h = bar.get_height()
            margin = reg.loc[idx, "Profit_Margin_Pct"]
            ax.text(bar.get_x() + bar.get_width() / 2 + 0.02, h + max_rev * 0.018, f"{h:,.0f}\n({margin:.1f}% margin)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=TEAL if h >= 0 else CORAL)
        ax.set_title("Region-Wise Sales & Profit Performance", pad=14)
    else:
        bars_rev = ax.bar(x, reg["Total_Revenue"], width=0.52, color=NAVY, label="Total Revenue")
        for idx, bar in enumerate(bars_rev):
            h = bar.get_height()
            share = reg.loc[idx, "Revenue_Share_Pct"]
            ax.text(bar.get_x() + bar.get_width() / 2, h + max_rev * 0.018, f"{h:,.0f}\n({share:.1f}% share)", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
        ax.set_title("Region-Wise Total Revenue Performance", pad=14)

    ax.set_xticks(x)
    ax.set_xticklabels(reg["Region"], fontsize=10.5, fontweight="bold", rotation=15 if len(reg) > 5 else 0)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylim(0, max_rev * 1.22)
    ax.set_xlabel("Sales Region")
    ax.set_ylabel("Amount")
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    sns.despine(ax=ax)

    return _save_fig(fig, "03_region_sales_comparison.png", out_dir)


def plot_top_10_products(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path:
    """4. Top 10 Products by Total Revenue (Horizontal Bar Chart)."""
    top10 = top_n_products(df, n=10).copy()
    has_profit = "Profit_Margin_Pct" in top10.columns
    prod_cat = df.groupby("Product_Name")["Category"].first()
    top10["Category"] = top10["Product_Name"].map(prod_cat)
    top10 = top10.iloc[::-1].reset_index(drop=True)

    unique_cats = list(dict.fromkeys(top10["Category"].tolist()))
    palette = _category_color_map(unique_cats)
    colors = [palette[c] for c in top10["Category"]]

    fig, ax = plt.subplots(figsize=(11.5, max(5.2, len(top10) * 0.62)))
    bars = ax.barh(top10["Product_Name"], top10["Total_Revenue"], color=colors, edgecolor="none", height=0.68)

    max_rev = max(float(top10["Total_Revenue"].max()), 1.0)
    for idx, bar in enumerate(bars):
        w = bar.get_width()
        label_txt = f"{w:,.0f}  ({top10.loc[idx, 'Profit_Margin_Pct']:.1f}% margin)" if has_profit else f"{w:,.0f}"
        ax.text(w + max_rev * 0.012, bar.get_y() + bar.get_height() / 2, label_txt, va="center", ha="left", fontsize=9, fontweight="bold", color="#1E293B")

    handles = [plt.Rectangle((0, 0), 1, 1, color=col, label=lbl) for lbl, col in palette.items()]
    ax.legend(handles=handles, title="Category", loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1")

    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_xlim(0, max_rev * 1.30)
    ax.set_title(f"Top {len(top10)} Highest Revenue-Generating Products", pad=14)
    ax.set_xlabel("Total Revenue")
    ax.set_ylabel("")
    sns.despine(ax=ax)

    return _save_fig(fig, "04_top_10_products.png", out_dir)


def plot_sales_distribution(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path:
    """5. Sales Distribution Histogram with Mean, Median, and IQR Upper Fence."""
    sales = df["Sales"]
    mean_val = float(sales.mean())
    median_val = float(sales.median())
    q1, q3 = np.percentile(sales, [25, 75])
    upper_fence = q3 + 1.5 * (q3 - q1)
    p99 = float(np.percentile(sales, 99))
    max_val = float(sales.max())
    x_cap = max(p99 * 1.15, upper_fence * 1.25)

    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    sns.histplot(sales, bins=min(55, max(12, len(sales) // 10)), kde=len(sales) >= 5, color=BLUE, edgecolor="white", alpha=0.72, ax=ax)

    ax.axvline(median_val, color=TEAL, linestyle="-", linewidth=2.2, label=f"Median: {median_val:,.1f}")
    ax.axvline(mean_val, color=NAVY, linestyle="--", linewidth=2.2, label=f"Mean: {mean_val:,.1f}")
    ax.axvline(upper_fence, color=CORAL, linestyle=":", linewidth=2.2, label=f"IQR Upper Fence: {upper_fence:,.1f}")

    if max_val > x_cap * 1.15:
        ax.set_xlim(0, x_cap)
        zoom_note = f"; Zoomed 0–{x_cap:,.0f}"
    else:
        ax.set_xlim(0, max_val * 1.08)
        zoom_note = ""

    ax.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_title(f"Sales Distribution (Line-Item Revenue{zoom_note})", pad=14)
    ax.set_xlabel(f"Line-Item Sales Amount (Max = {max_val:,.0f})")
    ax.set_ylabel("Number of Line Items")
    ax.legend(frameon=True, facecolor="white", edgecolor="#CBD5E1")
    sns.despine(ax=ax)

    return _save_fig(fig, "05_sales_distribution_histogram.png", out_dir)


def plot_outlier_boxplots(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path:
    """6. Box Plots for Sales (and Profit if present) Outlier Detection by Category."""
    has_profit = "Profit" in df.columns
    top_cats = df["Category"].value_counts().head(8).index.tolist()
    plot_df = df[df["Category"].isin(top_cats)]
    palette = _category_color_map(top_cats)

    if has_profit:
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.4))
        sns.boxplot(data=plot_df, x="Category", y="Sales", hue="Category", palette=palette, legend=False, fliersize=3.5, linewidth=1.4, ax=axes[0])
        axes[0].yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
        axes[0].set_title("Sales Distribution & Outliers by Category", pad=12)
        axes[0].set_ylabel("Sales Amount")

        sns.boxplot(data=plot_df, x="Category", y="Profit", hue="Category", palette=palette, legend=False, fliersize=3.5, linewidth=1.4, ax=axes[1])
        axes[1].axhline(0, color=CORAL, linestyle="--", linewidth=1.3, label="Break-Even (0)")
        axes[1].yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
        axes[1].set_title("Profit Distribution & Outliers by Category", pad=12)
        axes[1].set_ylabel("Profit / Loss Amount")
        axes[1].legend(loc="lower right", frameon=True, facecolor="white")

        for ax in axes:
            if len(top_cats) > 4:
                ax.tick_params(axis="x", rotation=20)
            sns.despine(ax=ax)
        fig.suptitle("IQR Outlier Detection — Sales & Profit Across Product Categories", fontsize=14.5, fontweight="bold", color=NAVY, y=1.02)
    else:
        fig, ax = plt.subplots(figsize=(9.5, 5.2))
        sns.boxplot(data=plot_df, x="Category", y="Sales", hue="Category", palette=palette, legend=False, fliersize=3.5, linewidth=1.4, ax=ax)
        ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
        ax.set_title("IQR Outlier Detection — Sales by Product Category", pad=14)
        ax.set_ylabel("Sales Amount")
        sns.despine(ax=ax)

    fig.tight_layout()
    return _save_fig(fig, "06_outlier_boxplot.png", out_dir)


def plot_correlation_heatmap(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path | None:
    """7. Correlation Heatmap of Available Numeric Performance Variables."""
    corr = compute_correlation_matrix(df)
    if corr.empty:
        return None

    pretty_labels = {
        "Sales": "Sales",
        "Profit": "Profit",
        "Quantity": "Quantity",
        "Discount": "Discount",
        "Unit_Price": "Unit Price",
        "Profit_Margin_Pct": "Profit Margin (%)",
    }
    corr = corr.rename(index=pretty_labels, columns=pretty_labels)

    fig, ax = plt.subplots(figsize=(8.6, 6.6))
    sns.heatmap(
        corr,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        vmin=-1,
        vmax=1,
        center=0,
        linewidths=0.8,
        linecolor="white",
        square=True,
        cbar_kws={"shrink": 0.82, "label": "Pearson Correlation (r)"},
        ax=ax,
    )
    ax.set_title("Correlation Heatmap — Retail Financial & Volume Metrics", pad=14)
    plt.xticks(rotation=30, ha="right")
    plt.yticks(rotation=0)

    return _save_fig(fig, "07_correlation_heatmap.png", out_dir)


def plot_discount_impact(df: pd.DataFrame, out_dir: Path = VIZ_DIR) -> Path | None:
    """8. Bonus Insight Chart: Net Profit & Loss Rate by Discount Band (when Discount & Profit exist)."""
    disc = discount_impact_analysis(df)
    if disc.empty:
        return None

    colors = [TEAL if p >= 0 else CORAL for p in disc["Total_Profit"]]
    max_abs = max(abs(float(disc["Total_Profit"].max())), abs(float(disc["Total_Profit"].min())), 1.0)

    fig, ax = plt.subplots(figsize=(9.8, 5.2))
    bars = ax.bar(disc["Discount_Band"].astype(str), disc["Total_Profit"], color=colors, width=0.55)
    ax.axhline(0, color=NAVY, linewidth=1.2)

    for idx, bar in enumerate(bars):
        h = bar.get_height()
        loss_rate = disc.loc[idx, "Loss_Rate_Pct"]
        offset = max_abs * 0.035 if h >= 0 else -max_abs * 0.04
        va = "bottom" if h >= 0 else "top"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + offset,
            f"{h:,.0f}\n({loss_rate:.1f}% loss items)",
            ha="center",
            va=va,
            fontsize=9.2,
            fontweight="bold",
            color=NAVY if h >= 0 else CORAL,
        )

    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    y_min = float(disc["Total_Profit"].min())
    y_max = float(disc["Total_Profit"].max())
    ax.set_ylim(min(0.0, y_min * 1.75), max(10.0, y_max * 1.24))
    ax.set_title("Impact of Discount Tiers on Net Profit & Loss Rate", pad=14)
    ax.set_xlabel("Discount Band")
    ax.set_ylabel("Total Net Profit / Loss")
    sns.despine(ax=ax)

    return _save_fig(fig, "08_discount_impact_profit.png", out_dir)


def generate_all_visualizations(
    cleaned_csv: str | Path = DEFAULT_CLEANED_FILE,
    out_dir: str | Path = VIZ_DIR,
) -> list[Path]:
    """Generate and save all applicable charts into out_dir."""
    apply_chart_style()
    df = load_cleaned_data(cleaned_csv)
    target_dir = Path(out_dir)

    candidates = [
        plot_monthly_sales_trend(df, target_dir),
        plot_category_sales(df, target_dir),
        plot_region_sales(df, target_dir),
        plot_top_10_products(df, target_dir),
        plot_sales_distribution(df, target_dir),
        plot_outlier_boxplots(df, target_dir),
        plot_correlation_heatmap(df, target_dir),
        plot_discount_impact(df, target_dir),
    ]
    return [p for p in candidates if p is not None]


if __name__ == "__main__":
    paths = generate_all_visualizations()
    print("=" * 65)
    print(f"GENERATED {len(paths)} VISUALIZATIONS SUCCESSFULLY")
    print("=" * 65)
    for p in paths:
        size_kb = p.stat().st_size / 1024
        print(f"  {p.name:38s} ({size_kb:6.1f} KB)")
