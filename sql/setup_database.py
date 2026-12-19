"""
setup_database.py
-----------------
Universal SQLite builder & verifier.
Loads any cleaned retail CSV into the normalized 5-table 3NF database
(data/processed/retail_sales.db), runs all 10 queries from
sql/sales_analysis_queries.sql, and verifies exact parity with Pandas.
"""

from pathlib import Path
import sqlite3
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_CSV = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_sales.csv"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "retail_sales.db"
SCHEMA_SQL = PROJECT_ROOT / "sql" / "database_schema.sql"
QUERIES_SQL = PROJECT_ROOT / "sql" / "sales_analysis_queries.sql"


def build_sqlite_database(
    cleaned_csv: str | Path = CLEANED_CSV,
    db_path: str | Path = DB_PATH,
) -> dict:
    """Create tables from database_schema.sql and populate them from any cleaned retail CSV."""
    csv_path = Path(cleaned_csv)
    target_db = Path(db_path)

    if not csv_path.exists():
        raise FileNotFoundError(f"Cleaned CSV not found at {csv_path}")

    df = pd.read_csv(csv_path)
    has_profit = "Profit" in df.columns
    has_discount = "Discount" in df.columns
    has_feedback = "Feedback" in df.columns
    has_margin = "Profit_Margin_Pct" in df.columns

    target_db.parent.mkdir(parents=True, exist_ok=True)
    if target_db.exists():
        target_db.unlink()

    conn = sqlite3.connect(target_db)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))

        # 1. Insert unique (customer_name, segment)
        customers_df = (
            df[["Customer_Name", "Segment"]]
            .drop_duplicates()
            .sort_values(["Customer_Name", "Segment"])
            .reset_index(drop=True)
        )
        conn.executemany(
            "INSERT INTO customers (customer_name, segment) VALUES (?, ?)",
            customers_df.itertuples(index=False, name=None),
        )
        cust_map = {
            (name, seg): cid
            for cid, name, seg in conn.execute("SELECT customer_id, customer_name, segment FROM customers").fetchall()
        }

        # 2. Insert unique locations
        locations_df = (
            df[["Country", "State", "City", "Region"]]
            .drop_duplicates()
            .sort_values(["Region", "Country", "State", "City"])
            .reset_index(drop=True)
        )
        conn.executemany(
            "INSERT INTO locations (country, state, city, region) VALUES (?, ?, ?, ?)",
            locations_df.itertuples(index=False, name=None),
        )
        loc_map = {
            (country, state, city, region): loc_id
            for loc_id, country, state, city, region in conn.execute(
                "SELECT location_id, country, state, city, region FROM locations"
            ).fetchall()
        }

        # 3. Insert unique (product_name, category, sub_category)
        products_df = (
            df[["Product_Name", "Category", "Sub_Category"]]
            .drop_duplicates()
            .sort_values(["Product_Name", "Category", "Sub_Category"])
            .reset_index(drop=True)
        )
        conn.executemany(
            "INSERT INTO products (product_name, category, sub_category) VALUES (?, ?, ?)",
            products_df.itertuples(index=False, name=None),
        )
        prod_map = {
            (pname, cat, subcat): pid
            for pid, pname, cat, subcat in conn.execute(
                "SELECT product_id, product_name, category, sub_category FROM products"
            ).fetchall()
        }

        # 4. Insert unique orders
        orders_df = (
            df[["Order_ID", "Order_Date", "Ship_Mode", "Customer_Name", "Segment", "Country", "State", "City", "Region"]]
            .drop_duplicates(subset=["Order_ID"])
            .reset_index(drop=True)
        )
        order_rows = [
            (
                str(row.Order_ID),
                str(row.Order_Date)[:10],
                str(row.Ship_Mode),
                cust_map[(row.Customer_Name, row.Segment)],
                loc_map[(row.Country, row.State, row.City, row.Region)],
            )
            for row in orders_df.itertuples(index=False)
        ]
        conn.executemany(
            "INSERT INTO orders (order_id, order_date, ship_mode, customer_id, location_id) VALUES (?, ?, ?, ?, ?)",
            order_rows,
        )

        # 5. Insert all order line items (gracefully supports optional Profit/Discount/Feedback)
        item_rows = []
        for row in df.itertuples(index=False):
            profit_val = None if not has_profit or pd.isna(getattr(row, "Profit")) else float(getattr(row, "Profit"))
            disc_val = None if not has_discount or pd.isna(getattr(row, "Discount")) else float(getattr(row, "Discount"))
            fb_val = None if not has_feedback or pd.isna(getattr(row, "Feedback")) else (1 if bool(getattr(row, "Feedback")) else 0)
            margin_val = None if not has_margin or pd.isna(getattr(row, "Profit_Margin_Pct")) else float(getattr(row, "Profit_Margin_Pct"))
            item_rows.append((
                str(row.Order_ID),
                prod_map[(row.Product_Name, row.Category, row.Sub_Category)],
                float(row.Sales),
                profit_val,
                int(row.Quantity),
                disc_val,
                fb_val,
                float(row.Unit_Price),
                margin_val,
            ))

        conn.executemany(
            """
            INSERT INTO order_items (
                order_id, product_id, sales, profit, quantity,
                discount, feedback, unit_price, profit_margin_pct
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            item_rows,
        )
        conn.commit()

        return {
            table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ["customers", "locations", "products", "orders", "order_items"]
        }
    finally:
        conn.close()


def parse_named_queries(sql_path: Path = QUERIES_SQL) -> list[tuple[str, str]]:
    """Split sales_analysis_queries.sql into (query_title, sql_statement) pairs."""
    raw = sql_path.read_text(encoding="utf-8")
    blocks = raw.split("-- QUERY ")
    parsed = []
    for block in blocks[1:]:
        lines = block.splitlines()
        title = "QUERY " + lines[0].strip()
        stmt = "\n".join(lines[1:]).strip()
        if stmt:
            parsed.append((title, stmt))
    return parsed


def execute_and_verify_queries(
    cleaned_csv: str | Path = CLEANED_CSV,
    db_path: str | Path = DB_PATH,
    verbose: bool = True,
) -> dict:
    """Execute all 10 analytical queries and cross-check key totals against cleaned CSV."""
    conn = sqlite3.connect(db_path)
    try:
        queries = parse_named_queries(QUERIES_SQL)
        results = {}
        for idx, (title, sql_stmt) in enumerate(queries, start=1):
            res_df = pd.read_sql_query(sql_stmt, conn)
            results[idx] = res_df
            if verbose:
                print("\n" + "=" * 72)
                print(title)
                print("=" * 72)
                if len(res_df) > 12:
                    print(res_df.head(6).to_string(index=False))
                    print(f"  ... ({len(res_df)} total rows; showing first 6 & last 3) ...")
                    print(res_df.tail(3).to_string(index=False))
                else:
                    print(res_df.to_string(index=False))

        df = pd.read_csv(cleaned_csv)
        sql_rev = float(results[1].loc[0, "total_revenue"])
        sql_orders = int(results[2].loc[0, "total_orders"])
        sql_items = int(results[2].loc[0, "total_line_items"])
        sql_aov = float(results[8].loc[results[8]["segment"] == "ALL SEGMENTS (OVERALL)", "avg_order_value"].iloc[0])

        assert round(df["Sales"].sum(), 2) == sql_rev, f"Revenue mismatch: {sql_rev}"
        assert df["Order_ID"].nunique() == sql_orders, f"Orders mismatch: {sql_orders}"
        assert len(df) == sql_items, f"Items mismatch: {sql_items}"
        assert round(df["Sales"].sum() / df["Order_ID"].nunique(), 2) == sql_aov, f"AOV mismatch: {sql_aov}"

        if "Profit" in df.columns:
            sql_prof = float(results[1].loc[0, "total_profit"])
            assert round(df["Profit"].sum(), 2) == sql_prof, f"Profit mismatch: {sql_prof}"

        if verbose:
            print("\n" + "=" * 72)
            print("SQL vs PYTHON CROSS-VERIFICATION PASSED (100% EXACT MATCH)!")
            print("=" * 72)
        return results
    finally:
        conn.close()


if __name__ == "__main__":
    table_counts = build_sqlite_database()
    print("SQLite Database Created:", DB_PATH)
    print("Table Row Counts:")
    for tbl, cnt in table_counts.items():
        print(f"  {tbl:14s}: {cnt:,}")
    execute_and_verify_queries()
