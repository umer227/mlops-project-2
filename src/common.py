"""Shared helpers for all pipeline scripts: configuration, paths, MLflow set-up, state files."""
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_FILE = ROOT / "config" / "pipeline.yaml"
# work directory: data, state between stages, server logs (Jenkins: inside the build workspace)
WORK = Path(os.environ.get("P2_WORK_DIR", ROOT / "work"))

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")


def utf8_console():
    """MLflow prints emoji; the Windows console code page cannot encode them."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        except AttributeError:
            pass


def load_config() -> dict:
    cfg = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8"))
    # environment overrides (used e.g. to change the quality gate without a commit)
    for key in ("min_accuracy", "min_f1", "max_latency_ms"):
        env = os.environ.get(f"P2_{key.upper()}")
        if env:
            cfg["quality_gate"][key] = float(env)
    return cfg


def datasets(arg: str, cfg: dict) -> list:
    return list(cfg["datasets"]) if arg == "all" else [arg]


def setup_mlflow(cfg: dict, env: str | None = None):
    import mlflow
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", cfg["mlflow"]["tracking_uri"]))
    if env:
        mlflow.set_experiment(cfg["mlflow"]["experiments"][env])
    return mlflow


def git_info() -> dict:
    """Commit / branch of the code being built (Jenkins env vars first, then git)."""
    info = {
        "git_commit": os.environ.get("GIT_COMMIT", ""),
        "git_branch": os.environ.get("BRANCH_NAME", ""),
        "jenkins_build": os.environ.get("BUILD_TAG", "local"),
        "jenkins_build_url": os.environ.get("BUILD_URL", ""),
    }
    if not info["git_commit"]:
        try:
            info["git_commit"] = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
        except Exception:  # noqa: BLE001
            pass
    return {k: v for k, v in info.items() if v}


def data_dir(ds: str) -> Path:
    return WORK / "data" / ds


def state_file(ds: str, env: str) -> Path:
    return WORK / "state" / f"{env}-{ds}.json"


def write_state(ds: str, env: str, **values) -> dict:
    f = state_file(ds, env)
    f.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(f.read_text()) if f.exists() else {}
    state.update(values)
    f.write_text(json.dumps(state, indent=2))
    return state


def read_state(ds: str, env: str) -> dict:
    f = state_file(ds, env)
    if not f.exists():
        raise SystemExit(f"state file {f} not found - did the previous stage run?")
    return json.loads(f.read_text())


def banner(text: str):
    print("=" * 78)
    print(text)
    print("=" * 78, flush=True)
