"""Prints a short summary of the current build's model results (used in the failure e-mail).

python src/report_state.py --env dev
"""
import argparse
import json

from common import WORK


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", default="dev")
    a = ap.parse_args()
    files = sorted((WORK / "state").glob(f"{a.env}-*.json"))
    if not files:
        print("(no model results - the pipeline failed before the Model Test stage)")
    keys = ["model_type", "served_model_uri", "test_accuracy", "test_f1", "test_precision", "test_recall",
            "test_latency_ms", "test_passed", "registered_version", "source_version"]
    for f in files:
        st = json.loads(f.read_text())
        print(f"[{f.stem.split('-', 1)[1]}]")
        for k in keys:
            if k in st:
                v = st[k]
                print(f"  {k:18s} {v:.3f}" if isinstance(v, float) else f"  {k:18s} {v}")


if __name__ == "__main__":
    main()
