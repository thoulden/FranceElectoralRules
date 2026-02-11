"""
02_parse_elections.py
Parse election results CSVs, reshape wide->long if needed, handle encoding.

Input: Raw election data from data/raw/
Output: Cleaned long-format election data in data/interim/elections_long.csv
"""

import os
import glob
import pandas as pd
import numpy as np
import chardet

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
os.makedirs(INTERIM_DIR, exist_ok=True)


def detect_encoding(filepath):
    """Detect file encoding using chardet."""
    with open(filepath, "rb") as f:
        raw = f.read(10000)
    result = chardet.detect(raw)
    return result["encoding"]


def read_french_csv(filepath, **kwargs):
    """Read a French government CSV with proper encoding and delimiter detection."""
    encoding = detect_encoding(filepath)
    print(f"  Detected encoding: {encoding}")

    # Try semicolon delimiter first (most common for French govt data)
    for sep in [";", ",", "\t"]:
        for dec in [",", "."]:
            try:
                df = pd.read_csv(filepath, sep=sep, encoding=encoding,
                                 decimal=dec, low_memory=False, **kwargs)
                if len(df.columns) > 2:
                    print(f"  Read with sep='{sep}', decimal='{dec}': {df.shape}")
                    return df
            except Exception:
                continue

    # Fallback
    df = pd.read_csv(filepath, encoding=encoding, low_memory=False, **kwargs)
    print(f"  Read with defaults: {df.shape}")
    return df


def reshape_wide_to_long(df, year):
    """
    Reshape wide-format election results to long format.

    Wide format has columns like:
    Département | Circo | Inscrits | ... | Nuance 1 | Nom 1 | Prénom 1 | Voix 1 | % Exp 1 | ...

    Returns long format: one row per candidate per constituency.
    """
    # Find the maximum candidate number
    max_cand = 0
    for col in df.columns:
        for prefix in ["Nom ", "Nuance "]:
            if col.startswith(prefix):
                try:
                    n = int(col.replace(prefix, ""))
                    max_cand = max(max_cand, n)
                except ValueError:
                    pass

    if max_cand == 0:
        print("  Data does not appear to be in wide format. Skipping reshape.")
        return df

    print(f"  Wide format detected: up to {max_cand} candidates")

    # Identify constituency-level columns
    const_cols = []
    for col in df.columns:
        # Check if this is NOT a candidate-specific column
        is_cand_col = False
        for n in range(1, max_cand + 1):
            if col.endswith(f" {n}"):
                is_cand_col = True
                break
        if not is_cand_col:
            const_cols.append(col)

    rows = []
    for _, row in df.iterrows():
        const_data = {c: row[c] for c in const_cols}
        for n in range(1, max_cand + 1):
            nom_col = f"Nom {n}"
            if nom_col in df.columns and pd.notna(row.get(nom_col)):
                cand_data = const_data.copy()
                cand_data["nom"] = row.get(f"Nom {n}", "")
                cand_data["prenom"] = row.get(f"Prénom {n}", "")
                cand_data["nuance"] = row.get(f"Nuance {n}", "")
                cand_data["sexe"] = row.get(f"Sexe {n}", "")
                cand_data["voix"] = row.get(f"Voix {n}", 0)
                cand_data["vote_share_exprimes"] = row.get(f"% Voix/exprimés {n}",
                                                           row.get(f"% Voix/Exp {n}", 0))
                cand_data["year"] = year
                rows.append(cand_data)

    return pd.DataFrame(rows)


def parse_simulated_data():
    """Parse the simulated data (already in long format)."""
    path = os.path.join(RAW_DIR, "elections_all_years_simulated.csv")
    if not os.path.exists(path):
        raise FileNotFoundError(f"Simulated data not found at {path}. Run 01_download_data.py first.")

    df = pd.read_csv(path, sep=";")
    print(f"  Loaded simulated data: {df.shape}")
    return df


def standardize_columns(df):
    """Standardize column names to a consistent format."""
    col_map = {
        "year": "year",
        "dept_code": "dept_code",
        "dept_name": "dept_name",
        "circo_num": "circo_num",
        "constituency_id": "constituency_id",
        "inscrits": "inscrits",
        "votants": "votants",
        "blancs": "blancs",
        "nuls": "nuls",
        "exprimes": "exprimes",
        "nuance": "nuance",
        "nom": "nom",
        "prenom": "prenom",
        "sexe": "sexe",
        "voix": "voix",
        "vote_share_exprimes": "vote_share_exprimes",
    }

    # Try to map French column names
    french_map = {
        "Code du département": "dept_code",
        "Libellé du département": "dept_name",
        "Code de la circonscription": "circo_num",
        "Inscrits": "inscrits",
        "Votants": "votants",
        "Blancs": "blancs",
        "Nuls": "nuls",
        "Exprimés": "exprimes",
    }

    rename = {}
    for old, new in french_map.items():
        if old in df.columns:
            rename[old] = new
    if rename:
        df = df.rename(columns=rename)

    # Ensure constituency_id exists
    if "constituency_id" not in df.columns:
        if "dept_code" in df.columns and "circo_num" in df.columns:
            df["constituency_id"] = (
                df["dept_code"].astype(str) + "-" +
                df["circo_num"].astype(str).str.zfill(2)
            )

    # Keep only needed columns
    keep = [c for c in col_map.values() if c in df.columns]
    df = df[keep].copy()

    return df


def compute_rd_variables(df):
    """Add RD-specific variables."""
    # Ensure vote_share_exprimes is numeric
    df["vote_share_exprimes"] = pd.to_numeric(df["vote_share_exprimes"], errors="coerce")

    # Above 5% threshold indicator
    df["above_threshold"] = (df["vote_share_exprimes"] >= 5.0).astype(int)

    # Centered running variable
    df["running_var"] = df["vote_share_exprimes"] - 5.0

    return df


def main():
    print("=" * 60)
    print("Parsing Election Results")
    print("=" * 60)

    # Check for real data files first
    real_files = glob.glob(os.path.join(RAW_DIR, "elections_*_circo*"))
    if real_files:
        print(f"\nFound {len(real_files)} real election files")
        dfs = []
        for f in real_files:
            year = int(os.path.basename(f).split("_")[1])
            print(f"\n  Processing {os.path.basename(f)} (year={year})...")
            df = read_french_csv(f)
            df = reshape_wide_to_long(df, year)
            dfs.append(df)
        df_all = pd.concat(dfs, ignore_index=True)
    else:
        print("\nNo real data found. Using simulated data.")
        df_all = parse_simulated_data()

    # Standardize
    df_all = standardize_columns(df_all)
    df_all = compute_rd_variables(df_all)

    # Basic validation
    print(f"\n  Total observations: {len(df_all)}")
    print(f"  Years: {sorted(df_all['year'].unique())}")
    print(f"  Constituencies: {df_all['constituency_id'].nunique()}")

    for year in sorted(df_all["year"].unique()):
        sub = df_all[df_all["year"] == year]
        print(f"\n  {year}:")
        print(f"    Candidates: {len(sub)}")
        print(f"    Constituencies: {sub['constituency_id'].nunique()}")
        print(f"    Mean vote share: {sub['vote_share_exprimes'].mean():.1f}%")
        print(f"    Above 5%: {sub['above_threshold'].mean():.1%}")

    # Save
    out_path = os.path.join(INTERIM_DIR, "elections_long.csv")
    df_all.to_csv(out_path, index=False)
    print(f"\n  Saved: {out_path} ({len(df_all)} rows)")

    return df_all


if __name__ == "__main__":
    main()
