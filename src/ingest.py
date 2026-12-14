"""Stage "Data Ingest": download the datasets from OpenML, validate them, split train/test.

python src/ingest.py --dataset all
Output: work/data/<dataset>/{train.csv,test.csv,meta.json}
"""
import argparse
import hashlib
import json
import os

import pandas as pd
from sklearn.datasets import fetch_openml
from sklearn.model_selection import train_test_split

from common import WORK, banner, data_dir, datasets, load_config, utf8_console


def load(ds: str, spec: dict) -> pd.DataFrame:
    cache = os.environ.get("P2_DATA_CACHE", str(WORK / "openml_cache"))
    bunch = fetch_openml(data_id=spec["openml_id"], as_frame=True, data_home=cache)
    df = bunch.frame.copy()
    target = spec["target"]
    y = df.pop(target)
    if "positive_label" in spec:                      # heart: present/absent -> 1/0
        y = (y.astype(str) == spec["positive_label"]).astype(int)
    elif spec.get("binarize") == "median":            # boston: price -> above median 1/0
        y = (y.astype(float) > y.astype(float).median()).astype(int)
    X = df.apply(pd.to_numeric, errors="raise").astype("float64")   # categories (CHAS, RAD) -> numbers
    X["target"] = y.values
    return X


def validate(ds: str, df: pd.DataFrame):
    """Simple data checks - the pipeline stops here if the data is not usable."""
    problems = []
    if len(df) < 100:
        problems.append(f"only {len(df)} rows")
    if df.isna().any().any():
        problems.append(f"missing values in {list(df.columns[df.isna().any()])}")
    if df["target"].nunique() != 2:
        problems.append("target is not binary")
    minority = df["target"].value_counts(normalize=True).min()
    if minority < 0.2:
        problems.append(f"minority class only {minority:.1%}")
    if problems:
        raise SystemExit(f"[{ds}] data validation failed: " + "; ".join(problems))


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    a = ap.parse_args()
    cfg = load_config()
    for ds in datasets(a.dataset, cfg):
        spec = cfg["datasets"][ds]
        banner(f"Data Ingest: {spec['title']} (OpenML id {spec['openml_id']})")
        df = load(ds, spec)
        validate(ds, df)
        train, test = train_test_split(df, test_size=cfg["split"]["test_size"],
                                       random_state=cfg["split"]["random_state"], stratify=df["target"])
        out = data_dir(ds)
        out.mkdir(parents=True, exist_ok=True)
        train.to_csv(out / "train.csv", index=False)
        test.to_csv(out / "test.csv", index=False)
        meta = {
            "dataset": ds, "openml_id": spec["openml_id"], "rows": len(df),
            "features": [c for c in df.columns if c != "target"],
            "train_rows": len(train), "test_rows": len(test),
            "class_balance": {str(k): int(v) for k, v in df["target"].value_counts().sort_index().items()},
            "sha256": hashlib.sha256(pd.util.hash_pandas_object(df).values.tobytes()).hexdigest()[:16],
        }
        (out / "meta.json").write_text(json.dumps(meta, indent=2))
        print(f"rows={meta['rows']} features={len(meta['features'])} train={len(train)} test={len(test)} "
              f"classes={meta['class_balance']} sha256={meta['sha256']}")
        print(f"validation passed -> {out}")


if __name__ == "__main__":
    main()
