# Project 2 – MLOps Deployment: plan

Assignment: `Project_02_6th_MLOps Deployment.pdf` (5 slides). Everything below is built, run and
screenshotted on this laptop (Windows 10, PowerShell 5.1, Docker Desktop/WSL2, i7-7700HQ 4C/8T,
7.8 GB RAM, D: 47 GB free, C: 7.8 GB free).

## What the PDF asks for

| # | Requirement (slide 2 + diagrams on slides 3–5) | How it is built |
|---|---|---|
| 1 | Create a repo on GitHub (optional: add instructor "sikaner") | `https://github.com/umer227/mlops-project-2` (public, already created by me). Adding a collaborator is left for me (it sends an invitation from my account). |
| 2 | Multi-branch pipeline on Jenkins, allow `dev`, `main` and release tags | Jenkins in Docker (`p2-jenkins`), job `mlops-project-2` = *Multibranch Pipeline* created by Configuration-as-Code + Job DSL. Git branch source with branch + tag discovery, name filter `dev main release-*`, Basic Branch Build Strategies (regular branches + tags), repository scan every minute (GitHub cannot reach a webhook on 127.0.0.1). |
| 3 | Push to `dev` triggers a separate dev pipeline | `Jenkinsfile` → shared library `mlopsPipeline()` → `devPipeline()` when `BRANCH_NAME == dev`. |
| 4 | Merge to `main` triggers the pre-prod pipeline | `main` → `preprodPipeline()`. Demonstrated with `git merge --no-ff dev` + push. |
| 5 | Release tag on a commit triggers the prod pipeline | tag `release-*` → `prodPipeline()`. Demonstrated with `git tag release-v1.0.0` + push. |
| 6 | Disease + Boston house datasets, Random Forest + Logistic Regression classifiers | OpenML `heart-statlog` (id 53, heart disease present/absent) and OpenML `boston` (id 531, MEDV turned into a binary label "above median price"). Both models trained on both datasets. |
| 7 | MLflow logging, model registry, experiment tracking | MLflow 3.18.1 server in Docker (`p2-mlflow`), SQLite + served artifacts. Experiments `p2-dev`, `p2-preprod`, `p2-prod`; registered models `p2-heart-disease-classifier`, `p2-boston-housing-classifier`. |
| 8 | Jenkins Shared Library | `shared-library/` folder in the same repo (`vars/*.groovy`, `src/org/p2/*.groovy`), registered globally as `p2-shared-lib` (JCasC), loaded with `library "p2-shared-lib@<branch or tag>"`. |
| 9 | Dev pipeline (slide 3): Data Ingest → Model Train → Model Deploy (mlflow) → Model Test → success: register, alias **Challenger** / failed: email | Stages in `vars/devPipeline.groovy`; deploy = `mlflow models serve`; test = REST calls to `/invocations` with the hold-out set + accuracy/F1 gate; email through `p2-mailpit` (local SMTP catcher). |
| 10 | Pre-prod pipeline (slide 4): load model @Challenger → log + register, alias **Challenger-pre-test** → deploy → test → success: alias **Challenger-post-test** / failed: email | `vars/preprodPipeline.groovy` |
| 11 | Prod pipeline (slide 5): load model @Challenger-post-test → log + register, alias **Champion** → deploy | `vars/prodPipeline.groovy`; the prod model servers keep running on 127.0.0.1:5210 / 5211. |

## Order of work

1. Machine check, venv (Python 3.10), datasets reachable (OpenML) – done before writing this plan.
2. Code: `src/` (ingest, train, deploy, test, register, promote), `config/pipeline.yaml`, unit tests.
3. Local run of the whole flow against MLflow (to find problems before Jenkins).
4. Infrastructure: `docker-compose.yml` with `p2-mlflow`, `p2-mailpit`, `p2-jenkins` (custom image).
5. GitHub: `main` with README only, then Jenkins multibranch job, then push `dev` → dev pipeline.
6. Failure demo: push to `dev` with a too-high accuracy gate → test fails → email; revert → success.
7. Merge `dev` → `main` → pre-prod pipeline; tag `release-v1.0.0` → prod pipeline; call prod API.
8. Screenshots of every step (real PowerShell windows + Edge for web UIs), checked one by one.
9. Report DOCX + PDF, README, Postman collection, DEMO_SCRIPT, MORNING_SUMMARY, final push.

## Ports (all bound to 127.0.0.1)

| Service | Port |
|---|---|
| MLflow UI / API | 5002 |
| Jenkins | 8092 |
| Mailpit web UI (SMTP 1025 only inside the Docker network) | 8025 |
| Prod model API – heart disease | 5210 |
| Prod model API – Boston housing | 5211 |
