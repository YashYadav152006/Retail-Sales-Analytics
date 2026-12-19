"""
data_cleaning.py
----------------
Adaptive data cleaning pipeline that works on EuroMart Stores as well as any
user-provided retail sales dataset (.csv, .tsv, .xlsx, .xls, .json).

Features:
- Auto-detects common retail column aliases (e.g., Revenue -> Sales, Invoice -> Order_ID)
- Cleans currency symbols ($, €, £, ₹, commas) and normalizes discount percentages
- Handles missing optional columns gracefully without fabricating Profit or Discount
- Removes justified exact duplicates and invalid sales/quantity/date records
- Engineers calendar & financial columns and saves to data/processed/cleaned_retail_sales.csv
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd

try:
    from src.data_loader import (
        DEFAULT_CLEANED_FILE,
        PROCESSED_DATA_DIR,
        load_raw_data,
    )
except ImportError:
    from data_loader import (
        DEFAULT_CLEANED_FILE,
        PROCESSED_DATA_DIR,
        load_raw_data,
    )


# Normalized alias map: lowercase alphanumeric keys -> canonical column names
COLUMN_ALIASES: dict[str, list[str]] = {
    "Order_ID": [
        "orderid", "transactionid", "invoiceid", "invoiceno", "invoicenumber",
        "invoice", "ordernumber", "orderno", "billno", "receiptid", "txnid",
    ],
    "Order_Date": [
        "orderdate", "date", "transactiondate", "invoicedate", "purchasedate",
        "saledate", "salesdate", "orderdt", "createdat",
    ],
    "Customer_Name": [
        "customername", "customer", "clientname", "client", "buyer", "buyername",
        "customerid", "accountname",
    ],
    "Country": ["country", "nation", "countryregion"],
    "State": ["state", "province", "stateprovince", "territory"],
    "City": ["city", "town", "location", "storecity"],
    "Region": ["region", "zone", "market", "area", "salesregion", "district"],
    "Segment": ["segment", "customersegment", "customertype", "channel", "saleschannel"],
    "Ship_Mode": ["shipmode", "shippingmode", "deliverymode", "shipping", "deliverytype"],
    "Category": ["category", "productcategory", "department", "dept", "group", "itemcategory"],
    "Sub_Category": ["subcategory", "subcat", "productline", "producttype", "itemtype"],
    "Product_Name": [
        "productname", "product", "itemname", "item", "description",
        "productdescription", "sku", "skuname",
    ],
    "Sales": [
        "sales", "revenue", "totalsales", "totalrevenue", "amount", "totalamount",
        "netsales", "grosssales", "totalprice", "total", "saleamount", "salesamount",
    ],
    "Profit": ["profit", "netprofit", "earnings", "grossprofit", "netincome"],
    "Quantity": ["quantity", "qty", "units", "unitssold", "itemcount", "orderqty"],
    "Discount": ["discount", "discountpct", "discountrate", "discountpercent", "rebate"],
    "Unit_Price_Raw": ["unitprice", "price", "itemprice", "sellingprice", "rate"],
    "Feedback": ["feedback", "customerfeedback", "review", "satisfied"],
}

OPTIONAL_TEXT_DEFAULTS = {
    "Customer_Name": "Unknown Customer",
    "Country": "Not Specified",
    "State": "Not Specified",
    "City": "Not Specified",
    "Region": "All Regions",
    "Segment": "General",
    "Ship_Mode": "Standard",
    "Category": "General",
    "Sub_Category": "General",
    "Product_Name": "Unnamed Product",
}


def _norm_key(col_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(col_name).strip().lower())


def standardize_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Auto-map user column names to the canonical retail schema using COLUMN_ALIASES.
    Preserves any extra unmapped columns cleanly with underscores.
    """
    cleaned = df.copy()
    rename_map = {}
    used_targets = set()

    for orig in cleaned.columns:
        nk = _norm_key(orig)
        matched_target = None
        for canonical, aliases in COLUMN_ALIASES.items():
            if nk in aliases and canonical not in used_targets:
                matched_target = canonical
                break

        if matched_target:
            rename_map[orig] = matched_target
            used_targets.add(matched_target)
        else:
            safe = re.sub(r"[^A-Za-z0-9]+", "_", str(orig).strip()).strip("_") or "Column"
            rename_map[orig] = safe

    cleaned = cleaned.rename(columns=rename_map)
    return cleaned, rename_map


def _parse_numeric_series(series: pd.Series) -> pd.Series:
    """Convert strings containing currency symbols ($, €, £, ₹), commas, or % to floats."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    stripped = (
        series.astype("string")
        .str.replace(r"[,$€£₹%\s]", "", regex=True)
        .str.replace(r"^\((.+)\)$", r"-\1", regex=True)
    )
    return pd.to_numeric(stripped, errors="coerce")


def ensure_minimum_retail_schema(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """
    Ensure required fields exist or can be derived honestly:
    - Order_Date is required.
    - Sales is required (or derived from Unit_Price_Raw * Quantity if both exist).
    - Missing Order_ID generates sequential ORD-00001 IDs.
    - Missing Quantity defaults to 1.
    - Missing optional text dimensions receive clean placeholder labels.
    - Missing Profit or Discount are NEVER fabricated; downstream modules adapt automatically.
    """
    cleaned = df.copy()
    notes: list[str] = []

    if "Order_Date" not in cleaned.columns:
        raise ValueError(
            "Dataset must include a date column (e.g., Order Date, Date, Invoice Date). "
            f"Found columns: {list(cleaned.columns)}"
        )

    if "Quantity" not in cleaned.columns:
        cleaned["Quantity"] = 1
        notes.append("Quantity column absent -> defaulted to 1 unit per transaction.")

    if "Sales" not in cleaned.columns:
        if "Unit_Price_Raw" in cleaned.columns:
            cleaned["Sales"] = _parse_numeric_series(cleaned["Unit_Price_Raw"]) * _parse_numeric_series(cleaned["Quantity"])
            notes.append("Sales column absent -> calculated as Unit_Price * Quantity.")
        else:
            raise ValueError(
                "Dataset must include a Sales/Revenue/Amount column (or Unit Price + Quantity). "
                f"Found columns: {list(cleaned.columns)}"
            )

    if "Order_ID" not in cleaned.columns:
        cleaned["Order_ID"] = [f"ORD-{i:05d}" for i in range(1, len(cleaned) + 1)]
        notes.append("Order_ID column absent -> generated sequential IDs (ORD-00001...).")

    for col, default_val in OPTIONAL_TEXT_DEFAULTS.items():
        if col not in cleaned.columns:
            cleaned[col] = default_val
            notes.append(f"Optional column '{col}' absent -> populated with '{default_val}'.")

    return cleaned, notes


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim accidental leading/trailing whitespace from all text columns."""
    cleaned = df.copy()
    text_cols = cleaned.select_dtypes(include=["object", "string"]).columns
    for col in text_cols:
        cleaned[col] = cleaned[col].astype("string").str.strip()
    return cleaned


def handle_missing_values(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Handle missing values transparently:
    - Drop rows missing Order_Date or Sales.
    - Fill missing numeric values (Quantity, Discount, Profit if present) with column median.
    - Fill missing text values with 'Unknown'.
    """
    cleaned = df.copy()
    missing_before = int(cleaned.isna().sum().sum())

    critical_cols = [c for c in ["Order_ID", "Order_Date", "Sales"] if c in cleaned.columns]
    rows_before = len(cleaned)
    cleaned = cleaned.dropna(subset=critical_cols)
    dropped_critical = rows_before - len(cleaned)

    filled_numeric = 0
    for col in cleaned.select_dtypes(include="number").columns:
        null_count = int(cleaned[col].isna().sum())
        if null_count > 0:
            cleaned[col] = cleaned[col].fillna(cleaned[col].median())
            filled_numeric += null_count

    filled_text = 0
    for col in cleaned.select_dtypes(include=["object", "string"]).columns:
        null_count = int(cleaned[col].isna().sum())
        if null_count > 0:
            cleaned[col] = cleaned[col].fillna("Unknown")
            filled_text += null_count

    info = {
        "missing_before": missing_before,
        "dropped_critical_rows": dropped_critical,
        "filled_numeric_cells": filled_numeric,
        "filled_text_cells": filled_text,
        "missing_after": int(cleaned.isna().sum().sum()),
    }
    return cleaned, info


def remove_exact_duplicates(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Remove exact duplicate rows where every column matches identically."""
    before = len(df)
    cleaned = df.drop_duplicates(keep="first").reset_index(drop=True)
    removed = before - len(cleaned)
    return cleaned, removed


def validate_and_cast_types(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """
    Cast columns to proper analytics types and drop invalid rows:
    - Order_Date -> datetime64
    - Sales -> float (> 0)
    - Quantity -> int (> 0)
    - Discount (if present) -> float normalized to [0, 1]
    - Profit (if present) -> float (negative losses retained)
    """
    cleaned = df.copy()
    cleaned["Order_Date"] = pd.to_datetime(cleaned["Order_Date"], errors="coerce", format="mixed")
    cleaned["Sales"] = _parse_numeric_series(cleaned["Sales"]).astype(float)
    cleaned["Quantity"] = _parse_numeric_series(cleaned["Quantity"]).round().astype("Int64")

    invalid_mask = cleaned["Order_Date"].isna() | cleaned["Sales"].isna() | (cleaned["Sales"] <= 0) | cleaned["Quantity"].isna() | (cleaned["Quantity"] <= 0)

    has_profit = "Profit" in cleaned.columns
    if has_profit:
        cleaned["Profit"] = _parse_numeric_series(cleaned["Profit"]).astype(float)
        invalid_mask |= cleaned["Profit"].isna()

    has_discount = "Discount" in cleaned.columns
    if has_discount:
        cleaned["Discount"] = _parse_numeric_series(cleaned["Discount"]).astype(float)
        # If dataset stored discounts as 0-100 percentages (e.g., 15 instead of 0.15), normalize to 0-1
        if cleaned["Discount"].max(skipna=True) > 1.0 and cleaned["Discount"].max(skipna=True) <= 100.0:
            cleaned["Discount"] = cleaned["Discount"] / 100.0
        invalid_mask |= cleaned["Discount"].isna() | (cleaned["Discount"] < 0) | (cleaned["Discount"] > 1)

    if "Feedback" in cleaned.columns:
        cleaned["Feedback"] = cleaned["Feedback"].astype(bool)

    invalid_rows = int(invalid_mask.sum())
    cleaned = cleaned.loc[~invalid_mask].copy()
    cleaned["Quantity"] = cleaned["Quantity"].astype(int)

    if cleaned.empty:
        raise ValueError("No valid rows remained after cleaning. Check Order_Date and Sales values.")

    validation = {
        "invalid_rows_removed": invalid_rows,
        "has_profit": has_profit,
        "has_discount": has_discount,
        "loss_making_rows_retained": int((cleaned["Profit"] < 0).sum()) if has_profit else 0,
        "date_min": str(cleaned["Order_Date"].min().date()),
        "date_max": str(cleaned["Order_Date"].max().date()),
    }
    return cleaned, validation


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar and financial helper columns for EDA, SQL, and Power BI."""
    cleaned = df.copy()
    cleaned["Order_Year"] = cleaned["Order_Date"].dt.year
    cleaned["Order_Month"] = cleaned["Order_Date"].dt.month
    cleaned["Order_Month_Name"] = cleaned["Order_Date"].dt.month_name()
    cleaned["Order_Year_Month"] = cleaned["Order_Date"].dt.strftime("%Y-%m")
    cleaned["Order_Quarter"] = "Q" + cleaned["Order_Date"].dt.quarter.astype(str)
    cleaned["Unit_Price"] = (cleaned["Sales"] / cleaned["Quantity"]).round(2)
    if "Profit" in cleaned.columns:
        cleaned["Profit_Margin_Pct"] = ((cleaned["Profit"] / cleaned["Sales"]) * 100).round(2)
    return cleaned


def clean_retail_data(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run the complete adaptive cleaning pipeline and return (cleaned_df, report)."""
    report = {"raw_rows": len(raw_df), "raw_columns": raw_df.shape[1]}

    df, rename_map = standardize_columns(raw_df)
    df, schema_notes = ensure_minimum_retail_schema(df)
    df = clean_text_columns(df)
    df, missing_info = handle_missing_values(df)
    df, duplicates_removed = remove_exact_duplicates(df)
    df, validation_info = validate_and_cast_types(df)
    df = add_derived_features(df)
    df = df.sort_values(["Order_Date", "Order_ID"]).reset_index(drop=True)

    report.update(missing_info)
    report["duplicates_removed"] = duplicates_removed
    report.update(validation_info)
    report["schema_notes"] = schema_notes
    report["column_mapping"] = rename_map
    report["cleaned_rows"] = len(df)
    report["cleaned_columns"] = df.shape[1]
    return df, report


def run_cleaning_pipeline(
    raw_path: str | Path | None = None,
    sheet_name: str | None = None,
    output_path: str | Path = DEFAULT_CLEANED_FILE,
) -> tuple[pd.DataFrame, dict]:
    """Load raw data (any supported format), clean it, and save to data/processed/."""
    raw_df = load_raw_data(raw_path, sheet_name=sheet_name)
    cleaned_df, report = clean_retail_data(raw_df)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(output_path, index=False, encoding="utf-8")
    report["output_file"] = str(output_path)
    return cleaned_df, report


if __name__ == "__main__":
    _, summary = run_cleaning_pipeline()
    print("=" * 60)
    print("ADAPTIVE DATA CLEANING PIPELINE COMPLETED")
    print("=" * 60)
    for k, v in summary.items():
        if k not in ("column_mapping",):
            print(f"  {k:28s}: {v}")
