import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import DEFAULT_CLEANED_FILE, find_default_raw_file
from src.data_cleaning import run_cleaning_pipeline
from src.analysis import compute_overall_kpis, compute_statistical_summary
from src.visualization import VIZ_DIR, generate_all_visualizations
from sql.setup_database import DB_PATH, build_sqlite_database, execute_and_verify_queries


def run_full_pipeline(
    input_path: str | Path | None = None,
    sheet_name: str | None = None,
    cleaned_csv: str | Path = DEFAULT_CLEANED_FILE,
    db_path: str | Path = DB_PATH,
    viz_dir: str | Path = VIZ_DIR,
    verbose_sql: bool = False,
) -> dict:
    """Execute Cleaning -> EDA & Statistics -> SQLite DB & Queries -> Charts."""
    source_file = Path(input_path) if input_path else find_default_raw_file()
    print("=" * 70)
    print(f"RUNNING UNIVERSAL RETAIL ANALYTICS PIPELINE ON: {source_file.name}")
    print("=" * 70)

    # 1. Data Cleaning
    cleaned_df, clean_report = run_cleaning_pipeline(
        raw_path=source_file,
        sheet_name=sheet_name,
        output_path=cleaned_csv,
    )
    print(f"\n[1/4] Data Cleaning Complete -> {clean_report['cleaned_rows']:,} rows x {clean_report['cleaned_columns']} cols")
    print(f"      Date Range: {clean_report['date_min']} to {clean_report['date_max']} | Duplicates Removed: {clean_report['duplicates_removed']}")
    if clean_report["schema_notes"]:
        print("      Schema Adaptations:")
        for note in clean_report["schema_notes"]:
            print(f"        - {note}")

    # 2. EDA & Statistics
    kpis = compute_overall_kpis(cleaned_df)
    stats_df = compute_statistical_summary(cleaned_df)
    print("\n[2/4] Exploratory & Statistical Analysis Complete")
    print(f"      Total Revenue : {kpis['total_revenue']:,.2f}")
    if kpis["total_profit"] is not None:
        print(f"      Total Profit  : {kpis['total_profit']:,.2f} ({kpis['profit_margin_pct']:.2f}% margin)")
    else:
        print("      Total Profit  : Not available in source dataset")
    print(f"      Total Orders  : {kpis['total_orders']:,} | AOV: {kpis['average_order_value']:,.2f}")
    print("\n      Statistical Summary:")
    print(stats_df[["Metric", "Mean", "Median", "Std_Dev", "IQR", "Outlier_Count"]].to_string(index=False))

    # 3. SQLite Database & 10 Queries Verification
    table_counts = build_sqlite_database(cleaned_csv=cleaned_csv, db_path=db_path)
    execute_and_verify_queries(cleaned_csv=cleaned_csv, db_path=db_path, verbose=verbose_sql)
    print(f"\n[3/4] SQLite 3NF Database Verified -> {db_path}")
    print("      Tables:", ", ".join(f"{t}={c:,}" for t, c in table_counts.items()))

    # 4. Visualizations
    chart_paths = generate_all_visualizations(cleaned_csv=cleaned_csv, out_dir=viz_dir)
    print(f"\n[4/4] Generated {len(chart_paths)} Charts -> {viz_dir}")
    for p in chart_paths:
        print(f"      - {p.name}")

    print("\n" + "=" * 70)
    print("END-TO-END PIPELINE SUCCEEDED!")
    print("=" * 70)
    return {
        "clean_report": clean_report,
        "kpis": kpis,
        "table_counts": table_counts,
        "charts": [p.name for p in chart_paths],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Retail Sales Insights pipeline on any retail dataset (.csv, .tsv, .xlsx, .xls, .json)."
    )
    parser.add_argument("--input", "-i", help="Path to any user retail dataset file (default: data/raw/ dataset)")
    parser.add_argument("--sheet", "-s", help="Optional Excel sheet name (auto-detected if omitted)")
    parser.add_argument("--show-sql", action="store_true", help="Print full output of all 10 SQL queries")
    args = parser.parse_args()

    run_full_pipeline(
        input_path=args.input,
        sheet_name=args.sheet,
        verbose_sql=args.show_sql,
    )


if __name__ == "__main__":
    main()
