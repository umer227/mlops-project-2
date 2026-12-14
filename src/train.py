"""Stage "Model Train": train Random Forest and Logistic Regression on each dataset,
track every run in MLflow (params, metrics, dataset, model) and pick the best model.

python src/train.py --dataset all --env dev
"""
import argparse
import warnings

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from common import banner, data_dir, datasets, git_info, load_config, setup_mlflow, utf8_console, write_state
from mlflow.models import infer_signature  # noqa: E402  (after common: sets MLflow env defaults)

# types inside the saved models that skops (MLflow's safe model format) must be told to trust
SKOPS_TRUSTED = ["sklearn.tree._tree.Tree"]
# the class label (0/1) is an integer column on purpose - the hint is not relevant here
warnings.filterwarnings("ignore", message="Hint: Inferred schema contains integer")


def build(kind: str, params: dict):
    if kind == "random_forest":
        return RandomForestClassifier(**params)
    return Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(**params))])


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", default="dev")
    a = ap.parse_args()
    cfg = load_config()
    mlflow = setup_mlflow(cfg, a.env)
    tags = git_info()

    for ds in datasets(a.dataset, cfg):
        spec = cfg["datasets"][ds]
        train = pd.read_csv(data_dir(ds) / "train.csv")
        X, y = train.drop(columns="target"), train["target"]
        banner(f"Model Train: {spec['title']}  ({len(X)} rows, {X.shape[1]} features)")
        results = []
        for kind, params in cfg["models"].items():
            model = build(kind, params)
            cv = cross_validate(model, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=42),
                                scoring=["accuracy", "f1", "roc_auc"])
            model.fit(X, y)
            with mlflow.start_run(run_name=f"{ds}-{kind}") as run:
                mlflow.set_tags({**tags, "dataset": ds, "model_type": kind, "stage": "train",
                                 "pipeline": a.env})
                mlflow.log_params({"model_type": kind, "dataset": ds, "openml_id": spec["openml_id"],
                                   "train_rows": len(X), **params})
                metrics = {f"cv_{m}": float(cv[f"test_{m}"].mean()) for m in ("accuracy", "f1", "roc_auc")}
                metrics["cv_f1_std"] = float(cv["test_f1"].std())
                metrics["train_accuracy"] = float(accuracy_score(y, model.predict(X)))
                metrics["train_f1"] = float(f1_score(y, model.predict(X)))
                metrics["train_roc_auc"] = float(roc_auc_score(y, model.predict_proba(X)[:, 1]))
                mlflow.log_metrics(metrics)
                mlflow.log_input(mlflow.data.from_pandas(train, targets="target", name=f"{ds}-train"),
                                 context="training")
                info = mlflow.sklearn.log_model(
                    model, name="model", signature=infer_signature(X, model.predict(X)),
                    input_example=X.head(3), skops_trusted_types=SKOPS_TRUSTED)
                results.append((metrics["cv_f1"], kind, run.info.run_id, info.model_uri, metrics))
                print(f"  {kind:20s} cv_accuracy={metrics['cv_accuracy']:.3f} cv_f1={metrics['cv_f1']:.3f} "
                      f"cv_roc_auc={metrics['cv_roc_auc']:.3f}  run_id={run.info.run_id}")
        best = max(results)
        _, kind, run_id, uri, metrics = best
        print(f"  best model: {kind} (cv_f1={metrics['cv_f1']:.3f}) -> {uri}")
        with mlflow.start_run(run_id=run_id):
            mlflow.set_tag("selected_as_best", "true")
        write_state(ds, a.env, run_id=run_id, model_type=kind, model_uri=uri,
                    cv_f1=metrics["cv_f1"], cv_accuracy=metrics["cv_accuracy"],
                    registered_model=spec["registered_model"])


if __name__ == "__main__":
    main()
