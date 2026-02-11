"""
06_first_stage.py
Verify the first stage: reimbursement jumps sharply at 5%.

Input: data/final/rd_panel.csv
Output: output/figures/first_stage_*.png, output/tables/first_stage.csv
"""

import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rdrobust import rdrobust

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_DIR = os.path.join(BASE_DIR, "data", "final")
TABLE_DIR = os.path.join(BASE_DIR, "output", "tables")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
os.makedirs(TABLE_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)


def binscatter(x, y, n_bins=40, x_range=None):
    """Create binned scatter data."""
    if x_range:
        mask = (x >= x_range[0]) & (x <= x_range[1])
        x = x[mask]
        y = y[mask]

    bins = pd.qcut(x, q=n_bins, duplicates="drop")
    grouped = pd.DataFrame({"x": x, "y": y, "bin": bins}).groupby("bin", observed=True)
    return grouped["x"].mean(), grouped["y"].mean()


def main():
    print("=" * 60)
    print("First Stage: Reimbursement at the 5% Threshold")
    print("=" * 60)

    df = pd.read_csv(os.path.join(FINAL_DIR, "rd_panel.csv"))

    # Check if we have reimbursement data
    has_finance = "remboursement" in df.columns and df["remboursement"].notna().sum() > 100

    if has_finance:
        print(f"\n  Finance data available: {df['remboursement'].notna().sum()} observations")

        # =====================================================================
        # Figure: Reimbursement amount vs vote share
        # =====================================================================
        df_fs = df[df["remboursement"].notna()].copy()

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        # Panel A: Full range
        ax = axes[0]
        x_bins, y_bins = binscatter(df_fs["running_var"], df_fs["remboursement"],
                                     n_bins=50, x_range=(-5, 20))
        ax.scatter(x_bins, y_bins, color="steelblue", s=40, alpha=0.7, zorder=5)
        ax.axvline(x=0, color="red", linestyle="--", linewidth=1.5, alpha=0.7)
        ax.set_xlabel("Vote Share - 5% (Running Variable)")
        ax.set_ylabel("Reimbursement (€)")
        ax.set_title("A: Reimbursement vs. Vote Share")

        # Panel B: Near threshold with local polynomial
        ax = axes[1]
        near = df_fs[df_fs["running_var"].abs() <= 5]
        x_bins, y_bins = binscatter(near["running_var"], near["remboursement"],
                                     n_bins=30, x_range=(-5, 5))
        ax.scatter(x_bins, y_bins, color="steelblue", s=40, alpha=0.7, zorder=5)
        ax.axvline(x=0, color="red", linestyle="--", linewidth=1.5, alpha=0.7)

        # Fit local polynomials on each side
        for side, color in [("left", "darkblue"), ("right", "darkred")]:
            if side == "left":
                mask = near["running_var"] < 0
            else:
                mask = near["running_var"] >= 0
            sub = near[mask]
            if len(sub) > 10:
                z = np.polyfit(sub["running_var"], sub["remboursement"], 1)
                p = np.poly1d(z)
                xs = np.linspace(sub["running_var"].min(), sub["running_var"].max(), 100)
                ax.plot(xs, p(xs), color=color, linewidth=2)

        ax.set_xlabel("Vote Share - 5% (Running Variable)")
        ax.set_ylabel("Reimbursement (€)")
        ax.set_title("B: Near Threshold (±5pp)")

        fig.suptitle("First Stage: Reimbursement Jump at 5%", fontsize=14, y=1.02)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "first_stage_reimbursement.png"), dpi=150,
                    bbox_inches="tight")
        plt.close(fig)
        print(f"  Figure saved: first_stage_reimbursement.png")

        # =====================================================================
        # Figure: Reimbursement indicator (binary)
        # =====================================================================
        df_fs["reimbursed_binary"] = (df_fs["remboursement"] > 0).astype(int)

        fig, ax = plt.subplots(figsize=(10, 6))
        x_bins, y_bins = binscatter(df_fs["running_var"], df_fs["reimbursed_binary"],
                                     n_bins=40, x_range=(-5, 10))
        ax.scatter(x_bins, y_bins, color="steelblue", s=40, alpha=0.7, zorder=5)
        ax.axvline(x=0, color="red", linestyle="--", linewidth=1.5, alpha=0.7)

        # Local polynomial fits
        for side in ["left", "right"]:
            if side == "left":
                mask = (df_fs["running_var"] < 0) & (df_fs["running_var"] >= -5)
            else:
                mask = (df_fs["running_var"] >= 0) & (df_fs["running_var"] <= 10)
            sub = df_fs[mask]
            if len(sub) > 10:
                z = np.polyfit(sub["running_var"], sub["reimbursed_binary"], 1)
                p = np.poly1d(z)
                xs = np.linspace(sub["running_var"].min(), sub["running_var"].max(), 100)
                ax.plot(xs, np.clip(p(xs), 0, 1),
                        color="darkblue" if side == "left" else "darkred", linewidth=2)

        ax.set_xlabel("Vote Share - 5% (Running Variable)")
        ax.set_ylabel("Pr(Reimbursed)")
        ax.set_title("First Stage: Probability of Receiving Reimbursement")
        ax.set_ylim(-0.05, 1.05)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG_DIR, "first_stage_reimbursed_binary.png"), dpi=150)
        plt.close(fig)
        print(f"  Figure saved: first_stage_reimbursed_binary.png")

        # =====================================================================
        # RD estimate on reimbursement (first stage)
        # =====================================================================
        print("\n  First stage RD estimates:")

        # Binary: reimbursed
        valid = df_fs[["running_var", "reimbursed_binary"]].dropna()
        if len(valid) > 100:
            try:
                result = rdrobust(
                    y=valid["reimbursed_binary"].values,
                    x=valid["running_var"].values,
                    c=0,
                )
                print(f"\n  Pr(Reimbursed):")
                print(f"    Coefficient: {result.coef.iloc[0, 0]:.3f}")
                print(f"    SE: {result.se.iloc[0, 0]:.3f}")
                print(f"    p-value: {result.pv.iloc[0, 0]:.4f}")
                print(f"    Bandwidth: {result.bws.iloc[0, 0]:.2f}")
                print(f"    N (left/right): {result.N_h}")
            except Exception as e:
                print(f"    RD estimation error: {e}")

        # Continuous: reimbursement amount
        valid = df_fs[["running_var", "remboursement"]].dropna()
        if len(valid) > 100:
            try:
                result = rdrobust(
                    y=valid["remboursement"].values,
                    x=valid["running_var"].values,
                    c=0,
                )
                print(f"\n  Reimbursement Amount (€):")
                print(f"    Coefficient: {result.coef.iloc[0, 0]:.0f}")
                print(f"    SE: {result.se.iloc[0, 0]:.0f}")
                print(f"    p-value: {result.pv.iloc[0, 0]:.4f}")
                print(f"    Bandwidth: {result.bws.iloc[0, 0]:.2f}")
            except Exception as e:
                print(f"    RD estimation error: {e}")

        # =====================================================================
        # Compliance rate
        # =====================================================================
        above = df_fs[df_fs["running_var"] >= 0]
        below = df_fs[df_fs["running_var"] < 0]
        compliance_above = above["reimbursed_binary"].mean() if len(above) > 0 else 0
        compliance_below = below["reimbursed_binary"].mean() if len(below) > 0 else 0
        print(f"\n  Compliance rate:")
        print(f"    Above 5%: {compliance_above:.1%} reimbursed")
        print(f"    Below 5%: {compliance_below:.1%} reimbursed")
        print(f"    Jump in compliance: {compliance_above - compliance_below:.1%}")

        # Save first stage results
        fs_results = pd.DataFrame([
            {"Outcome": "Pr(Reimbursed)", "Mean_Below": compliance_below,
             "Mean_Above": compliance_above, "Jump": compliance_above - compliance_below},
            {"Outcome": "Reimbursement (€)", "Mean_Below": below["remboursement"].mean(),
             "Mean_Above": above["remboursement"].mean(),
             "Jump": above["remboursement"].mean() - below["remboursement"].mean()},
        ])
        fs_path = os.path.join(TABLE_DIR, "first_stage.csv")
        fs_results.to_csv(fs_path, index=False, float_format="%.2f")
        print(f"\n  Table saved: {fs_path}")

    else:
        print("\n  No finance data available. Skipping first stage analysis.")
        print("  (Download CNCCFP data and re-run pipeline to enable this.)")

    print("\n  Done!")


if __name__ == "__main__":
    main()
