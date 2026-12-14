"""Stage "Model Deploy (mlflow)": serve a model with `mlflow models serve` (REST API with
/ping, /version and /invocations) and wait until it answers.

python src/deploy.py --dataset all --env dev                      # model from the Model Train stage
python src/deploy.py --dataset all --env preprod                  # model from the state of the promote step
python src/deploy.py --dataset heart --model-uri models:/p2-heart-disease-classifier@Champion --port 5210
"""
import argparse
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from common import WORK, banner, datasets, load_config, read_state, utf8_console, write_state

# processes that must outlive the Jenkins step (prod) keep their pid file outside the workspace
PID_DIR = Path(os.environ.get("P2_PID_DIR", WORK / "pids"))


def wait_ready(url: str, proc, timeout=240) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if proc is not None and proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url + "/ping", timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(2)
    return False


def stop(ds: str, env: str):
    pid_file = PID_DIR / f"{env}-{ds}.pid"
    if not pid_file.exists():
        return
    pid = int(pid_file.read_text())
    cmdline = Path(f"/proc/{pid}/cmdline")
    if os.name != "nt" and (not cmdline.exists() or b"mlflow" not in cmdline.read_bytes()):
        # stale pid file (e.g. the container was restarted): never kill an unrelated process
        print(f"  no running {env} model server of {ds} (stale pid {pid})")
        pid_file.unlink(missing_ok=True)
        return
    try:
        if os.name == "nt":       # local Windows run: kill the whole process tree
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        else:                     # Linux (Jenkins): the server runs in its own process group
            os.killpg(pid, signal.SIGTERM)
        print(f"  stopped {env} model server of {ds} (pid {pid})")
        time.sleep(3)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    pid_file.unlink(missing_ok=True)


def start(ds: str, env: str, uri: str, port: int, host: str) -> str:
    stop(ds, env)
    log = WORK / "logs" / f"serve-{env}-{ds}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    PID_DIR.mkdir(parents=True, exist_ok=True)
    child_env = dict(os.environ)
    # Jenkins kills every process left by a step unless it carries this cookie (needed for prod)
    child_env["JENKINS_NODE_COOKIE"] = "dontKillMe"
    child_env["BUILD_ID"] = "dontKillMe"
    # the server starts uvicorn from the same virtual environment
    child_env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + child_env.get("PATH", "")
    # the server resolves models:/ URIs through the tracking server / model registry
    child_env["MLFLOW_TRACKING_URI"] = os.environ.get("MLFLOW_TRACKING_URI", load_config()["mlflow"]["tracking_uri"])
    cmd = [sys.executable, "-m", "mlflow", "models", "serve", "-m", uri, "--env-manager", "local",
           "-h", host, "-p", str(port), "--workers", "1"]
    print("  $ " + " ".join(cmd))
    kwargs = {"start_new_session": True} if os.name != "nt" else {
        "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    proc = subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT, env=child_env, **kwargs)
    (PID_DIR / f"{env}-{ds}.pid").write_text(str(proc.pid))
    url = f"http://127.0.0.1:{port}"
    if not wait_ready(url, proc):
        print(log.read_text()[-3000:])
        raise SystemExit(f"[{ds}] model server did not start on {url}")
    with urllib.request.urlopen(url + "/version", timeout=5) as r:
        version = r.read().decode()
    print(f"  {ds}: serving {uri} at {url} (pid {proc.pid}, mlflow {version}) - /ping OK")
    return url


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", default="dev", choices=["dev", "preprod", "prod"])
    ap.add_argument("--model-uri")
    ap.add_argument("--port", type=int)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    cfg = load_config()
    banner(f"Model Deploy (mlflow models serve) - {a.env}")
    for ds in datasets(a.dataset, cfg):
        uri = a.model_uri or read_state(ds, a.env)["model_uri"]
        port = a.port or cfg["serving"][a.env][ds]
        url = start(ds, a.env, uri, port, a.host)
        write_state(ds, a.env, serving_url=url, served_model_uri=uri)


if __name__ == "__main__":
    main()
