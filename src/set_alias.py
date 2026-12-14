"""Pre-prod pipeline, last stage: "Update alias of model - 'Challenger-post-test'".
The version that was tested (alias Challenger-pre-test) additionally gets the alias
Challenger-post-test, which the prod pipeline loads.

python src/set_alias.py --dataset all --env preprod --from-alias Challenger-pre-test --to-alias Challenger-post-test
"""
import argparse

from common import banner, datasets, load_config, read_state, setup_mlflow, utf8_console, write_state
from mlflow import MlflowClient  # noqa: E402  (after common: sets MLflow env defaults)


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", default="preprod")
    ap.add_argument("--from-alias", required=True)
    ap.add_argument("--to-alias", required=True)
    a = ap.parse_args()
    cfg = load_config()
    setup_mlflow(cfg)
    client = MlflowClient()
    banner(f"Update alias: @{a.from_alias} -> '{a.to_alias}'")
    for ds in datasets(a.dataset, cfg):
        st = read_state(ds, a.env)
        if not st.get("test_passed"):
            raise SystemExit(f"[{ds}] model test did not pass - alias not updated")
        name = cfg["datasets"][ds]["registered_model"]
        mv = client.get_model_version_by_alias(name, a.from_alias)
        client.set_registered_model_alias(name, a.to_alias, mv.version)
        client.set_model_version_tag(name, mv.version, "validation_status", f"{a.env}-test-passed")
        write_state(ds, a.env, post_test_version=mv.version)
        aliases = client.get_model_version(name, mv.version).aliases
        print(f"  {name} version {mv.version}: aliases now {sorted(aliases)}")


if __name__ == "__main__":
    main()
