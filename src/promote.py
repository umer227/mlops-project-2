"""Pre-prod and prod pipelines, first two stages:
  1. "Load the model (<source alias>)"        - models:/<name>@<source alias>
  2. "Log and Register the model - assign alias '<target alias>'" - new MLflow run in the
     environment's experiment, new model version in the registry, alias moved to it.

python src/promote.py --dataset all --env preprod --from-alias Challenger --to-alias Challenger-pre-test
python src/promote.py --dataset all --env prod --from-alias Challenger-post-test --to-alias Champion
"""
import argparse

from common import (banner, datasets, git_info, load_config, setup_mlflow, utf8_console,
                    write_state)
from mlflow import MlflowClient  # noqa: E402  (after common: sets MLflow env defaults)
from train import SKOPS_TRUSTED


def load_step(client, mlflow, name, alias, ds):
    """Stage 1: load the model behind the alias (fails if the alias does not exist)."""
    mv = client.get_model_version_by_alias(name, alias)
    model = mlflow.sklearn.load_model(f"models:/{name}@{alias}")
    print(f"  [{ds}] loaded models:/{name}@{alias} -> version {mv.version} "
          f"({type(model).__name__}, source run {mv.run_id})")
    return mv, model


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", required=True, choices=["preprod", "prod"])
    ap.add_argument("--from-alias", required=True)
    ap.add_argument("--to-alias", required=True)
    ap.add_argument("--step", choices=["load", "register", "all"], default="all")
    a = ap.parse_args()
    cfg = load_config()
    mlflow = setup_mlflow(cfg, a.env)
    client = MlflowClient()
    banner(f"{a.env}: load model @{a.from_alias}  ->  log + register with alias '{a.to_alias}'")
    for ds in datasets(a.dataset, cfg):
        name = cfg["datasets"][ds]["registered_model"]
        src, model = load_step(client, mlflow, name, a.from_alias, ds)
        write_state(ds, a.env, registered_model=name, source_version=src.version, source_alias=a.from_alias)
        if a.step == "load":
            continue
        # keep the input/output schema of the source version (used by the model server)
        src_info = mlflow.models.get_model_info(f"models:/{name}@{a.from_alias}")
        with mlflow.start_run(run_name=f"{ds}-{a.env}-{a.to_alias}") as run:
            mlflow.set_tags({**git_info(), "dataset": ds, "pipeline": a.env, "stage": "promote",
                             "source_model": f"{name}@{a.from_alias}", "source_version": src.version})
            mlflow.log_params({"source_model_version": src.version, "source_alias": a.from_alias,
                               "target_alias": a.to_alias, "model_class": type(model).__name__})
            # copy the training metrics of the source version, for comparison in the MLflow UI
            src_run = client.get_run(src.run_id)
            mlflow.log_metrics({k: v for k, v in src_run.data.metrics.items() if k.startswith("cv_")})
            info = mlflow.sklearn.log_model(model, name="model", registered_model_name=name,
                                            signature=src_info.signature,
                                            skops_trusted_types=SKOPS_TRUSTED)
        version = info.registered_model_version
        client.set_registered_model_alias(name, a.to_alias, version)
        client.set_model_version_tag(name, version, "pipeline", a.env)
        client.set_model_version_tag(name, version, "model_type", src.tags.get("model_type", ""))
        client.set_model_version_tag(name, version, "promoted_from", f"v{src.version} (@{a.from_alias})")
        for k, v in git_info().items():
            client.set_model_version_tag(name, version, k, v)
        write_state(ds, a.env, run_id=run.info.run_id, model_uri=f"models:/{name}@{a.to_alias}",
                    registered_version=version, model_type=src.tags.get("model_type", ""))
        print(f"  [{ds}] logged run {run.info.run_id}, registered {name} version {version} "
              f"<- alias '{a.to_alias}'")


if __name__ == "__main__":
    main()
