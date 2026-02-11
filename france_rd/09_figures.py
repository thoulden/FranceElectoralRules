"""
09_figures.py
Generate all publication-quality figures for the paper.

Input: data/final/rd_panel.csv, output/tables/*.csv
Output: output/figures/*.png
"""

import os
import warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from rdrobust import rdrobust

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
TABLE_DIR = os.path.join(BASE_DIR, "output", "tables")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# Consistent style
plt.rcParams.update({
    "figure.figsize": (10, 6),
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 12,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "figure.dpi": 150,
})
BLUE = "#2171b5"
RED = "#cb181d"
GRAY = "#969696"


def binscatter(x, y, n_bins=30, x_range=None):
    """Create binned scatter data."""
    valid = pd.DataFrame({"x": x, "y": y}).dropna()
    if x_range:
        valid = valid[(valid["x"] >= x_range[0]) & (valid["x"] <= x_range[1])]
    bins = pd.cut(valid["x"], bins=n_bins)
    grouped = valid.groupby(bins, observed=True).agg(
        x_mean=("x", "mean"), y_mean=("y", "mean"), y_se=("y", "sem"), n=("y", "count")
    ).dropna()
    return grouped


def rd_figure(df, y_var, ylabel, title, filename, x_range=(-5, 8), n_bins=30):
    """Create a publication-quality RD figure."""
    fig, ax = plt.subplots(figsize=(10, 6))

    valid = df[["running_var", y_var]].dropna()
    valid = valid[(valid["running_var"] >= x_range[0]) &
                  (valid["running_var"] <= x_range[1])]

    # Binned scatter
    bins_data = binscatter(valid["running_var"], valid[y_var],
                           n_bins=n_bins, x_range=x_range)

    for _, row in bins_data.iterrows():
        color = BLUE if row["x_mean"] < 0 else RED
        ax.scatter(row["x_mean"], row["y_mean"], color=color, s=50,
                  alpha=0.8, zorder=5, edgecolors="white", linewidth=0.5)

    # Local linear fits on each side
    for side in ["left", "right"]:
        mask = valid["running_var"] < 0 if side == "left" else valid["running_var"] >= 0
        sub = valid[mask]
        if len(sub) > 20:
            z = np.polyfit(sub["running_var"], sub[y_var], 1)
            p = np.poly1d(z)
            xs = np.linspace(sub["running_var"].min(), sub["running_var"].max(), 200)
            color = "#08519c" if side == "left" else "#a50f15"
            ax.plot(xs, p(xs), color=color, linewidth=2.5)

            # Confidence band
            from scipy import stats as sp_stats
            n = len(sub)
            y_pred = p(sub["running_var"])
            residuals = sub[y_var] - y_pred
            se = np.sqrt(np.sum(residuals**2) / (n - 2))
            x_mean = sub["running_var"].mean()
            x_var = np.sum((sub["running_var"] - x_mean)**2)
            if x_var > 0:
                se_pred = se * np.sqrt(1/n + (xs - x_mean)**2 / x_var)
                t_val = sp_stats.t.ppf(0.975, n - 2)
                ax.fill_between(xs, p(xs) - t_val * se_pred,
                               p(xs) + t_val * se_pred,
                               alpha=0.12, color=color)

    ax.axvline(x=0, color="black", linestyle="--", linewidth=1, alpha=0.5)
    ax.set_xlabel("First-Round Vote Share − 5% (Running Variable)", fontsize=12)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.set_title(title, fontsize=14)

    # Add annotation
    ax.annotate("5% threshold", xy=(0, ax.get_ylim()[0]),
               xytext=(0.5, ax.get_ylim()[0] + 0.03 * (ax.get_ylim()[1] - ax.get_ylim()[0])),
               fontsize=9, color="black", alpha=0.6)

    sns.despine()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, filename), dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {filename}")


def main():
    print("=" * 60)
    print("Generating Publication Figures")
    print("=" * 60)

    df = pd.read_csv(os.path.join(FINAL_DIR, "rd_panel.csv"))

    # =========================================================================
    # Figure 1: Histogram of running variable
    # =========================================================================
    print("\n  Figure 1: Running variable distribution")
    fig, ax = plt.subplots(figsize=(10, 6))
    bins = np.arange(-5, 50, 0.5)
    below = df["running_var"][df["running_var"] < 0]
    above = df["running_var"][df["running_var"] >= 0]
    ax.hist(below, bins=bins[bins < 0], color=BLUE, alpha=0.7, edgecolor="white", linewidth=0.5)
    ax.hist(above, bins=bins[bins >= 0], color=RED, alpha=0.7, edgecolor="white", linewidth=0.5)
    ax.axvline(x=0, color="black", linestyle="--", linewidth=1.5)
    ax.set_xlabel("First-Round Vote Share − 5% (Running Variable)")
    ax.set_ylabel("Number of Candidates")
    ax.set_title("Distribution of First-Round Vote Share Relative to 5% Threshold")
    ax.set_xlim(-5, 45)
    sns.despine()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig1_histogram_full.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)

    # Zoomed version
    fig, ax = plt.subplots(figsize=(10, 6))
    bins_near = np.arange(-5, 10, 0.25)
    ax.hist(below, bins=bins_near[bins_near < 0], color=BLUE, alpha=0.7,
            edgecolor="white", linewidth=0.5, label="Below 5%")
    ax.hist(above[(above >= 0) & (above <= 10)], bins=bins_near[bins_near >= 0],
            color=RED, alpha=0.7, edgecolor="white", linewidth=0.5, label="Above 5%")
    ax.axvline(x=0, color="black", linestyle="--", linewidth=1.5)
    ax.set_xlabel("First-Round Vote Share − 5%")
    ax.set_ylabel("Number of Candidates")
    ax.set_title("Distribution Near the 5% Threshold")
    ax.legend(frameon=False)
    sns.despine()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig1b_histogram_near.png"), dpi=200, bbox_inches="tight")
    plt.close(fig)

    # =========================================================================
    # Figure 2: RD Plot — Runs Again
    # =========================================================================
    print("  Figure 2: RD plot - Runs Again")
    rd_figure(df, "runs_again", "Pr(Runs Again in Next Election)",
              "Effect of 5% Threshold on Candidate Persistence",
              "fig2_rd_runs_again.png")

    # =========================================================================
    # Figure 3: RD Plot — Same Nuance Runs
    # =========================================================================
    print("  Figure 3: RD plot - Same Nuance Runs")
    rd_figure(df, "same_nuance_runs", "Pr(Same Nuance Runs in Next Election)",
              "Effect of 5% Threshold on Party Persistence",
              "fig3_rd_same_nuance.png")

    # =========================================================================
    # Figure 4: RD Plot — Next Vote Share (unconditional)
    # =========================================================================
    print("  Figure 4: RD plot - Next Vote Share (unconditional)")
    rd_figure(df, "next_vote_share_unconditional",
              "Next-Election Vote Share (%, 0 if doesn't run)",
              "Effect of 5% Threshold on Future Vote Share (Unconditional)",
              "fig4_rd_vote_share_uncond.png")

    # =========================================================================
    # Figure 5: RD Plot — Next Vote Share (conditional)
    # =========================================================================
    print("  Figure 5: RD plot - Next Vote Share (conditional)")
    runners = df[df["runs_again"] == 1].copy()
    rd_figure(runners, "next_vote_share",
              "Next-Election Vote Share (%, conditional on running)",
              "Effect of 5% Threshold on Future Vote Share (Conditional)",
              "fig5_rd_vote_share_cond.png")

    # =========================================================================
    # Figure 6: First Stage — Reimbursement
    # =========================================================================
    if "remboursement" in df.columns and df["remboursement"].notna().sum() > 100:
        print("  Figure 6: First stage - Reimbursement")
        rd_figure(df[df["remboursement"].notna()], "remboursement",
                  "Reimbursement Amount (€)",
                  "First Stage: Campaign Reimbursement at 5% Threshold",
                  "fig6_first_stage.png", x_range=(-5, 15))

    # =========================================================================
    # Figure 7: By Election Pair
    # =========================================================================
    print("  Figure 7: By election pair")
    pairs = df["election_pair"].unique()
    pair_results = []
    for pair in pairs:
        sub = df[df["election_pair"] == pair]
        valid = sub[["running_var", "runs_again"]].dropna()
        if len(valid) > 100:
            try:
                result = rdrobust(y=valid["runs_again"].values,
                                  x=valid["running_var"].values, c=0)
                pair_results.append({
                    "pair": pair,
                    "coef": result.coef.iloc[0, 0],
                    "se": result.se.iloc[0, 0],
                    "pv": result.pv.iloc[0, 0],
                })
            except Exception:
                pass

    if pair_results:
        fig, ax = plt.subplots(figsize=(8, 5))
        for i, r in enumerate(pair_results):
            color = "#08519c" if r["pv"] < 0.05 else GRAY
            ax.errorbar(r["coef"], i, xerr=1.96 * r["se"],
                       fmt="D", color=color, capsize=6, markersize=8,
                       markeredgecolor="white", markeredgewidth=0.5)
        ax.axvline(x=0, color="black", linestyle="--", alpha=0.3)
        ax.set_yticks(range(len(pair_results)))
        ax.set_yticklabels([r["pair"] for r in pair_results])
        ax.set_xlabel("RD Estimate: Effect on Pr(Runs Again)")
        ax.set_title("RD Estimates by Election Pair")
        sns.despine()
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "fig7_by_pair.png"), dpi=200, bbox_inches="tight")
        plt.close(fig)

    # =========================================================================
    # Figure 8: Bandwidth Sensitivity
    # =========================================================================
    print("  Figure 8: Bandwidth sensitivity")
    bw_results = []
    for bw in np.arange(1.0, 8.0, 0.5):
        valid = df[["running_var", "runs_again"]].dropna()
        try:
            result = rdrobust(y=valid["runs_again"].values,
                              x=valid["running_var"].values, c=0, h=bw)
            bw_results.append({
                "bandwidth": bw,
                "coef": result.coef.iloc[0, 0],
                "se": result.se.iloc[0, 0],
            })
        except Exception:
            pass

    if bw_results:
        bw_df = pd.DataFrame(bw_results)
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.fill_between(bw_df["bandwidth"],
                        bw_df["coef"] - 1.96 * bw_df["se"],
                        bw_df["coef"] + 1.96 * bw_df["se"],
                        alpha=0.2, color=BLUE)
        ax.plot(bw_df["bandwidth"], bw_df["coef"], "o-", color=BLUE,
                markersize=6, linewidth=1.5)
        ax.axhline(y=0, color="black", linestyle="--", alpha=0.3)

        # Mark MSE-optimal bandwidth
        try:
            result_opt = rdrobust(y=valid["runs_again"].values,
                                   x=valid["running_var"].values, c=0)
            opt_bw = result_opt.bws.iloc[0, 0]
            ax.axvline(x=opt_bw, color=RED, linestyle=":", alpha=0.5,
                      label=f"MSE-optimal BW = {opt_bw:.1f}")
            ax.legend(frameon=False)
        except Exception:
            pass

        ax.set_xlabel("Bandwidth (percentage points)")
        ax.set_ylabel("RD Estimate: Effect on Pr(Runs Again)")
        ax.set_title("Sensitivity of RD Estimate to Bandwidth Choice")
        sns.despine()
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "fig8_bandwidth_sensitivity.png"),
                    dpi=200, bbox_inches="tight")
        plt.close(fig)

    # =========================================================================
    # Figure 9: Placebo Cutoff Coefficients
    # =========================================================================
    print("  Figure 9: Placebo cutoffs")
    placebo_path = os.path.join(TABLE_DIR, "validity_placebo.csv")
    if os.path.exists(placebo_path):
        placebo_df = pd.read_csv(placebo_path)
        fig, ax = plt.subplots(figsize=(10, 6))
        for _, row in placebo_df.iterrows():
            is_real = row.get("is_real", row["cutoff"] == 5)
            color = "#08519c" if is_real else GRAY
            marker = "D" if is_real else "o"
            size = 10 if is_real else 7
            ax.errorbar(row["cutoff"], row["coef"], yerr=1.96 * row["se"],
                       fmt=marker, color=color, capsize=5, markersize=size,
                       markeredgecolor="white", markeredgewidth=0.5)
        ax.axhline(y=0, color="black", linestyle="-", alpha=0.2)
        ax.axvline(x=5, color=RED, linestyle="--", alpha=0.3)
        ax.set_xlabel("Cutoff (% of expressed votes)")
        ax.set_ylabel("RD Estimate")
        ax.set_title("Placebo Cutoff Test: Runs Again")
        ax.set_xticks(sorted(placebo_df["cutoff"].unique()))
        sns.despine()
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "fig9_placebo_cutoffs.png"),
                    dpi=200, bbox_inches="tight")
        plt.close(fig)

    print("\n  All figures generated!")
    print(f"  Output directory: {FIG_DIR}")
    figs = [f for f in os.listdir(FIG_DIR) if f.endswith(".png")]
    for f in sorted(figs):
        print(f"    {f}")


if __name__ == "__main__":
    main()
