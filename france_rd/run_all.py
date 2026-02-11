"""
run_all.py
Run the full analysis pipeline from data download to robustness checks.

Usage:
    python run_all.py           # Run everything
    python run_all.py 05 07     # Run only scripts 05 and 07
"""

import sys
import os
import importlib
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

SCRIPTS = [
    ("01_download_data", "Data Download/Generation"),
    ("02_parse_elections", "Parse Election Results"),
    ("03_parse_cnccfp", "Parse CNCCFP Data"),
    ("04_build_panel", "Build Candidate Panel"),
    ("05_summary_stats", "Summary Statistics"),
    ("06_first_stage", "First Stage Analysis"),
    ("07_rd_analysis", "Main RD Analysis"),
    ("08_validity_tests", "Validity Tests"),
    ("09_figures", "Publication Figures"),
    ("10_robustness", "Robustness Checks"),
]


def main():
    # Parse which scripts to run
    if len(sys.argv) > 1:
        targets = sys.argv[1:]
        scripts_to_run = [(s, d) for s, d in SCRIPTS if any(t in s for t in targets)]
    else:
        scripts_to_run = SCRIPTS

    print("=" * 70)
    print("FRANCE LEGISLATIVE ELECTIONS — RD ANALYSIS PIPELINE")
    print("=" * 70)
    print(f"\nRunning {len(scripts_to_run)} scripts:\n")
    for s, d in scripts_to_run:
        print(f"  {s}: {d}")
    print()

    results = []
    for script_name, description in scripts_to_run:
        print("\n" + "=" * 70)
        print(f"RUNNING: {script_name} — {description}")
        print("=" * 70)

        start = time.time()
        try:
            # Import and run the module
            if script_name in sys.modules:
                mod = importlib.reload(sys.modules[script_name])
            else:
                mod = importlib.import_module(script_name)
            mod.main()
            elapsed = time.time() - start
            results.append((script_name, "OK", elapsed))
            print(f"\n  Completed in {elapsed:.1f}s")
        except Exception as e:
            elapsed = time.time() - start
            results.append((script_name, f"FAILED: {e}", elapsed))
            print(f"\n  FAILED after {elapsed:.1f}s: {e}")
            import traceback
            traceback.print_exc()

    # Summary
    print("\n\n" + "=" * 70)
    print("PIPELINE SUMMARY")
    print("=" * 70)
    total_time = sum(r[2] for r in results)
    for script, status, elapsed in results:
        status_str = "OK" if status == "OK" else "FAIL"
        print(f"  [{status_str:4s}] {script:25s} ({elapsed:.1f}s)")
    print(f"\n  Total time: {total_time:.1f}s")

    # Check output
    fig_dir = os.path.join(BASE_DIR, "output", "figures")
    table_dir = os.path.join(BASE_DIR, "output", "tables")
    if os.path.exists(fig_dir):
        figs = [f for f in os.listdir(fig_dir) if f.endswith(".png")]
        print(f"\n  Figures generated: {len(figs)}")
    if os.path.exists(table_dir):
        tables = [f for f in os.listdir(table_dir) if f.endswith(".csv")]
        print(f"  Tables generated: {len(tables)}")


if __name__ == "__main__":
    main()
