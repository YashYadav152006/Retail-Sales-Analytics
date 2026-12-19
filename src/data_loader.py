"""
data_loader.py
--------------
Universal dataset loader for Retail Sales Insights & Business Performance Dashboard.
Supports .csv, .tsv, .xlsx, .xls, and .json files and automatically detects the
primary transaction sheet in multi-sheet Excel workbooks.
"""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

SUPPORTED_EXTENSIONS = (".csv", ".tsv", ".xlsx", ".xls", ".json")
DEFAULT_RAW_FILE = RAW_DATA_DIR / "Capstone1C_EuroMart Stores-1.xlsx"
DEFAULT_CLEANED_FILE = PROCESSED_DATA_DIR / "cleaned_retail_sales.csv"


def find_default_raw_file(raw_dir: Path = RAW_DATA_DIR) -> Path:
    """Return the default EuroMart file if present, else the newest supported file in data/raw/."""
    if DEFAULT_RAW_FILE.exists():
        return DEFAULT_RAW_FILE
    candidates = [
        p for p in raw_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    if not candidates:
        raise FileNotFoundError(
            f"No supported dataset ({', '.join(SUPPORTED_EXTENSIONS)}) found in {raw_dir}."
        )
    return max(candidates, key=lambda p: p.stat().st_mtime)


def detect_best_excel_sheet(path: Path) -> str:
    """
    Pick the main transactional sheet in an Excel workbook automatically:
    1. Prefer standard transaction sheet names ('Order Data', 'Orders', 'Sales', 'Transactions', 'Data').
    2. Otherwise choose the sheet with the largest number of cells (rows * cols),
       ignoring tiny pivot/summary tabs.
    """
    xl = pd.ExcelFile(path)
    if len(xl.sheet_names) == 1:
        return xl.sheet_names[0]

    preferred = {"order data", "orders", "sales", "sales data", "transactions", "data"}
    for name in xl.sheet_names:
        if name.strip().lower() in preferred:
            return name

    best_sheet = xl.sheet_names[0]
    best_score = -1
    for name in xl.sheet_names:
        df_probe = pd.read_excel(path, sheet_name=name)
        score = df_probe.shape[0] * df_probe.shape[1]
        if score > best_score:
            best_score = score
            best_sheet = name
    return best_sheet


def load_raw_data(file_path: str | Path | None = None, sheet_name: str | None = None) -> pd.DataFrame:
    """
    Load any supported raw retail dataset (.csv, .tsv, .xlsx, .xls, .json).
    Automatically detects encoding for CSV/TSV and selects the transaction sheet for Excel.
    """
    path = Path(file_path) if file_path else find_default_raw_file()
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset not found at: {path}")

    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        chosen_sheet = sheet_name if sheet_name is not None else detect_best_excel_sheet(path)
        df = pd.read_excel(path, sheet_name=chosen_sheet)
    elif suffix in (".csv", ".tsv"):
        sep = "\t" if suffix == ".tsv" else ","
        df = None
        for enc in ("utf-8", "utf-8-sig", "latin1", "cp1252"):
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        if df is None:
            raise ValueError(f"Could not decode text file {path} with standard encodings.")
    elif suffix == ".json":
        try:
            df = pd.read_json(path)
        except ValueError:
            df = pd.read_json(path, lines=True)
    else:
        raise ValueError(
            f"Unsupported file format '{suffix}'. Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )

    return df


def load_cleaned_data(file_path: str | Path = DEFAULT_CLEANED_FILE) -> pd.DataFrame:
    """Load the cleaned dataset from data/processed/ with Order_Date parsed as datetime."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at: {path}. Run src/data_cleaning.py or run_pipeline.py first."
        )

    df = pd.read_csv(path, parse_dates=["Order_Date"])
    return df


def get_dataset_overview(df: pd.DataFrame) -> dict:
    """Return a concise summary dictionary of shape, missing values, duplicates, and columns."""
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "total_missing_values": int(df.isna().sum().sum()),
        "exact_duplicate_rows": int(df.duplicated().sum()),
    }


if __name__ == "__main__":
    raw_df = load_raw_data()
    summary = get_dataset_overview(raw_df)
    print("Raw Dataset Loaded Successfully:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
