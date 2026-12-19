"""
dashboard.py
------------
Advanced Interactive Business Intelligence Web Dashboard for
Retail Sales Insights & Business Performance Dashboard.

Includes all 7 advanced analytics features powered strictly by Python stdlib,
NumPy, Pandas, SQLite, and OpenPyXL:
  1. What-If Discount Simulator (/api/simulate)
  2. Sales Forecasting 6-12 Months (Seasonal Linear Trend + 95% Band)
  3. RFM Customer Segmentation
  4. Market Basket / Frequently Bought Together Analysis
  5. Live Read-Only SQL Query Playground (/api/sql)
  6. Filtered CSV & Multi-Sheet Styled Excel Export (/api/export/csv, /api/export/excel)
  7. Automated Monthly & Transaction Anomaly Detection
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
import webbrowser
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure Matplotlib cache uses a writable temp directory in cloud containers (e.g. Render)
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "matplotlib_cache"))

from src.data_loader import DEFAULT_CLEANED_FILE, load_cleaned_data
from src.analysis import (
    compute_correlation_matrix,
    compute_overall_kpis,
    compute_statistical_summary,
    customer_purchasing_summary,
    discount_impact_analysis,
    monthly_revenue_trend,
    revenue_by_category,
    revenue_by_country,
    revenue_by_region,
    revenue_by_segment,
    revenue_by_subcategory,
    top_n_products,
    yearly_revenue_trend,
)
from src.advanced_analytics import (
    compute_market_basket,
    compute_rfm_segmentation,
    detect_anomalies,
    forecast_monthly_sales,
    generate_excel_report_bytes,
    simulate_discount_cap,
)
from src.pro_analytics import (
    compute_abc_pareto,
    compute_cohort_and_clv,
    compute_data_quality_scorecard,
    compute_yoy_deltas,
    translate_question_to_sql,
)
from sql.setup_database import DB_PATH, QUERIES_SQL, parse_named_queries
from run_pipeline import run_full_pipeline

DASHBOARD_HTML = PROJECT_ROOT / "dashboard" / "index.html"
VIZ_DIR = PROJECT_ROOT / "visualizations"
IS_CLOUD = bool(os.environ.get("RENDER") or os.environ.get("PORT"))
HOST = os.environ.get("HOST", "0.0.0.0" if IS_CLOUD else "127.0.0.1")
PORT = int(os.environ.get("PORT", os.environ.get("RETAIL_DASHBOARD_PORT", "8050")))
MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB
FORBIDDEN_SQL_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|VACUUM|REINDEX)\b",
    re.IGNORECASE,
)


def _clean_records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    safe = df.copy()
    for col in safe.columns:
        if isinstance(safe[col].dtype, pd.CategoricalDtype):
            safe[col] = safe[col].astype(str)
    return json.loads(safe.to_json(orient="records"))


def get_filtered_dataframe(params: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cleaned CSV and apply Year/Region/Category/Segment slicers."""
    full_df = load_cleaned_data(DEFAULT_CLEANED_FILE)
    df = full_df.copy()

    year = params.get("year", ["ALL"])[0]
    region = params.get("region", ["ALL"])[0]
    category = params.get("category", ["ALL"])[0]
    segment = params.get("segment", ["ALL"])[0]

    if year and year != "ALL":
        df = df[df["Order_Year"] == int(year)]
    if region and region != "ALL":
        df = df[df["Region"] == region]
    if category and category != "ALL":
        df = df[df["Category"] == category]
    if segment and segment != "ALL":
        df = df[df["Segment"] == segment]

    return full_df, df


def get_sql_presets() -> list[dict]:
    """Load the 10 preset queries from sql/sales_analysis_queries.sql."""
    if not QUERIES_SQL.exists():
        return []
    return [{"title": title, "sql": stmt} for title, stmt in parse_named_queries(QUERIES_SQL)]


def execute_readonly_sql(query_text: str, max_rows: int = 500) -> dict:
    """Execute a read-only SELECT/WITH SQL query safely against data/processed/retail_sales.db."""
    sql = str(query_text or "").strip()
    if not sql:
        raise ValueError("Please enter a SQL query.")

    # Strip leading comment lines to validate statement type
    non_comment = "\n".join(
        ln for ln in sql.splitlines() if not ln.strip().startswith("--")
    ).strip()
    if not re.match(r"^(SELECT|WITH|PRAGMA)\b", non_comment, re.IGNORECASE):
        raise ValueError("Only read-only SELECT, WITH, or PRAGMA queries are allowed in the SQL Playground.")
    if FORBIDDEN_SQL_RE.search(non_comment):
        raise ValueError("Write or schema-modifying SQL keywords are blocked for safety.")

    if not DB_PATH.exists():
        raise FileNotFoundError("SQLite database not found. Run run_pipeline.py first.")

    t0 = time.perf_counter()
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    try:
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        fetched = cur.fetchmany(max_rows + 1)
        truncated = len(fetched) > max_rows
        rows = [list(r) for r in fetched[:max_rows]]
    finally:
        conn.close()

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "columns": cols,
        "rows": rows,
        "rowCount": len(rows),
        "truncated": truncated,
        "elapsedMs": elapsed_ms,
    }


def build_dashboard_payload(params: dict) -> dict:
    """Compute live filtered KPIs, chart datasets, advanced analytics, and presets."""
    full_df, df = get_filtered_dataframe(params)
    horizon = int(params.get("horizon", ["6"])[0] or 6)
    cap_pct = float(params.get("cap", ["20"])[0] or 20.0)

    filters_meta = {
        "years": sorted(int(y) for y in full_df["Order_Year"].dropna().unique()),
        "regions": sorted(str(r) for r in full_df["Region"].dropna().unique()),
        "categories": sorted(str(c) for c in full_df["Category"].dropna().unique()),
        "segments": sorted(str(s) for s in full_df["Segment"].dropna().unique()),
        "dateMin": str(full_df["Order_Date"].min().date()),
        "dateMax": str(full_df["Order_Date"].max().date()),
        "totalRowsUnfiltered": int(len(full_df)),
    }

    sql_presets = get_sql_presets()
    viz_files = sorted(p.name for p in VIZ_DIR.glob("*.png")) if VIZ_DIR.exists() else []

    if df.empty:
        return {
            "empty": True,
            "filtersMeta": filters_meta,
            "hasProfit": "Profit" in full_df.columns,
            "hasDiscount": "Discount" in full_df.columns,
            "sqlPresets": sql_presets,
            "vizFiles": viz_files,
        }

    kpis = compute_overall_kpis(df)
    cat_df = revenue_by_category(df)
    subcat_df = revenue_by_subcategory(df)
    reg_df = revenue_by_region(df)
    country_df = revenue_by_country(df)
    seg_df = revenue_by_segment(df)
    top10_df = top_n_products(df, n=10)
    monthly_df = monthly_revenue_trend(df)
    yearly_df = yearly_revenue_trend(df)
    cust_summary, top_cust_df = customer_purchasing_summary(df, top_n=10)
    disc_df = discount_impact_analysis(df)
    stats_df = compute_statistical_summary(df)
    corr_df = compute_correlation_matrix(df)

    # Advanced & Pro engines
    simulation = simulate_discount_cap(df, max_discount_pct=cap_pct)
    forecast = forecast_monthly_sales(df, horizon=horizon)
    rfm_summary_df, rfm_customers_df = compute_rfm_segmentation(df)
    basket_subcat_df = compute_market_basket(df, item_col="Sub_Category", top_n=12)
    anomalies = detect_anomalies(df, top_n=20)
    abc_pareto = compute_abc_pareto(df)
    cohort_clv = compute_cohort_and_clv(df)
    yoy_deltas = compute_yoy_deltas(full_df, params)
    quality_scorecard = compute_data_quality_scorecard(df)

    # Sales distribution buckets
    buckets = pd.cut(
        df["Sales"],
        bins=[-0.01, 100, 250, 500, 1000, float("inf")],
        labels=["0 - 100", "101 - 250", "251 - 500", "501 - 1,000", "Above 1,000"],
    )
    sales_dist = [{"bucket": str(k), "count": int(v)} for k, v in buckets.value_counts(sort=False).items()]

    prod_cat = df.groupby("Product_Name")["Category"].first()
    top10_df = top10_df.copy()
    top10_df["Category"] = top10_df["Product_Name"].map(prod_cat)

    # Dynamic executive insights
    insights = []
    if not cat_df.empty:
        top_cat = cat_df.iloc[0]
        msg = f"Top revenue category is {top_cat['Category']} ({top_cat['Total_Revenue']:,.0f}, {top_cat['Revenue_Share_Pct']:.1f}% share)."
        if "Profit_Margin_Pct" in cat_df.columns:
            best_m = cat_df.sort_values("Profit_Margin_Pct", ascending=False).iloc[0]
            msg += f" Highest margin category is {best_m['Category']} ({best_m['Profit_Margin_Pct']:.2f}%)."
        insights.append({"tone": "good", "title": "Category Leadership", "text": msg})

    if not reg_df.empty:
        top_reg = reg_df.iloc[0]
        msg = f"{top_reg['Region']} leads regional revenue at {top_reg['Total_Revenue']:,.0f} ({top_reg['Revenue_Share_Pct']:.1f}% share)."
        if "Profit_Margin_Pct" in reg_df.columns and len(reg_df) > 1:
            best_r = reg_df.sort_values("Profit_Margin_Pct", ascending=False).iloc[0]
            msg += f" Strongest profitability is {best_r['Region']} ({best_r['Profit_Margin_Pct']:.2f}% margin)."
        insights.append({"tone": "info", "title": "Regional Performance", "text": msg})

    if simulation.get("available"):
        insights.append({
            "tone": "good" if simulation["profit_recovered"] > 0 else "info",
            "title": f"What-If Cap at {simulation['cap_pct']:.0f}% Discount",
            "text": (
                f"Capping discounts at {simulation['cap_pct']:.0f}% could recover +{simulation['profit_recovered']:,.0f} in net profit, "
                f"lifting margin from {simulation['current_margin_pct']:.2f}% to {simulation['projected_margin_pct']:.2f}% "
                f"and eliminating {simulation['losses_eliminated']:,} loss-making items."
            ),
        })

    if not subcat_df.empty and "Total_Profit" in subcat_df.columns:
        worst_sub = subcat_df.sort_values("Total_Profit").iloc[0]
        if worst_sub["Total_Profit"] < 0:
            insights.append({
                "tone": "bad",
                "title": "Unprofitable Sub-Category Watch",
                "text": f"{worst_sub['Sub_Category']} ({worst_sub['Category']}) is generating a net loss of {worst_sub['Total_Profit']:,.0f} ({worst_sub['Profit_Margin_Pct']:.2f}% margin).",
            })

    if not rfm_summary_df.empty:
        at_risk = rfm_summary_df[rfm_summary_df["RFM_Segment"] == "At Risk"]
        if not at_risk.empty:
            ar = at_risk.iloc[0]
            insights.append({
                "tone": "bad",
                "title": "Customer Retention Opportunity (RFM)",
                "text": f"{int(ar['Customers'])} 'At Risk' customers represent {ar['Revenue_Share_Pct']:.1f}% of revenue ({ar['Total_Revenue']:,.0f}) with avg {ar['Avg_Recency_Days']:.0f} days since last purchase.",
            })

    return {
        "empty": False,
        "hasProfit": "Profit" in df.columns,
        "hasDiscount": "Discount" in df.columns,
        "filtersMeta": filters_meta,
        "kpis": kpis,
        "customerSummary": cust_summary,
        "categories": _clean_records(cat_df),
        "subcategories": _clean_records(subcat_df),
        "regions": _clean_records(reg_df),
        "countries": _clean_records(country_df),
        "segments": _clean_records(seg_df),
        "topProducts": _clean_records(top10_df),
        "topCustomers": _clean_records(top_cust_df),
        "monthly": _clean_records(monthly_df),
        "yearly": _clean_records(yearly_df),
        "discountBands": _clean_records(disc_df),
        "salesDistribution": sales_dist,
        "statistics": _clean_records(stats_df),
        "correlation": {
            "labels": list(corr_df.columns),
            "matrix": corr_df.values.tolist(),
        } if not corr_df.empty else {"labels": [], "matrix": []},
        "simulation": simulation,
        "forecast": forecast,
        "rfmSummary": _clean_records(rfm_summary_df),
        "rfmCustomers": _clean_records(rfm_customers_df.head(150)),
        "marketBasket": _clean_records(basket_subcat_df),
        "anomalies": anomalies,
        "abcPareto": abc_pareto,
        "cohortClv": cohort_clv,
        "yoyDeltas": yoy_deltas,
        "qualityScorecard": quality_scorecard,
        "insights": insights,
        "sqlPresets": sql_presets,
        "vizFiles": viz_files,
    }


class DashboardHandler(BaseHTTPRequestHandler):
    def _send_bytes(self, status: int, data: bytes, content_type: str, download_name: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, obj: dict) -> None:
        self._send_bytes(status, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/health":
            self._send_json(200, {"status": "ok", "service": "retail-sales-insights-dashboard"})
            return

        if path in ("/", "/index.html"):
            if not DASHBOARD_HTML.exists():
                self._send_bytes(404, b"dashboard/index.html not found", "text/plain")
                return
            self._send_bytes(200, DASHBOARD_HTML.read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/data":
            try:
                self._send_json(200, build_dashboard_payload(params))
            except Exception as err:
                self._send_json(500, {"error": str(err)})
            return

        if path == "/api/simulate":
            try:
                _, df = get_filtered_dataframe(params)
                cap_pct = float(params.get("cap", ["20"])[0] or 20.0)
                self._send_json(200, simulate_discount_cap(df, max_discount_pct=cap_pct))
            except Exception as err:
                self._send_json(400, {"error": str(err)})
            return

        if path == "/api/export/csv":
            try:
                _, df = get_filtered_dataframe(params)
                csv_bytes = df.to_csv(index=False).encode("utf-8")
                self._send_bytes(200, csv_bytes, "text/csv; charset=utf-8", "retail_sales_filtered.csv")
            except Exception as err:
                self._send_json(500, {"error": str(err)})
            return

        if path == "/api/export/excel":
            try:
                _, df = get_filtered_dataframe(params)
                xlsx_bytes = generate_excel_report_bytes(df)
                self._send_bytes(
                    200,
                    xlsx_bytes,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    "Retail_Sales_Executive_Report.xlsx",
                )
            except Exception as err:
                self._send_json(500, {"error": str(err)})
            return

        if path.startswith("/visualizations/"):
            fname = Path(path).name
            target = VIZ_DIR / fname
            if target.exists() and target.suffix.lower() == ".png":
                self._send_bytes(200, target.read_bytes(), "image/png")
            else:
                self._send_bytes(404, b"Chart not found", "text/plain")
            return

        self._send_bytes(404, b"Not Found", "text/plain")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/api/ask":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 10_000:
                    self._send_json(400, {"error": "Invalid question payload."})
                    return
                body = json.loads(self.rfile.read(length).decode("utf-8", errors="replace"))
                question = body.get("question", "")
                sql_query, explanation = translate_question_to_sql(question)
                sql_res = execute_readonly_sql(sql_query)
                self._send_json(200, {
                    "question": question,
                    "explanation": explanation,
                    "sql": sql_query,
                    **sql_res,
                })
            except Exception as err:
                self._send_json(400, {"error": str(err)})
            return

        if parsed.path == "/api/sql":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 100_000:
                    self._send_json(400, {"error": "Invalid SQL payload size."})
                    return
                body = json.loads(self.rfile.read(length).decode("utf-8", errors="replace"))
                result = execute_readonly_sql(body.get("sql", ""))
                self._send_json(200, result)
            except Exception as err:
                self._send_json(400, {"error": str(err)})
            return

        if parsed.path == "/api/upload":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_UPLOAD_BYTES:
                    self._send_json(400, {"error": "Invalid upload size."})
                    return

                filename = Path(self.headers.get("X-Filename", "uploaded_dataset.csv")).name
                ext = Path(filename).suffix.lower()
                if ext not in (".csv", ".tsv", ".xlsx", ".xls", ".json"):
                    self._send_json(400, {"error": f"Unsupported file type '{ext}'."})
                    return

                raw_bytes = self.rfile.read(length)
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_file = Path(tmp) / filename
                    tmp_file.write_bytes(raw_bytes)
                    result = run_full_pipeline(input_path=tmp_file, verbose_sql=False)

                self._send_json(200, {
                    "ok": True,
                    "filename": filename,
                    "cleanedRows": result["clean_report"]["cleaned_rows"],
                    "charts": result["charts"],
                })
            except Exception as err:
                self._send_json(400, {"error": str(err)})
            return

        self._send_json(404, {"error": "Not Found"})


def main() -> None:
    if not DEFAULT_CLEANED_FILE.exists() or not DB_PATH.exists():
        run_full_pipeline(verbose_sql=False)

    server = ThreadingHTTPServer((HOST, PORT), DashboardHandler)
    display_host = "127.0.0.1" if HOST == "0.0.0.0" else HOST
    url = f"http://{display_host}:{PORT}/"
    print(f"Retail Sales Insights Advanced Dashboard running at http://{HOST}:{PORT}/", flush=True)
    print(f"Data source : {DEFAULT_CLEANED_FILE}", flush=True)
    print(f"SQLite DB   : {DB_PATH}", flush=True)
    print("Press Ctrl+C to stop.", flush=True)

    if "--no-browser" not in sys.argv and not IS_CLOUD:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
