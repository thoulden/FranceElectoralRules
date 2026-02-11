"""
04_build_panel.py
Build candidate panel across consecutive elections.

Links candidates across elections using name matching (exact + fuzzy).
Constructs outcome variables for the RD analysis.

Input: data/interim/elections_long.csv, data/interim/cnccfp_clean.csv
Output: data/final/rd_panel.csv
"""

import os
import pandas as pd
import numpy as np
from unidecode import unidecode
from rapidfuzz import fuzz

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INTERIM_DIR = os.path.join(BASE_DIR, "data", "interim")
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
os.makedirs(FINAL_DIR, exist_ok=True)

# Election pairs (current -> next)
ELECTION_PAIRS = [
    (2012, 2017),
    (2017, 2022),
    (2022, 2024),
]

# Political nuance harmonization across years
NUANCE_FAMILY = {
    # Left
    "SOC": "left", "PS": "left", "DVG": "left", "PRG": "left",
    "COM": "left", "PCF": "left", "FG": "left",
    "LFI": "left", "FI": "left", "NUP": "left", "NFP": "left",
    # Green
    "EELV": "green", "ECO": "green",
    # Center
    "REM": "center", "LREM": "center", "ENS": "center",
    "MOD": "center", "DVC": "center", "HOR": "center",
    "UDI": "center_right", "NCE": "center",
    # Right
    "LR": "right", "UMP": "right", "DVD": "right",
    # Far right
    "FN": "far_right", "RN": "far_right", "REC": "far_right",
    # Far left
    "EXG": "far_left",
    # Far right other
    "EXD": "far_right_other",
    # Other
    "DIV": "other", "AUT": "other", "REG": "other", "DSV": "other",
}


def normalize_name(name):
    """Normalize a name for matching: strip accents, uppercase, remove hyphens."""
    if pd.isna(name):
        return ""
    s = unidecode(str(name)).upper().strip()
    s = s.replace("-", " ").replace("'", " ")
    # Remove double spaces
    while "  " in s:
        s = s.replace("  ", " ")
    return s


def match_candidates(df_current, df_next, constituency_id):
    """
    Match candidates between two elections in the same constituency.

    Returns a dict: current_index -> next_index (or None)
    """
    curr = df_current[df_current["constituency_id"] == constituency_id].copy()
    nxt = df_next[df_next["constituency_id"] == constituency_id].copy()

    if len(curr) == 0 or len(nxt) == 0:
        return {}

    matches = {}

    for idx_c, row_c in curr.iterrows():
        name_c = normalize_name(row_c["nom"])
        prenom_c = normalize_name(row_c["prenom"])
        full_c = f"{name_c} {prenom_c}"

        best_score = 0
        best_idx = None

        for idx_n, row_n in nxt.iterrows():
            name_n = normalize_name(row_n["nom"])
            prenom_n = normalize_name(row_n["prenom"])
            full_n = f"{name_n} {prenom_n}"

            # Exact match on last name + first name
            if name_c == name_n and prenom_c == prenom_n:
                best_score = 100
                best_idx = idx_n
                break

            # Exact match on last name only
            if name_c == name_n:
                score = 95
                if score > best_score:
                    best_score = score
                    best_idx = idx_n
                continue

            # Fuzzy match on full name
            score = fuzz.ratio(full_c, full_n)
            if score > best_score:
                best_score = score
                best_idx = idx_n

        # Only accept matches with score >= 90
        if best_score >= 90 and best_idx is not None:
            matches[idx_c] = best_idx

    return matches


def build_panel():
    """Build the full candidate panel across consecutive elections."""
    print("=" * 60)
    print("Building Candidate Panel")
    print("=" * 60)

    # Load data
    elec_path = os.path.join(INTERIM_DIR, "elections_long.csv")
    df = pd.read_csv(elec_path)
    print(f"\n  Loaded election data: {df.shape}")

    # Load CNCCFP data
    cnccfp_path = os.path.join(INTERIM_DIR, "cnccfp_clean.csv")
    if os.path.exists(cnccfp_path):
        df_cnccfp = pd.read_csv(cnccfp_path)
        print(f"  Loaded CNCCFP data: {df_cnccfp.shape}")
    else:
        df_cnccfp = None
        print("  No CNCCFP data found. Skipping finance merge.")

    # Add political family
    df["political_family"] = df["nuance"].map(NUANCE_FAMILY).fillna("other")

    # Normalize names for matching
    df["nom_norm"] = df["nom"].apply(normalize_name)
    df["prenom_norm"] = df["prenom"].apply(normalize_name)

    # Process each election pair
    all_panels = []

    for year_t, year_t1 in ELECTION_PAIRS:
        print(f"\n  Processing pair: {year_t} -> {year_t1}")
        df_t = df[df["year"] == year_t].copy()
        df_t1 = df[df["year"] == year_t1].copy()

        constituencies = df_t["constituency_id"].unique()
        n_matched = 0
        n_total = len(df_t)

        # For each candidate in year_t, check if they run again in year_t1
        runs_again = pd.Series(0, index=df_t.index)
        next_vote_share = pd.Series(np.nan, index=df_t.index)
        next_voix = pd.Series(np.nan, index=df_t.index)

        # Also track same-nuance persistence
        same_nuance_runs = pd.Series(0, index=df_t.index)
        same_nuance_vote_share = pd.Series(np.nan, index=df_t.index)

        for cid in constituencies:
            # Individual candidate matching
            matches = match_candidates(df_t, df_t1, cid)
            for idx_c, idx_n in matches.items():
                runs_again.loc[idx_c] = 1
                next_vote_share.loc[idx_c] = df_t1.loc[idx_n, "vote_share_exprimes"]
                next_voix.loc[idx_c] = df_t1.loc[idx_n, "voix"]
                n_matched += 1

            # Same-nuance matching
            curr_nuances = df_t[df_t["constituency_id"] == cid]
            next_cands = df_t1[df_t1["constituency_id"] == cid]

            for idx_c, row_c in curr_nuances.iterrows():
                nu = row_c["nuance"]
                # Check if same nuance appears in next election
                same_nu_next = next_cands[next_cands["nuance"] == nu]
                if len(same_nu_next) > 0:
                    same_nuance_runs.loc[idx_c] = 1
                    same_nuance_vote_share.loc[idx_c] = same_nu_next["vote_share_exprimes"].iloc[0]

        # Build panel for this pair
        panel = df_t.copy()
        panel["next_year"] = year_t1
        panel["runs_again"] = runs_again
        panel["next_vote_share"] = next_vote_share
        panel["next_voix"] = next_voix
        panel["next_vote_share_unconditional"] = panel["next_vote_share"].fillna(0)
        panel["same_nuance_runs"] = same_nuance_runs
        panel["same_nuance_vote_share"] = same_nuance_vote_share

        # Election pair identifier
        panel["election_pair"] = f"{year_t}-{year_t1}"

        print(f"    Candidates in {year_t}: {n_total}")
        print(f"    Matched to {year_t1}: {n_matched} ({n_matched/n_total:.1%})")
        print(f"    Runs again rate: {panel['runs_again'].mean():.1%}")
        print(f"    Same nuance runs rate: {panel['same_nuance_runs'].mean():.1%}")

        all_panels.append(panel)

    # Combine all pairs
    df_panel = pd.concat(all_panels, ignore_index=True)

    # Merge CNCCFP data
    if df_cnccfp is not None:
        # Normalize CNCCFP names for matching
        df_cnccfp["nom_norm"] = df_cnccfp["nom"].apply(normalize_name)
        df_cnccfp["prenom_norm"] = df_cnccfp["prenom"].apply(normalize_name)

        # Merge on constituency + year + normalized name
        cnccfp_cols = ["year", "constituency_id", "nom_norm", "prenom_norm",
                       "depenses", "recettes", "plafond", "remboursement",
                       "account_approved", "reimbursed"]
        cnccfp_cols = [c for c in cnccfp_cols if c in df_cnccfp.columns]
        df_cnccfp_merge = df_cnccfp[cnccfp_cols].copy()

        df_panel = df_panel.merge(
            df_cnccfp_merge,
            on=["year", "constituency_id", "nom_norm", "prenom_norm"],
            how="left",
        )

        n_merged = df_panel["depenses"].notna().sum()
        print(f"\n  CNCCFP merge: {n_merged}/{len(df_panel)} matched ({n_merged/len(df_panel):.1%})")

    # Number of candidates in constituency (control variable)
    n_cands = df.groupby(["year", "constituency_id"]).size().reset_index(name="n_candidates")
    df_panel = df_panel.merge(n_cands, on=["year", "constituency_id"], how="left")

    # Drop helper columns
    df_panel = df_panel.drop(columns=["nom_norm", "prenom_norm"], errors="ignore")

    # Summary
    print(f"\n  Final panel: {len(df_panel)} candidate-election observations")
    print(f"  Election pairs: {df_panel['election_pair'].unique()}")
    print(f"\n  Outcome summary:")
    print(f"    runs_again: {df_panel['runs_again'].mean():.3f}")
    print(f"    next_vote_share (cond): {df_panel.loc[df_panel['runs_again']==1, 'next_vote_share'].mean():.1f}%")
    print(f"    same_nuance_runs: {df_panel['same_nuance_runs'].mean():.3f}")

    # RD-relevant summary: around the threshold
    near_threshold = df_panel[df_panel["running_var"].abs() <= 3]
    print(f"\n  Near threshold (|running_var| <= 3): {len(near_threshold)} obs")
    print(f"    Below 5%: runs_again = {near_threshold[near_threshold['above_threshold']==0]['runs_again'].mean():.3f}")
    print(f"    Above 5%: runs_again = {near_threshold[near_threshold['above_threshold']==1]['runs_again'].mean():.3f}")

    # Save
    out_path = os.path.join(FINAL_DIR, "rd_panel.csv")
    df_panel.to_csv(out_path, index=False)
    print(f"\n  Saved: {out_path}")

    return df_panel


def main():
    return build_panel()


if __name__ == "__main__":
    main()
