"""
05_summary_stats.py
Descriptive statistics, histograms, and sample characterization.

Input: data/final/rd_panel.csv
Output: output/tables/summary_stats.csv, output/figures/histogram_*.png
"""

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
TABLE_DIR = os.path.join(BASE_DIR, "output", "tables")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
os.makedirs(TABLE_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "figure.figsize": (10, 6),
    "font.size": 12,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
})


def main():
    print("=" * 60)
    print("Summary Statistics")
    print("=" * 60)

    df = pd.read_csv(os.path.join(FINAL_DIR, "rd_panel.csv"))
    print(f"  Panel: {len(df)} observations")

    # =========================================================================
    # Table 1: Summary statistics by election pair
    # =========================================================================
    stats_rows = []
    for pair in df["election_pair"].unique():
        sub = df[df["election_pair"] == pair]
        stats_rows.append({
            "Election Pair": pair,
            "N Candidates": len(sub),
            "N Constituencies": sub["constituency_id"].nunique(),
            "Mean Vote Share (%)": sub["vote_share_exprimes"].mean(),
            "Median Vote Share (%)": sub["vote_share_exprimes"].median(),
            "SD Vote Share": sub["vote_share_exprimes"].std(),
            "Pct Above 5%": sub["above_threshold"].mean() * 100,
            "Runs Again (%)": sub["runs_again"].mean() * 100,
            "Same Nuance Runs (%)": sub["same_nuance_runs"].mean() * 100,
            "Mean Next Vote Share (cond)": sub.loc[sub["runs_again"] == 1, "next_vote_share"].mean(),
            "N Candidates per Const": sub.groupby("constituency_id").size().mean(),
            "Mean Turnout": (sub.groupby("constituency_id")["votants"].first() /
                            sub.groupby("constituency_id")["inscrits"].first()).mean() * 100,
        })

    # Overall
    stats_rows.append({
        "Election Pair": "All",
        "N Candidates": len(df),
        "N Constituencies": "-",
        "Mean Vote Share (%)": df["vote_share_exprimes"].mean(),
        "Median Vote Share (%)": df["vote_share_exprimes"].median(),
        "SD Vote Share": df["vote_share_exprimes"].std(),
        "Pct Above 5%": df["above_threshold"].mean() * 100,
        "Runs Again (%)": df["runs_again"].mean() * 100,
        "Same Nuance Runs (%)": df["same_nuance_runs"].mean() * 100,
        "Mean Next Vote Share (cond)": df.loc[df["runs_again"] == 1, "next_vote_share"].mean(),
        "N Candidates per Const": "-",
        "Mean Turnout": "-",
    })

    stats_df = pd.DataFrame(stats_rows)
    stats_path = os.path.join(TABLE_DIR, "summary_stats.csv")
    stats_df.to_csv(stats_path, index=False, float_format="%.2f")
    print(f"\n  Table 1 saved: {stats_path}")
    print(stats_df.to_string(index=False))

    # =========================================================================
    # Table 2: Summary stats near the threshold
    # =========================================================================
    bw = 3  # +/- 3 percentage points
    near = df[df["running_var"].abs() <= bw].copy()
    below = near[near["above_threshold"] == 0]
    above = near[near["above_threshold"] == 1]

    balance = pd.DataFrame({
        "Variable": ["N", "Vote Share (%)", "Runs Again (%)",
                     "Same Nuance Runs (%)", "Next Vote Share (cond)",
                     "N Candidates", "Inscrits", "Turnout (%)", "Female (%)"],
        "Below 5%": [
            len(below),
            below["vote_share_exprimes"].mean(),
            below["runs_again"].mean() * 100,
            below["same_nuance_runs"].mean() * 100,
            below.loc[below["runs_again"] == 1, "next_vote_share"].mean(),
            below["n_candidates"].mean() if "n_candidates" in below.columns else np.nan,
            below["inscrits"].mean(),
            (below["votants"] / below["inscrits"]).mean() * 100,
            (below["sexe"] == "F").mean() * 100,
        ],
        "Above 5%": [
            len(above),
            above["vote_share_exprimes"].mean(),
            above["runs_again"].mean() * 100,
            above["same_nuance_runs"].mean() * 100,
            above.loc[above["runs_again"] == 1, "next_vote_share"].mean(),
            above["n_candidates"].mean() if "n_candidates" in above.columns else np.nan,
            above["inscrits"].mean(),
            (above["votants"] / above["inscrits"]).mean() * 100,
            (above["sexe"] == "F").mean() * 100,
        ],
    })

    balance_path = os.path.join(TABLE_DIR, "balance_near_threshold.csv")
    balance.to_csv(balance_path, index=False, float_format="%.2f")
    print(f"\n  Table 2 saved: {balance_path}")
    print(balance.to_string(index=False))

    # =========================================================================
    # Figure 1: Histogram of running variable (full sample)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(10, 6))
    bins = np.arange(-5, 50, 0.5)
    ax.hist(df["running_var"], bins=bins, color="steelblue", alpha=0.7, edgecolor="white")
    ax.axvline(x=0, color="red", linestyle="--", linewidth=2, label="5% threshold")
    ax.set_xlabel("Vote Share - 5% (Running Variable)")
    ax.set_ylabel("Number of Candidates")
    ax.set_title("Distribution of Running Variable (All Election Pairs)")
    ax.legend()
    ax.set_xlim(-5, 45)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "histogram_running_var_full.png"), dpi=150)
    plt.close(fig)
    print(f"\n  Figure 1 saved: histogram_running_var_full.png")

    # =========================================================================
    # Figure 2: Histogram near threshold
    # =========================================================================
    fig, ax = plt.subplots(figsize=(10, 6))
    bins_near = np.arange(-5, 8, 0.25)
    ax.hist(df["running_var"], bins=bins_near, color="steelblue", alpha=0.7, edgecolor="white")
    ax.axvline(x=0, color="red", linestyle="--", linewidth=2, label="5% threshold")
    ax.set_xlabel("Vote Share - 5% (Running Variable)")
    ax.set_ylabel("Number of Candidates")
    ax.set_title("Distribution Near the 5% Threshold")
    ax.legend()
    ax.set_xlim(-5, 8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "histogram_running_var_near.png"), dpi=150)
    plt.close(fig)
    print(f"  Figure 2 saved: histogram_running_var_near.png")

    # =========================================================================
    # Figure 3: Histogram by election year
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharey=True)
    for ax, pair in zip(axes, df["election_pair"].unique()):
        sub = df[df["election_pair"] == pair]
        bins_yr = np.arange(-5, 8, 0.25)
        ax.hist(sub["running_var"], bins=bins_yr, color="steelblue", alpha=0.7, edgecolor="white")
        ax.axvline(x=0, color="red", linestyle="--", linewidth=1.5)
        ax.set_xlabel("Vote Share - 5%")
        ax.set_title(f"Election Pair: {pair}")
        ax.set_xlim(-5, 8)
    axes[0].set_ylabel("Number of Candidates")
    fig.suptitle("Running Variable Distribution by Election Pair", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "histogram_running_var_by_year.png"), dpi=150)
    plt.close(fig)
    print(f"  Figure 3 saved: histogram_running_var_by_year.png")

    # =========================================================================
    # Figure 4: Distribution of nuances near threshold
    # =========================================================================
    if "political_family" in df.columns:
        near_fam = near["political_family"].value_counts()
        fig, ax = plt.subplots(figsize=(10, 6))
        near_fam.plot(kind="barh", ax=ax, color="steelblue", alpha=0.7)
        ax.set_xlabel("Number of Candidates")
        ax.set_title(f"Political Families Near 5% Threshold (|running_var| <= {bw})")
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "nuance_distribution_near_threshold.png"), dpi=150)
        plt.close(fig)
        print(f"  Figure 4 saved: nuance_distribution_near_threshold.png")

    print("\n  Done!")


if __name__ == "__main__":
    main()
