"""
Run the whole project end to end. Usage: python scripts/run_all.py [--skip train tests ...]
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    ("ingest", "Ingest and validate data (Module 1)", ["-m", "src.ingestion.pipeline"]),
    ("eda", "Exploratory analysis (Module 2)", ["-m", "src.analysis.run_eda"]),
    ("train", "Train, compare and save the model (Module 3)", ["-m", "src.ml.train"]),
    ("synthetic", "Generate synthetic usage, billing and support rows", ["-m", "src.db.synthetic"]),
    ("score", "Score and segment customers, store history (Module 4)", ["-m", "src.ml.segment_run"]),
    ("validate", "Validate on unseen customers", ["-m", "src.ml.validate_unseen"]),
    ("campaign_demo", "SYNTHETIC campaign demo (Module 5)", ["-m", "src.campaigns.demo"]),
    ("reports", "Executive dashboard and reports (Module 6)", ["-m", "src.reporting.build"]),
    ("schema", "Export schema and sample data", ["-m", "src.db.export_schema"]),
    ("tests", "Run the automated tests", ["-m", "pytest", "-q"]),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", nargs="*", default=[], choices=[s[0] for s in STEPS])
    args = ap.parse_args()
    
    for key, title, cmd in STEPS:
        if key in args.skip:
            print(f"-- skipped: {title}")
            continue
        print(f"\n=== {title} ===", flush=True)
        start = time.time()
        if subprocess.run([sys.executable, *cmd], cwd=ROOT).returncode != 0:
            raise SystemExit(f"\nStopped: '{title}' failed. Fix it, then re-run with --skip for the steps already done.")
        print(f"--- done in {time.time() - start:.0f}s")
    print("\nAll steps finished. Start the API with: uvicorn src.api.main:app --reload")




if __name__ == "__main__":
    main()