"""
Automated Unit & Integration Test Suite for Retail Sales Insights
Run with:
    python -m unittest discover -s tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import DEFAULT_CLEANED_FILE, load_cleaned_data, load_raw_data
from src.data_cleaning import clean_retail_data
from src.analysis import (
    compute_correlation_matrix,
    compute_overall_kpis,
    compute_statistical_summary,
    discount_impact_analysis,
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
from sql.setup_database import build_sqlite_database, execute_and_verify_queries
import dashboard


class TestRetailAnalyticsPlatform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = load_cleaned_data(DEFAULT_CLEANED_FILE)

    def test_01_cleaned_dataset_integrity(self):
        self.assertEqual(self.df.shape, (8045, 24))
        self.assertEqual(int(self.df.isna().sum().sum()), 0)
        self.assertEqual(int(self.df.duplicated().sum()), 0)
        self.assertTrue((self.df["Sales"] > 0).all())
        self.assertTrue((self.df["Quantity"] > 0).all())

    def test_02_adaptive_cleaning_on_custom_schema(self):
        custom_csv = (
            "Invoice_No,Date,Item,Dept,Zone,Revenue,Qty,Buyer\n"
            'INV-1,2025-01-10,Laptop,Tech,East,"$1,200.00",1,Aarav\n'
            'INV-1,2025-01-10,Laptop,Tech,East,"$1,200.00",1,Aarav\n'  # exact duplicate
            "INV-2,2025-02-15,Chair,Home,West,$350.50,2,Meera\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "custom.csv"
            p.write_text(custom_csv, encoding="utf-8")
            raw = load_raw_data(p)
            cleaned, report = clean_retail_data(raw)
            self.assertEqual(report["duplicates_removed"], 1)
            self.assertEqual(len(cleaned), 2)
            self.assertNotIn("Profit", cleaned.columns)
            self.assertAlmostEqual(float(cleaned["Sales"].sum()), 1550.50, places=2)

    def test_03_core_kpis_and_statistics(self):
        kpis = compute_overall_kpis(self.df)
        self.assertEqual(kpis["total_revenue"], 2348361.0)
        self.assertEqual(kpis["total_profit"], 283202.0)
        self.assertEqual(kpis["total_orders"], 4117)
        self.assertAlmostEqual(kpis["average_order_value"], 570.41, places=2)

        stats = compute_statistical_summary(self.df)
        sales_row = stats[stats["Metric"] == "Sales"].iloc[0]
        self.assertEqual(sales_row["Median"], 117.0)
        self.assertEqual(sales_row["IQR"], 265.0)
        self.assertEqual(sales_row["Outlier_Count"], 876)

        corr = compute_correlation_matrix(self.df)
        self.assertLess(corr.loc["Discount", "Profit_Margin_Pct"], -0.75)

    def test_04_sqlite_3nf_parity_and_readonly_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_db = Path(tmp) / "test.db"
            counts = build_sqlite_database(DEFAULT_CLEANED_FILE, tmp_db)
            self.assertEqual(counts["orders"], 4117)
            self.assertEqual(counts["order_items"], 8045)
            execute_and_verify_queries(DEFAULT_CLEANED_FILE, tmp_db, verbose=False)

        # Verify write blocking on live SQL playground
        for forbidden in ["DROP TABLE orders;", "DELETE FROM order_items;", "UPDATE orders SET ship_mode='X';"]:
            with self.assertRaises(ValueError):
                dashboard.execute_readonly_sql(forbidden)

    def test_05_what_if_discount_simulator(self):
        sim = simulate_discount_cap(self.df, max_discount_pct=20.0)
        self.assertTrue(sim["available"])
        self.assertEqual(sim["affected_items"], 1426)
        self.assertGreater(sim["profit_recovered"], 100000.0)
        self.assertGreater(sim["projected_margin_pct"], sim["current_margin_pct"])

    def test_06_sales_forecast_and_anomalies(self):
        fc = forecast_monthly_sales(self.df, horizon=6)
        self.assertTrue(fc["available"])
        self.assertEqual(len(fc["forecast"]), 6)
        self.assertGreater(fc["total_forecast_revenue"], 0)

        anoms = detect_anomalies(self.df, top_n=10)
        self.assertGreater(anoms["total_flagged"], 0)
        self.assertEqual(len(anoms["transaction_anomalies"]), 10)

    def test_07_rfm_and_market_basket(self):
        rfm_sum, rfm_cust = compute_rfm_segmentation(self.df)
        self.assertEqual(int(rfm_sum["Customers"].sum()), 792)
        self.assertEqual(len(rfm_cust), 792)

        basket = compute_market_basket(self.df, item_col="Sub_Category", top_n=10)
        self.assertEqual(len(basket), 10)
        self.assertGreater(int(basket.iloc[0]["Co_Orders"]), 50)

    def test_08_pro_abc_pareto_cohort_clv_yoy_quality(self):
        abc = compute_abc_pareto(self.df)
        self.assertTrue(abc["available"])
        self.assertEqual(len(abc["classes"]), 3)
        self.assertAlmostEqual(sum(c["Revenue_Share_Pct"] for c in abc["classes"]), 100.0, delta=0.1)

        cohort = compute_cohort_and_clv(self.df)
        self.assertTrue(cohort["available"])
        self.assertEqual(len(cohort["cohorts"]), 4)
        self.assertEqual(len(cohort["clv_by_segment"]), 3)

        yoy = compute_yoy_deltas(self.df, {"year": ["2014"]})
        self.assertTrue(yoy["available"])
        self.assertEqual(yoy["label"], "2014 vs 2013")
        self.assertAlmostEqual(yoy["revenue_pct"], 19.82, places=1)

        dq = compute_data_quality_scorecard(self.df)
        self.assertGreaterEqual(dq["score"], 95.0)
        self.assertIn(dq["grade"], ("A+", "A"))

    def test_09_ask_your_data_and_excel_export(self):
        for q in [
            "Top 5 countries by profit",
            "Worst 5 loss countries",
            "Loss-making subcategories",
            "2014 monthly sales",
            "Average order value by segment",
        ]:
            sql, expl = translate_question_to_sql(q)
            res = dashboard.execute_readonly_sql(sql)
            self.assertGreater(res["rowCount"], 0, f"Empty result for: {q}")
            self.assertTrue(expl)

        xlsx = generate_excel_report_bytes(self.df)
        self.assertEqual(xlsx[:2], b"PK")
        self.assertGreater(len(xlsx), 10000)

    def test_10_dashboard_full_json_payload(self):
        payload = dashboard.build_dashboard_payload({"horizon": ["6"], "cap": ["20"]})
        serialized = json.dumps(payload)
        self.assertIn("abcPareto", payload)
        self.assertIn("cohortClv", payload)
        self.assertIn("yoyDeltas", payload)
        self.assertIn("qualityScorecard", payload)
        self.assertGreater(len(serialized), 50000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
