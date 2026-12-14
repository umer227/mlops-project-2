"""Stop the temporary model servers of a pipeline (dev / pre-prod test deployments).

python src/undeploy.py --dataset all --env dev
"""
import argparse

from common import datasets, load_config, utf8_console
from deploy import stop


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="all")
    ap.add_argument("--env", default="dev")
    a = ap.parse_args()
    for ds in datasets(a.dataset, load_config()):
        stop(ds, a.env)


if __name__ == "__main__":
    main()
