# MLOps Project 2 – MLOps Deployment (Jenkins multibranch + MLflow)

**M. Umer** (SAP ID 70154603) · The University of Lahore · MLOps · instructor M. Sikandar Hayat

Report: [`docs/report/MLOps_Project_2_MLOps_Deployment.pdf`](docs/report/MLOps_Project_2_MLOps_Deployment.pdf) (DOCX next to it).

A Jenkins **multibranch pipeline** builds this repository. The Git event decides which pipeline runs
(all pipelines live in the **Jenkins Shared Library** in [`shared-library/`](shared-library)):

| Git event | Jenkins pipeline | What it does (MLflow) |
|---|---|---|
| push to `dev` | **dev** | Data Ingest → Model Train (Random Forest + Logistic Regression) → Model Deploy (`mlflow models serve`) → Model Test → registry alias **`Challenger`** · test failed → e-mail |
| merge into `main` | **pre-prod** | load `@Challenger` → log + register, alias **`Challenger-pre-test`** → deploy → test → alias **`Challenger-post-test`** · test failed → e-mail |
| tag `release-*` | **prod** | load `@Challenger-post-test` → log + register, alias **`Champion`** → deploy (REST APIs stay up on 127.0.0.1:5210 / 5211) |

Datasets (downloaded from OpenML, no login): **heart disease** (`heart-statlog`, id 53) and
**Boston house prices** (`boston`, id 531, price turned into "above median" yes/no).

## Repository layout

```
Jenkinsfile                 library "p2-shared-lib@<branch/tag>" + mlopsPipeline()
shared-library/             Jenkins Shared Library
  vars/mlopsPipeline.groovy   chooses dev / pre-prod / prod pipeline
  vars/devPipeline.groovy     slide 3      vars/preprodPipeline.groovy  slide 4
  vars/prodPipeline.groovy    slide 5      vars/runPy, notifyEmail, resetWork  (steps)
  src/org/p2/Settings.groovy  aliases + branch/tag rule
src/                        Python steps: ingest, train, deploy, model_test, register, promote, set_alias, undeploy
config/pipeline.yaml        datasets, model parameters, quality gate, aliases, ports
jenkins/                    Dockerfile, plugins.txt, casc.yaml (Jenkins Configuration as Code + Job DSL)
docker-compose.yml          p2-mlflow, p2-jenkins, p2-mailpit
scripts/                    start_stack.ps1, predict_prod.ps1, redeploy_prod.ps1, show_registry.py, env.ps1
docs/                       report, screenshots, PLAN, DECISIONS, DEMO_SCRIPT, Postman collection
```

## Run it (Windows PowerShell)

```powershell
# 1. Python venv for local scripts / screenshots (Python 3.10)
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install mlflow==3.18.1 scikit-learn==1.7.2 pandas==2.3.3 numpy==2.2.6 skops==0.16.0

# 2. MLflow + Mailpit + Jenkins (builds the Jenkins image the first time)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_stack.ps1
```

| UI | URL | Login |
|---|---|---|
| Jenkins (multibranch job `mlops-project-2`) | http://127.0.0.1:8092 | none (local demo) |
| MLflow (experiments + model registry) | http://127.0.0.1:5002 | none |
| Mailpit (failure e-mails) | http://127.0.0.1:8025 | none |
| Prod model API – heart disease | http://127.0.0.1:5210/invocations | – |
| Prod model API – Boston housing | http://127.0.0.1:5211/invocations | – |

## Steps of the assignment

1. **GitHub repo** – this repository; `main` (default), `dev`, tag `release-v1.0.0`.
2. **Multibranch pipeline** – created by `jenkins/casc.yaml` (Job DSL): Git source with *Discover branches*,
   *Discover tags*, filter `dev main release-*`, build strategies *regular branches* + *tags*, scan every minute.
3. **Push to dev** → dev pipeline: `git push origin dev`.
4. **Merge to main** → pre-prod pipeline: `git checkout main; git merge --no-ff dev; git push origin main`.
5. **Release tag** → prod pipeline: `git tag -a release-v1.0.0 -m "..."; git push origin release-v1.0.0`.
6. **Datasets + models + MLflow** – `src/ingest.py`, `src/train.py` (RF + LR, 5-fold CV, best by F1),
   MLflow experiments `p2-dev` / `p2-preprod` / `p2-prod`, registry models `p2-heart-disease-classifier`,
   `p2-boston-housing-classifier` with the aliases of the slides.
7. **Jenkins Shared Library** – `shared-library/`, registered as global library `p2-shared-lib`.

Failure path: set `quality_gate.min_accuracy: 0.95` in `config/pipeline.yaml`, push to `dev` → Model Test fails,
e-mail in Mailpit, nothing is registered. Set it back to `0.75` and push again.

Call the prod APIs:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict_prod.ps1
```

After a restart of the `p2-jenkins` container the prod model servers are gone (they run inside it); start
them again (same Champion versions, no new release) with `scripts\redeploy_prod.ps1`.

Postman: import [`docs/p2-model-api.postman_collection.json`](docs/p2-model-api.postman_collection.json).
