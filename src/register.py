"""Dev pipeline, last stage: "Save model in registry (mlflow) - assign alias 'Challenger'".

python src/register.py --dataset all --env dev
"""
import argparse

from common import banner, datasets, git_info, load_config, read_state, setup_mlflow, utf8_console, write_state
from mlflow import MlflowClient  # noqa: E402  (after common: sets MLflow env defaults)

DESCRIPTIONS = {
    "heart": "Binary classifier: heart disease present (1) / absent (0). OpenML heart-statlog (id 53).",
    "boston": "Binary classifier: Boston house value above (1) / below (0) the median price. OpenML boston (id 531).",
}


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", default="dev")
    a = ap.parse_args()
    cfg = load_config()
    mlflow = setup_mlflow(cfg)
    client = MlflowClient()
    alias = cfg["aliases"]["dev"]
    banner(f"Save model in registry (mlflow) - alias '{alias}'")
    for ds in datasets(a.dataset, cfg):
        st = read_state(ds, a.env)
        if not st.get("test_passed"):
            raise SystemExit(f"[{ds}] model test did not pass - not registering")
        name = st["registered_model"]
        mv = mlflow.register_model(st["model_uri"], name, tags={
            **git_info(), "pipeline": a.env, "dataset": ds, "model_type": st["model_type"],
            "test_accuracy": f"{st['test_accuracy']:.4f}", "test_f1": f"{st['test_f1']:.4f}"})
        client.update_registered_model(name, description=DESCRIPTIONS[ds])
        client.set_registered_model_alias(name, alias, mv.version)
        client.set_model_version_tag(name, mv.version, "validation_status", "dev-test-passed")
        write_state(ds, a.env, registered_version=mv.version)
        print(f"  {name} version {mv.version}  <- alias '{alias}'  ({st['model_type']}, run {st['run_id']})")


if __name__ == "__main__":
    main()
