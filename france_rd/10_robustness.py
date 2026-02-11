"""
10_robustness.py
Robustness checks: alternative bandwidths, polynomials, covariates, subsamples.

Input: data/final/rd_panel.csv
Output: output/tables/robustness_*.csv
"""

import os
import warnings
import pandas as pd
import numpy as np
from rdrobust import rdrobust

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
TABLE_DIR = os.path.join(BASE_DIR, "output", "tables")
os.makedirs(TABLE_DIR, exist_ok=True)


def run_rd_safe(y, x, label, **kwargs):
    """Run rdrobust with error handling."""
    valid = pd.DataFrame({"y": y, "x": x}).dropna()
    if len(valid) < 50:
        return None
    try:
        result = rdrobust(y=valid["y"].values, x=valid["x"].values, c=0, **kwargs)
        # N_h can be a DataFrame or a list depending on rdrobust version/kwargs
        if hasattr(result.N_h, 'iloc'):
            n_eff = int(result.N_h.iloc[0, 0]) + int(result.N_h.iloc[0, 1])
        elif isinstance(result.N_h, (list, np.ndarray)):
            n_eff = int(result.N_h[0]) + int(result.N_h[1])
        else:
            n_eff = np.nan
        return {
            "specification": label,
            "coef": result.coef.iloc[0, 0],
            "se": result.se.iloc[0, 0],
            "pvalue": result.pv.iloc[0, 0],
            "ci_lower": result.ci.iloc[0, 0],
            "ci_upper": result.ci.iloc[0, 1],
            "bandwidth": result.bws.iloc[0, 0] if hasattr(result.bws, 'iloc') else result.bws[0],
            "n_eff": n_eff,
        }
    except Exception as e:
        print(f"    {label}: error - {e}")
        return None


def main():
    print("=" * 60)
    print("Robustness Checks")
    print("=" * 60)

    df = pd.read_csv(os.path.join(FINAL_DIR, "rd_panel.csv"))
    print(f"  Panel: {len(df)} observations")

    all_results = []

    # =========================================================================
    # 1. Bandwidth Sensitivity
    # =========================================================================
    print("\n--- 1. Bandwidth Sensitivity ---")

    # Get MSE-optimal bandwidth first
    valid = df[["running_var", "runs_again"]].dropna()
    try:
        base = rdrobust(y=valid["runs_again"].values, x=valid["running_var"].values, c=0)
        h_opt = base.bws.iloc[0, 0]
        print(f"  MSE-optimal bandwidth: {h_opt:.2f}")
    except Exception:
        h_opt = 3.0

    bw_specs = {
        "MSE-optimal": h_opt,
        "Half MSE-optimal": h_opt / 2,
        "1.5x MSE-optimal": h_opt * 1.5,
        "Twice MSE-optimal": h_opt * 2,
        "BW = 2pp": 2.0,
        "BW = 3pp": 3.0,
        "BW = 5pp": 5.0,
    }

    for label, bw in bw_specs.items():
        res = run_rd_safe(df["runs_again"], df["running_var"], label, h=bw)
        if res:
            res["category"] = "bandwidth"
            all_results.append(res)
            print(f"  {label} (h={bw:.2f}): coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # =========================================================================
    # 2. Polynomial Order
    # =========================================================================
    print("\n--- 2. Polynomial Order ---")
    for p in [1, 2, 3]:
        names = {1: "Local linear", 2: "Local quadratic", 3: "Local cubic"}
        res = run_rd_safe(df["runs_again"], df["running_var"], names[p], p=p)
        if res:
            res["category"] = "polynomial"
            all_results.append(res)
            print(f"  {names[p]}: coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # =========================================================================
    # 3. Kernel Selection
    # =========================================================================
    print("\n--- 3. Kernel Selection ---")
    for kernel in ["triangular", "epanechnikov", "uniform"]:
        res = run_rd_safe(df["runs_again"], df["running_var"],
                         f"Kernel: {kernel}", kernel=kernel)
        if res:
            res["category"] = "kernel"
            all_results.append(res)
            print(f"  {kernel}: coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # =========================================================================
    # 4. Subsamples
    # =========================================================================
    print("\n--- 4. Subsample Analysis ---")

    # By election pair
    for pair in df["election_pair"].unique():
        sub = df[df["election_pair"] == pair]
        res = run_rd_safe(sub["runs_again"], sub["running_var"], f"Pair: {pair}")
        if res:
            res["category"] = "subsample_pair"
            all_results.append(res)
            print(f"  {pair}: coef={res['coef']:.4f}, p={res['pvalue']:.4f}, N={len(sub)}")

    # By political family (if available)
    if "political_family" in df.columns:
        for family in ["left", "right", "far_right", "center"]:
            sub = df[df["political_family"] == family]
            if len(sub) > 100:
                res = run_rd_safe(sub["runs_again"], sub["running_var"],
                                 f"Family: {family}")
                if res:
                    res["category"] = "subsample_family"
                    all_results.append(res)
                    print(f"  {family}: coef={res['coef']:.4f}, p={res['pvalue']:.4f}, N={len(sub)}")

    # By sex
    for sex in ["M", "F"]:
        sub = df[df["sexe"] == sex]
        label = f"Sex: {'Male' if sex == 'M' else 'Female'}"
        res = run_rd_safe(sub["runs_again"], sub["running_var"], label)
        if res:
            res["category"] = "subsample_sex"
            all_results.append(res)
            print(f"  {label}: coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # Metropolitan only (exclude DOM/TOM)
    dom_tom = ["971", "972", "973", "974", "976"]
    metro = df[~df["dept_code"].astype(str).isin(dom_tom)]
    res = run_rd_safe(metro["runs_again"], metro["running_var"], "Metropolitan only")
    if res:
        res["category"] = "subsample_geo"
        all_results.append(res)
        print(f"  Metropolitan: coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # =========================================================================
    # 5. Alternative Outcomes
    # =========================================================================
    print("\n--- 5. Alternative Outcomes ---")
    outcomes = {
        "same_nuance_runs": "Same Nuance Runs",
        "next_vote_share_unconditional": "Next Vote Share (uncond)",
    }
    for var, label in outcomes.items():
        if var in df.columns:
            res = run_rd_safe(df[var], df["running_var"], label)
            if res:
                res["category"] = "outcome"
                all_results.append(res)
                print(f"  {label}: coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # Conditional vote share
    runners = df[df["runs_again"] == 1]
    if len(runners) > 100:
        res = run_rd_safe(runners["next_vote_share"], runners["running_var"],
                         "Next Vote Share (cond)")
        if res:
            res["category"] = "outcome"
            all_results.append(res)
            print(f"  Next Vote Share (cond): coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # =========================================================================
    # 6. Donut Specifications
    # =========================================================================
    print("\n--- 6. Donut Specifications ---")
    for donut in [0.1, 0.25, 0.5, 1.0]:
        sub = df[df["running_var"].abs() > donut]
        res = run_rd_safe(sub["runs_again"], sub["running_var"], f"Donut ±{donut}pp")
        if res:
            res["category"] = "donut"
            all_results.append(res)
            print(f"  Donut ±{donut}pp: coef={res['coef']:.4f}, p={res['pvalue']:.4f}")

    # =========================================================================
    # Save all results
    # =========================================================================
    if all_results:
        results_df = pd.DataFrame(all_results)
        path = os.path.join(TABLE_DIR, "robustness_all.csv")
        results_df.to_csv(path, index=False, float_format="%.4f")
        print(f"\n  Full robustness table saved: {path}")

        # Print summary table
        print("\n" + "=" * 80)
        print("ROBUSTNESS SUMMARY")
        print("=" * 80)
        for cat in results_df["category"].unique():
            print(f"\n  {cat.upper()}:")
            sub = results_df[results_df["category"] == cat]
            for _, row in sub.iterrows():
                stars = "***" if row["pvalue"] < 0.01 else "**" if row["pvalue"] < 0.05 else "*" if row["pvalue"] < 0.1 else ""
                print(f"    {row['specification']:30s}  {row['coef']:8.4f} ({row['se']:.4f}){stars}")

    print("\n  Done!")


if __name__ == "__main__":
    main()
