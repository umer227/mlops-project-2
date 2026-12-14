"""Prints the MLflow model registry of Project 2: every version with its aliases and tags.

.venv\\Scripts\\python.exe scripts\\show_registry.py
"""
import os
import sys

os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
from mlflow import MlflowClient  # noqa: E402

client = MlflowClient(os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5002"))
for exp in client.search_experiments(filter_string="name LIKE 'p2-%'"):
    runs = client.search_runs([exp.experiment_id], max_results=1000)
    print(f"experiment {exp.name:11s} id={exp.experiment_id}  runs={len(runs)}")
for rm in client.search_registered_models(filter_string="name LIKE 'p2-%'"):
    print(f"\n{rm.name}")
    print(f"  {'ver':3s} {'pipeline':8s} {'model':20s} {'branch/tag':15s} {'aliases':42s} validation")
    for v in sorted(client.search_model_versions(f"name='{rm.name}'"), key=lambda v: int(v.version)):
        mv = client.get_model_version(rm.name, v.version)        # includes the aliases
        t = mv.tags
        print(f"  v{mv.version:<2} {t.get('pipeline', ''):8s} {t.get('model_type', ''):20s} "
              f"{t.get('git_branch', ''):15s} {', '.join(sorted(mv.aliases)) or '-':42s} "
              f"{t.get('validation_status', '')}")
sys.stdout.flush()
