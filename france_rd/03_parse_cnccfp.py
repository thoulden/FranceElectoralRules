"""
03_parse_cnccfp.py
Parse CNCCFP campaign account data.

Input: Raw CNCCFP data from data/raw/
Output: Cleaned campaign finance data in data/interim/cnccfp_clean.csv
"""

import os
import glob
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
os.makedirs(INTERIM_DIR, exist_ok=True)


def parse_simulated_cnccfp():
    """Parse simulated CNCCFP data."""
    path = os.path.join(RAW_DIR, "cnccfp_all_years_simulated.csv")
    if not os.path.exists(path):
        raise FileNotFoundError(f"CNCCFP data not found at {path}. Run 01_download_data.py first.")

    df = pd.read_csv(path, sep=";")
    print(f"  Loaded simulated CNCCFP data: {df.shape}")
    return df


def standardize_cnccfp(df):
    """Standardize CNCCFP data columns."""
    expected = [
        "year", "dept_code", "circo_num", "constituency_id",
        "nom", "prenom", "nuance",
        "depenses", "recettes", "plafond", "remboursement", "decision",
    ]

    # Keep only available expected columns
    keep = [c for c in expected if c in df.columns]
    df = df[keep].copy()

    # Ensure constituency_id
    if "constituency_id" not in df.columns:
        if "dept_code" in df.columns and "circo_num" in df.columns:
            df["constituency_id"] = (
                df["dept_code"].astype(str) + "-" +
                df["circo_num"].astype(str).str.zfill(2)
            )

    # Derive account_approved indicator
    if "decision" in df.columns:
        df["account_approved"] = df["decision"].str.lower().str.contains("approu").astype(int)
    else:
        df["account_approved"] = 1

    # Derive reimbursed indicator
    df["reimbursed"] = (df["remboursement"] > 0).astype(int)

    return df


def main():
    print("=" * 60)
    print("Parsing CNCCFP Campaign Finance Data")
    print("=" * 60)

    # Check for real CNCCFP files
    real_files = glob.glob(os.path.join(RAW_DIR, "cnccfp_*"))
    real_files = [f for f in real_files if "simulated" not in f]

    if real_files:
        print(f"\nFound {len(real_files)} real CNCCFP files")
        # Would parse real files here with encoding detection
        dfs = []
        for f in real_files:
            try:
                df = pd.read_csv(f, sep=";", encoding="latin-1", low_memory=False)
                dfs.append(df)
            except Exception as e:
                print(f"  Error reading {f}: {e}")
        if dfs:
            df_all = pd.concat(dfs, ignore_index=True)
        else:
            print("  Failed to parse real files. Using simulated.")
            df_all = parse_simulated_cnccfp()
    else:
        print("\nNo real CNCCFP data found. Using simulated data.")
        df_all = parse_simulated_cnccfp()

    # Standardize
    df_all = standardize_cnccfp(df_all)

    # Summary statistics
    print(f"\n  Total observations: {len(df_all)}")
    for year in sorted(df_all["year"].unique()):
        sub = df_all[df_all["year"] == year]
        print(f"\n  {year}:")
        print(f"    Candidates with accounts: {len(sub)}")
        print(f"    Account approved: {sub['account_approved'].mean():.1%}")
        print(f"    Mean expenditure: €{sub['depenses'].mean():,.0f}")
        print(f"    Mean reimbursement: €{sub['remboursement'].mean():,.0f}")
        print(f"    Reimbursed (>0): {sub['reimbursed'].mean():.1%}")
        print(f"    Max reimbursement: €{sub['remboursement'].max():,.0f}")

    # Save
    out_path = os.path.join(INTERIM_DIR, "cnccfp_clean.csv")
    df_all.to_csv(out_path, index=False)
    print(f"\n  Saved: {out_path} ({len(df_all)} rows)")

    return df_all


if __name__ == "__main__":
    main()
