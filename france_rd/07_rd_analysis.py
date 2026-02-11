"""
07_rd_analysis.py
Main RD estimates using rdrobust.

Input: data/final/rd_panel.csv
Output: output/tables/rd_main_results.csv, output/figures/rd_plot_*.png
"""

import os
import warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rdrobust import rdrobust

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
TABLE_DIR = os.path.join(BASE_DIR, "output", "tables")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
os.makedirs(TABLE_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)


def run_rd(y, x, label, covs=None):
    """Run rdrobust and return results as a dict."""
    valid = pd.DataFrame({"y": y, "x": x}).dropna()
    if len(valid) < 100:
        print(f"  {label}: insufficient observations ({len(valid)})")
        return None

    try:
        kwargs = dict(y=valid["y"].values, x=valid["x"].values, c=0)
        result = rdrobust(**kwargs)

        coef = result.coef.iloc[0, 0]
        se = result.se.iloc[0, 0]
        pv = result.pv.iloc[0, 0]
        ci_l = result.ci.iloc[0, 0]
        ci_u = result.ci.iloc[0, 1]
        bw = result.bws.iloc[0, 0]
        n_left = result.N_h.iloc[0, 0] if hasattr(result.N_h, 'iloc') else result.N_h[0]
        n_right = result.N_h.iloc[0, 1] if hasattr(result.N_h, 'iloc') else result.N_h[1]

        print(f"  {label}:")
        print(f"    Coef = {coef:.4f} (SE = {se:.4f}), p = {pv:.4f}")
        print(f"    95% CI: [{ci_l:.4f}, {ci_u:.4f}]")
        print(f"    Bandwidth: {bw:.2f}, N: {n_left:.0f} (left) / {n_right:.0f} (right)")

        return {
            "outcome": label,
            "coef": coef,
            "se": se,
            "pvalue": pv,
            "ci_lower": ci_l,
            "ci_upper": ci_u,
            "bandwidth": bw,
            "n_left": n_left,
            "n_right": n_right,
            "n_total": len(valid),
        }
    except Exception as e:
        print(f"  {label}: RD estimation error: {e}")
        return None


def rd_plot(x, y, label, filename, n_bins=30, x_range=(-5, 8)):
    """Create an RD plot with binned scatter and local polynomial fits."""
    valid = pd.DataFrame({"x": x, "y": y}).dropna()
    valid = valid[(valid["x"] >= x_range[0]) & (valid["x"] <= x_range[1])]

    if len(valid) < 50:
        return

    fig, ax = plt.subplots(figsize=(10, 6))

    # Binned scatter
    bins = pd.cut(valid["x"], bins=n_bins)
    grouped = valid.groupby(bins, observed=True).agg({"x": "mean", "y": "mean"}).dropna()

    # Color bins by side of cutoff
    for _, row in grouped.iterrows():
        color = "steelblue" if row["x"] < 0 else "coral"
        ax.scatter(row["x"], row["y"], color=color, s=50, alpha=0.8, zorder=5)

    # Local polynomial fits on each side
    for side, color in [("left", "darkblue"), ("right", "darkred")]:
        if side == "left":
            sub = valid[valid["x"] < 0]
        else:
            sub = valid[valid["x"] >= 0]

        if len(sub) > 20:
            # Linear fit
            z = np.polyfit(sub["x"], sub["y"], 1)
            p = np.poly1d(z)
            xs = np.linspace(sub["x"].min(), sub["x"].max(), 200)
            ax.plot(xs, p(xs), color=color, linewidth=2)

            # Confidence band (approximate)
            from scipy import stats
            n = len(sub)
            y_pred = p(sub["x"])
            residuals = sub["y"] - y_pred
            se = np.sqrt(np.sum(residuals**2) / (n - 2))
            x_mean = sub["x"].mean()
            x_var = np.sum((sub["x"] - x_mean)**2)
            se_pred = se * np.sqrt(1/n + (xs - x_mean)**2 / x_var)
            t_val = stats.t.ppf(0.975, n - 2)
            ax.fill_between(xs, p(xs) - t_val * se_pred, p(xs) + t_val * se_pred,
                           alpha=0.15, color=color)

    ax.axvline(x=0, color="red", linestyle="--", linewidth=1.5, alpha=0.7)
    ax.set_xlabel("Vote Share - 5% (Running Variable)")
    ax.set_ylabel(label)
    ax.set_title(f"RD Plot: {label}")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, filename), dpi=150)
    plt.close(fig)
    print(f"    Plot saved: {filename}")


def main():
    print("=" * 60)
    print("Main RD Analysis")
    print("=" * 60)

    df = pd.read_csv(os.path.join(FINAL_DIR, "rd_panel.csv"))
    print(f"  Panel: {len(df)} observations")

    results = []

    # =========================================================================
    # 1. Primary outcome: Runs again in next election
    # =========================================================================
    print("\n--- Outcome 1: Runs Again ---")
    res = run_rd(df["runs_again"], df["running_var"], "Runs Again")
    if res:
        results.append(res)
    rd_plot(df["running_var"], df["runs_again"], "Pr(Runs Again)",
            "rd_plot_runs_again.png")

    # =========================================================================
    # 2. Same nuance candidate runs
    # =========================================================================
    print("\n--- Outcome 2: Same Nuance Runs ---")
    res = run_rd(df["same_nuance_runs"], df["running_var"], "Same Nuance Runs")
    if res:
        results.append(res)
    rd_plot(df["running_var"], df["same_nuance_runs"], "Pr(Same Nuance Runs)",
            "rd_plot_same_nuance_runs.png")

    # =========================================================================
    # 3. Next-election vote share (conditional on running)
    # =========================================================================
    print("\n--- Outcome 3: Next Vote Share (Conditional) ---")
    runners = df[df["runs_again"] == 1]
    res = run_rd(runners["next_vote_share"], runners["running_var"],
                 "Next Vote Share (cond)")
    if res:
        results.append(res)
    rd_plot(runners["running_var"], runners["next_vote_share"],
            "Next Vote Share (%) [Conditional]",
            "rd_plot_next_vote_share_cond.png")

    # =========================================================================
    # 4. Next-election vote share (unconditional, 0 if doesn't run)
    # =========================================================================
    print("\n--- Outcome 4: Next Vote Share (Unconditional) ---")
    res = run_rd(df["next_vote_share_unconditional"], df["running_var"],
                 "Next Vote Share (uncond)")
    if res:
        results.append(res)
    rd_plot(df["running_var"], df["next_vote_share_unconditional"],
            "Next Vote Share (%) [Unconditional]",
            "rd_plot_next_vote_share_uncond.png")

    # =========================================================================
    # 5. Campaign expenditure in next election (if available)
    # =========================================================================
    if "depenses" in df.columns and df["depenses"].notna().sum() > 100:
        print("\n--- Outcome 5: Campaign Expenditure ---")
        res = run_rd(df["depenses"], df["running_var"], "Campaign Expenditure")
        if res:
            results.append(res)

    # =========================================================================
    # 6. By election pair
    # =========================================================================
    print("\n\n--- By Election Pair ---")
    for pair in df["election_pair"].unique():
        sub = df[df["election_pair"] == pair]
        print(f"\n  Pair: {pair} (N={len(sub)})")
        res = run_rd(sub["runs_again"], sub["running_var"],
                     f"Runs Again ({pair})")
        if res:
            results.append(res)

    # =========================================================================
    # Save results table
    # =========================================================================
    if results:
        results_df = pd.DataFrame(results)
        results_path = os.path.join(TABLE_DIR, "rd_main_results.csv")
        results_df.to_csv(results_path, index=False, float_format="%.4f")
        print(f"\n  Results table saved: {results_path}")
        print("\n" + results_df.to_string(index=False))

    # =========================================================================
    # Coefficient plot
    # =========================================================================
    main_results = [r for r in results if r["outcome"] in
                    ["Runs Again", "Same Nuance Runs",
                     "Next Vote Share (cond)", "Next Vote Share (uncond)"]]
    if main_results:
        fig, ax = plt.subplots(figsize=(8, 5))
        y_pos = list(range(len(main_results)))
        for i, r in enumerate(main_results):
            color = "darkblue" if r["pvalue"] < 0.05 else "gray"
            ax.errorbar(r["coef"], i, xerr=1.96 * r["se"],
                       fmt="o", color=color, capsize=5, markersize=8)
        ax.axvline(x=0, color="red", linestyle="--", alpha=0.5)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([r["outcome"] for r in main_results])
        ax.set_xlabel("RD Estimate (τ)")
        ax.set_title("Main RD Results: Effect of 5% Threshold Eligibility")
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "rd_coefficient_plot.png"), dpi=150)
        plt.close(fig)
        print(f"\n  Coefficient plot saved: rd_coefficient_plot.png")

    print("\n  Done!")


if __name__ == "__main__":
    main()
