# Demo script – screen recording (about 10–12 minutes)

Everything runs locally. Open **one PowerShell window** in the project folder and **one browser** with four tabs:

| Tab | URL | Login |
|---|---|---|
| GitHub | https://github.com/umer227/mlops-project-2 | – (public repo) |
| Jenkins | http://127.0.0.1:8092/job/mlops-project-2/ | none (local demo) |
| MLflow | http://127.0.0.1:5002/#/models | none |
| Mailpit | http://127.0.0.1:8025 | none |

```powershell
cd "D:\mlops project 2"
```

> Tip: run the start command once before recording (Jenkins needs ~1 minute to start), so the recording does not show waiting.

---

## 0. Introduction (30 s)

**Say:** "This is Project 2 of MLOps, MLOps Deployment. I built a Jenkins multibranch pipeline with a Jenkins Shared Library and MLflow. A push to the dev branch runs the dev pipeline, a merge into main runs the pre-prod pipeline and a release tag runs the prod pipeline. The models are Random Forest and Logistic Regression on the heart disease dataset and the Boston housing dataset, with experiment tracking, the model registry and the aliases Challenger, Challenger-pre-test, Challenger-post-test and Champion."

## 1. Start the stack (1 min)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_stack.ps1
```

```powershell
docker ps --filter name=p2- --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

**Say:** "Everything is one Docker Compose project called p2: the MLflow tracking server with the model registry, Jenkins and Mailpit, a local mail server that catches the failure e-mails. All names start with p2- and all ports are only published on 127.0.0.1. Jenkins is configured completely as code: plugins.txt, the Dockerfile and casc.yaml."

Show `docker-compose.yml` and `jenkins/casc.yaml` in the editor (the `multibranchPipelineJob` block and `globalLibraries`).

## 2. Repository and Shared Library (1.5 min)

GitHub tab: show the branches **main** and **dev** and the tag **release-v1.0.0**.

```powershell
Get-Content Jenkinsfile
```

```powershell
Get-ChildItem shared-library -Recurse -File | Select-Object FullName
```

**Say:** "The Jenkinsfile has only two lines. It loads the shared library p2-shared-lib in the same version as the branch or tag, and calls mlopsPipeline. The router in the library picks devPipeline for dev, preprodPipeline for main and prodPipeline for tags that start with release-. The common steps runPy, notifyEmail and resetWork are also in the library."

Open `shared-library/vars/devPipeline.groovy` and point at the stages: Data Ingest → Model Train → Model Deploy (mlflow) → Model Test → Save model in registry (alias Challenger), and `post { failure { notifyEmail } }`.

## 3. The multibranch job in Jenkins (1 min)

Jenkins tab → *mlops-project-2* → **Configure**: show *Discover branches*, *Discover tags*, the filter `dev main release-*`, the build strategies (regular branches + tags) and *Scan every 1 minute*.

**Say:** "Only dev, main and release tags become jobs. GitHub cannot send a webhook to my laptop, so Jenkins scans the repository every minute."

Show the *Branches* and *Tags* tabs with dev, main and release-v1.0.0.

## 4. Live: push to dev → dev pipeline (2.5 min)

Make a small visible change and push it:

```powershell
git checkout dev
```

```powershell
Add-Content -Encoding utf8 README.md "`nDemo run: $(Get-Date -Format 'dd-MM-yyyy HH:mm')"
```

```powershell
git commit -am "Demo: push to dev triggers the dev pipeline"
```

```powershell
git push origin dev
```

**Say:** "Within a minute the scan finds the new commit and starts the dev pipeline."

Jenkins → dev → new build → **Pipeline Overview** (or Stage View). While it runs, open the console and explain:

- *Data Ingest*: both datasets from OpenML, validation, stratified 80/20 split.
- *Model Train*: Random Forest and Logistic Regression on both datasets, 5-fold CV, all runs logged to the MLflow experiment `p2-dev`, best model per dataset by CV F1.
- *Model Deploy (mlflow)*: `mlflow models serve` serves the best models as REST APIs.
- *Model Test*: the hold-out set is sent to `/invocations`; quality gate accuracy ≥ 0.75, F1 ≥ 0.70, latency ≤ 3 s.
- *Save model in registry*: registered with alias **Challenger**.

MLflow tab → Experiments → `p2-dev`: show the 4 new runs, open one run (parameters, metrics, model), then **Models** → `p2-heart-disease-classifier`: the newest version has **@Challenger**.

## 5. Failure path → e-mail (1 min)

Jenkins → dev: show build **#4** (red *Model Test*; the accuracy gate was raised to 0.95 on purpose).

Mailpit tab: open the e-mail *"[P2 dev] FAILED: mlops-project-2/dev #4 - stage 'Model Test'"*.

**Say:** "When the model test fails the Save stage is skipped, so the bad model never gets the Challenger alias, and Jenkins sends this e-mail with the build, commit, failed stage and the test results."

## 6. Live: merge into main → pre-prod pipeline (2 min)

```powershell
git checkout main
```

```powershell
git merge --no-ff dev -m "Merge dev into main (pre-prod demo)"
```

```powershell
git push origin main
```

Jenkins → main → new build. **Say:** "The pre-prod pipeline loads the model with alias Challenger, logs and registers it again in the experiment p2-preprod with alias Challenger-pre-test, deploys it, tests it with the same gate and on success sets Challenger-post-test."

MLflow → Models → show the new version with **@Challenger-pre-test** and **@Challenger-post-test**.

## 7. Prod pipeline and the production APIs (2 min)

Jenkins → Tags → **release-v1.0.0** → build #1 (Pipeline Overview): Load model (Challenger-post-test) → Log and Register (Champion) → Model Deploy (mlflow).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict_prod.ps1
```

**Say:** "These are the Champion models answering on ports 5210 and 5211: the first patient is predicted with heart disease, the second without; the first house is above the median price, the second below." Optionally show the same requests in Postman (`docs/p2-model-api.postman_collection.json`).

```powershell
.\.venv\Scripts\python.exe scripts\show_registry.py
```

**Say:** "The registry shows the whole promotion chain: Challenger from dev, Challenger-pre-test and Challenger-post-test from pre-prod, Champion from prod – every version tagged with the pipeline, the Git commit and the validation status."

*(Optional, only if you want a new release in the video: `git tag -a release-v1.0.1 -m "Release v1.0.1"` then `git push origin release-v1.0.1` – the prod pipeline runs for the new tag and the newest post-test version becomes Champion.)*

## 8. Closing (20 s)

**Say:** "So all three triggers work: push to dev, merge to main and a release tag, each with its own pipeline from the shared library, with MLflow tracking, registry aliases, deployment with mlflow models serve, model tests and e-mail on failure. The report and README describe every step."

---

### Undo the demo commits (optional, after recording)

The demo commits are harmless (README line). To keep them is fine. Nothing else needs cleaning; stop the stack with:

```powershell
docker compose -p p2 stop
```
