"""Stage "Model Test": call the deployed MLflow model server with the hold-out test set and
check the quality gate (accuracy, F1, latency, response format). Exit code 1 = failed.

python src/model_test.py --dataset all --env dev
"""
import argparse
import json
import time
import urllib.request

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from common import banner, data_dir, datasets, load_config, read_state, setup_mlflow, utf8_console, write_state


def predict(url: str, X: pd.DataFrame):
    body = json.dumps({"dataframe_split": X.to_dict(orient="split")}).encode()
    req = urllib.request.Request(url + "/invocations", data=body, headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
    return out["predictions"], (time.perf_counter() - t0) * 1000


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", default="dev")
    a = ap.parse_args()
    cfg = load_config()
    gate = cfg["quality_gate"]
    mlflow = setup_mlflow(cfg)
    banner(f"Model Test ({a.env}) - gate: accuracy >= {gate['min_accuracy']}, F1 >= {gate['min_f1']}, "
           f"latency <= {gate['max_latency_ms']:.0f} ms")
    failed = []
    for ds in datasets(a.dataset, cfg):
        st = read_state(ds, a.env)
        test = pd.read_csv(data_dir(ds) / "test.csv")
        X, y = test.drop(columns="target"), test["target"]
        with urllib.request.urlopen(st["serving_url"] + "/ping", timeout=5) as r:
            assert r.status == 200
        preds, ms = predict(st["serving_url"], X)
        checks = {"response_rows": len(preds) == len(X), "binary_output": set(preds) <= {0, 1}}
        m = {"test_accuracy": accuracy_score(y, preds), "test_f1": f1_score(y, preds),
             "test_precision": precision_score(y, preds), "test_recall": recall_score(y, preds),
             "test_latency_ms": ms}
        checks["accuracy"] = m["test_accuracy"] >= gate["min_accuracy"]
        checks["f1"] = m["test_f1"] >= gate["min_f1"]
        checks["latency"] = ms <= gate["max_latency_ms"]
        ok = all(checks.values())
        print(f"  {ds:7s} rows={len(X)} accuracy={m['test_accuracy']:.3f} f1={m['test_f1']:.3f} "
              f"precision={m['test_precision']:.3f} recall={m['test_recall']:.3f} latency={ms:.0f} ms "
              f"-> {'PASSED' if ok else 'FAILED ' + str([k for k, v in checks.items() if not v])}")
        # results go to the MLflow run that produced the model
        with mlflow.start_run(run_id=st["run_id"]):
            mlflow.log_metrics({f"{a.env}_{k}": float(v) for k, v in m.items()})
            mlflow.set_tag(f"{a.env}_model_test", "passed" if ok else "failed")
        write_state(ds, a.env, test_passed=ok, **{k: float(v) for k, v in m.items()})
        if not ok:
            failed.append(ds)
    if failed:
        raise SystemExit(f"MODEL TEST FAILED for: {', '.join(failed)}")
    print("MODEL TEST PASSED for all datasets")


if __name__ == "__main__":
    main()
