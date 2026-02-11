"""
08_validity_tests.py
RD validity tests: McCrary density test, covariate balance, placebo cutoffs, donut hole.

Input: data/final/rd_panel.csv
Output: output/tables/validity_*.csv, output/figures/validity_*.png
"""

import os
import warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rdrobust import rdrobust
from rddensity import rddensity

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
TABLE_DIR = os.path.join(BASE_DIR, "output", "tables")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
os.makedirs(TABLE_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)


def run_rd_safe(y, x, label, **kwargs):
    """Run rdrobust with error handling."""
    valid = pd.DataFrame({"y": y, "x": x}).dropna()
    if len(valid) < 50:
        return None
    try:
        result = rdrobust(y=valid["y"].values, x=valid["x"].values, c=0, **kwargs)
        return {
            "outcome": label,
            "coef": result.coef.iloc[0, 0],
            "se": result.se.iloc[0, 0],
            "pvalue": result.pv.iloc[0, 0],
            "ci_lower": result.ci.iloc[0, 0],
            "ci_upper": result.ci.iloc[0, 1],
            "bandwidth": result.bws.iloc[0, 0],
        }
    except Exception as e:
        print(f"    {label}: error - {e}")
        return None


def main():
    print("=" * 60)
    print("RD Validity Tests")
    print("=" * 60)

    df = pd.read_csv(os.path.join(FINAL_DIR, "rd_panel.csv"))
    print(f"  Panel: {len(df)} observations")

    # =========================================================================
    # 1. McCrary Density Test
    # =========================================================================
    print("\n--- 1. McCrary Density Test ---")
    valid_x = df["running_var"].dropna().values

    try:
        density_result = rddensity(X=valid_x, c=0)
        print(f"  Test statistic: {density_result.test.iloc[0, 0]:.3f}")
        print(f"  p-value: {density_result.test.iloc[0, 1]:.4f}")
        pval = density_result.test.iloc[0, 1]
    except Exception as e:
        print(f"  rddensity package error: {e}")
        print("  Falling back to manual density discontinuity test...")

        # Manual McCrary-style test: compare density just below/above cutoff
        from scipy import stats as sp_stats
        bw = 2.0
        left = valid_x[(valid_x >= -bw) & (valid_x < 0)]
        right = valid_x[(valid_x >= 0) & (valid_x <= bw)]
        # Simple test: compare counts in equal-width bins on each side
        n_bins = 20
        left_counts, _ = np.histogram(left, bins=n_bins)
        right_counts, _ = np.histogram(right, bins=n_bins)
        # t-test on bin counts
        t_stat, pval = sp_stats.ttest_ind(left_counts, right_counts)
        print(f"  Manual density test (t-test on bin counts, bw={bw}):")
        print(f"    t-statistic: {t_stat:.3f}")
        print(f"    p-value: {pval:.4f}")
        print(f"    Left of cutoff: {len(left)} obs, Right: {len(right)} obs")

    # Density plot (always produce this)
    fig, ax = plt.subplots(figsize=(10, 6))
    bins = np.arange(-10, 15, 0.5)
    ax.hist(valid_x[(valid_x >= -10) & (valid_x < 0)],
            bins=bins[(bins >= -10) & (bins < 0)],
            color="steelblue", alpha=0.5, density=True, label="Below 5%")
    ax.hist(valid_x[(valid_x >= 0) & (valid_x <= 15)],
            bins=bins[(bins >= 0) & (bins <= 15)],
            color="coral", alpha=0.5, density=True, label="Above 5%")
    ax.axvline(x=0, color="red", linestyle="--", linewidth=2)
    ax.set_xlabel("Vote Share - 5% (Running Variable)")
    ax.set_ylabel("Density")
    ax.set_title(f"McCrary Density Test (p = {pval:.3f})")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "validity_mccrary_density.png"), dpi=150)
    plt.close(fig)
    print(f"  Figure saved: validity_mccrary_density.png")

    # =========================================================================
    # 2. Covariate Balance Tests
    # =========================================================================
    print("\n--- 2. Covariate Balance Tests ---")
    covariates = {
        "inscrits": "Registered Voters",
        "n_candidates": "N Candidates",
        "votants": "Turnout (N)",
        "exprimes": "Expressed Votes",
    }
    # Add sex indicator
    df["female"] = (df["sexe"] == "F").astype(int)
    covariates["female"] = "Female Candidate"

    # Add turnout rate
    df["turnout_rate"] = df["votants"] / df["inscrits"]
    covariates["turnout_rate"] = "Turnout Rate"

    balance_results = []
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    axes_flat = axes.flatten()

    for i, (var, label) in enumerate(covariates.items()):
        if var not in df.columns:
            continue
        res = run_rd_safe(df[var], df["running_var"], label)
        if res:
            balance_results.append(res)
            print(f"  {label}: coef = {res['coef']:.4f}, p = {res['pvalue']:.4f}")

        # Balance plot
        if i < len(axes_flat):
            ax = axes_flat[i]
            valid = df[["running_var", var]].dropna()
            valid = valid[(valid["running_var"] >= -5) & (valid["running_var"] <= 8)]
            bins_data = pd.cut(valid["running_var"], bins=30)
            grouped = valid.groupby(bins_data, observed=True).agg(
                x=("running_var", "mean"), y=(var, "mean")
            ).dropna()
            for _, row in grouped.iterrows():
                color = "steelblue" if row["x"] < 0 else "coral"
                ax.scatter(row["x"], row["y"], color=color, s=30, alpha=0.7)
            ax.axvline(x=0, color="red", linestyle="--", alpha=0.5)
            ax.set_title(label)
            ax.set_xlabel("Running Var" if i >= 3 else "")

    fig.suptitle("Covariate Balance at the 5% Threshold", fontsize=14, y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "validity_covariate_balance.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print(f"  Figure saved: validity_covariate_balance.png")

    if balance_results:
        bal_df = pd.DataFrame(balance_results)
        bal_path = os.path.join(TABLE_DIR, "validity_balance.csv")
        bal_df.to_csv(bal_path, index=False, float_format="%.4f")
        print(f"  Table saved: {bal_path}")

    # =========================================================================
    # 3. Placebo Cutoffs
    # =========================================================================
    print("\n--- 3. Placebo Cutoffs ---")
    placebo_cutoffs = [3, 4, 6, 7, 8, 10]
    placebo_results = []

    # Real cutoff first
    res_real = run_rd_safe(df["runs_again"], df["running_var"], "5% (real)")
    if res_real:
        res_real["cutoff"] = 5
        res_real["is_real"] = True
        placebo_results.append(res_real)

    for cutoff in placebo_cutoffs:
        centered = df["vote_share_exprimes"] - cutoff
        res = run_rd_safe(df["runs_again"], centered, f"{cutoff}% (placebo)")
        if res:
            res["cutoff"] = cutoff
            res["is_real"] = False
            placebo_results.append(res)
            print(f"  Cutoff {cutoff}%: coef = {res['coef']:.4f}, p = {res['pvalue']:.4f}")

    if placebo_results:
        placebo_df = pd.DataFrame(placebo_results)
        placebo_path = os.path.join(TABLE_DIR, "validity_placebo.csv")
        placebo_df.to_csv(placebo_path, index=False, float_format="%.4f")
        print(f"  Table saved: {placebo_path}")

        # Placebo plot
        fig, ax = plt.subplots(figsize=(10, 6))
        for _, row in placebo_df.iterrows():
            color = "darkblue" if row["is_real"] else "gray"
            marker = "D" if row["is_real"] else "o"
            ax.errorbar(row["cutoff"], row["coef"], yerr=1.96 * row["se"],
                       fmt=marker, color=color, capsize=5, markersize=8 if row["is_real"] else 6)
        ax.axhline(y=0, color="black", linestyle="-", alpha=0.3)
        ax.axvline(x=5, color="red", linestyle="--", alpha=0.3)
        ax.set_xlabel("Cutoff (%)")
        ax.set_ylabel("RD Estimate (Runs Again)")
        ax.set_title("Placebo Cutoff Test: Effect on Pr(Runs Again)")
        ax.set_xticks([3, 4, 5, 6, 7, 8, 10])
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "validity_placebo_cutoffs.png"), dpi=150)
        plt.close(fig)
        print(f"  Figure saved: validity_placebo_cutoffs.png")

    # =========================================================================
    # 4. Donut Hole Tests
    # =========================================================================
    print("\n--- 4. Donut Hole Tests ---")
    donut_sizes = [0.1, 0.25, 0.5, 1.0]
    donut_results = []

    # No donut (baseline)
    res = run_rd_safe(df["runs_again"], df["running_var"], "No donut")
    if res:
        res["donut"] = 0
        donut_results.append(res)

    for donut in donut_sizes:
        df_donut = df[df["running_var"].abs() > donut]
        res = run_rd_safe(df_donut["runs_again"], df_donut["running_var"],
                         f"Donut ±{donut}pp")
        if res:
            res["donut"] = donut
            donut_results.append(res)
            print(f"  Donut ±{donut}pp: coef = {res['coef']:.4f}, p = {res['pvalue']:.4f}, "
                  f"N = {len(df_donut)}")

    if donut_results:
        donut_df = pd.DataFrame(donut_results)
        donut_path = os.path.join(TABLE_DIR, "validity_donut.csv")
        donut_df.to_csv(donut_path, index=False, float_format="%.4f")
        print(f"  Table saved: {donut_path}")

    # =========================================================================
    # 5. Sensitivity to Polynomial Order
    # =========================================================================
    print("\n--- 5. Polynomial Sensitivity ---")
    poly_results = []
    for p in [1, 2, 3]:
        label = f"p={p} ({'linear' if p==1 else 'quadratic' if p==2 else 'cubic'})"
        res = run_rd_safe(df["runs_again"], df["running_var"], label, p=p)
        if res:
            res["polynomial"] = p
            poly_results.append(res)
            print(f"  {label}: coef = {res['coef']:.4f}, p = {res['pvalue']:.4f}")

    if poly_results:
        poly_df = pd.DataFrame(poly_results)
        poly_path = os.path.join(TABLE_DIR, "validity_polynomial.csv")
        poly_df.to_csv(poly_path, index=False, float_format="%.4f")
        print(f"  Table saved: {poly_path}")

    print("\n  Done!")


if __name__ == "__main__":
    main()
