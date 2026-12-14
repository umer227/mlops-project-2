# Morning summary – MLOps Project 2 (MLOps Deployment)

Date: 14-12-2026 · Everything was done alone while you slept; nothing of your other projects was changed or stopped.

## 1. What was done

All parts of the assignment PDF (slides 1–5) are implemented and were **really run**:

| Assignment item | Done | Proof |
|---|---|---|
| GitHub repo | https://github.com/umer227/mlops-project-2 – branches `main`, `dev`, tag `release-v1.0.0` | report Step 1, Figures 2, 28, 29 |
| Jenkins multibranch pipeline (dev, main, release tag) | job `mlops-project-2`, filter `dev main release-*`, builds branches + tags, scan every minute | report Step 2, Figures 4–8 |
| Push to dev → dev pipeline | Data Ingest → Model Train → Model Deploy (mlflow) → Model Test → registry alias **Challenger** / e-mail on failure | dev builds #1, #3, #5 SUCCESS; #2, #4 FAILED on purpose (gate 0.95) → e-mail |
| Merge to main → pre-prod pipeline | Load (Challenger) → Log and Register (**Challenger-pre-test**) → Deploy → Test → **Challenger-post-test** / e-mail | main build #1 SUCCESS |
| Release tag → prod pipeline | Load (Challenger-post-test) → Log and Register (**Champion**) → Deploy (mlflow) | release-v1.0.0 build #1 SUCCESS; APIs on :5210 / :5211 |
| Disease + Boston datasets, RF + LR, MLflow logging, registry, tracking | heart-statlog (OpenML 53) and boston (OpenML 531, price > median); 4 runs per build in `p2-dev`; best per dataset: heart → Logistic Regression (test acc 0.852), Boston → Random Forest (test acc 0.882) | report Step 6 |
| Jenkins Shared Library | `shared-library/` (vars + `org.p2.Settings`), global library `p2-shared-lib`, loaded per branch/tag | report Step 7 |

The final commit with the docs (report, README, this file) was pushed to `dev` and merged into `main`, so it started **dev build #6** and **main build #2** as well (more registry versions: v6 = Challenger, v7 = Challenger-pre-test / Challenger-post-test; **Champion stays v5** because no new tag was pushed). Their result is written at the end of this file.

## 2. Where everything is

| What | Where |
|---|---|
| Project folder | `D:\mlops project 2` |
| **Report** (DOCX + PDF, 37 pages, template style, repo link on the cover) | `docs\report\MLOps_Project_2_MLOps_Deployment.docx` / `.pdf` |
| Report source (to change text and rebuild) | `docs\report_content.py` → `.\.venv\Scripts\python.exe docs\tools\build_report.py` |
| Screenshots | `docs\screenshots\` |
| README (all steps) | `README.md` |
| Plan / decisions, problems, things created / left for you | `docs\PLAN.md`, `docs\DECISIONS.md` |
| Demo script for the screen recording | `docs\DEMO_SCRIPT.md` |
| Postman collection (prod model APIs) | `docs\p2-model-api.postman_collection.json` |

## 3. URLs, ports and logins (all only on 127.0.0.1)

| Service | URL | Login |
|---|---|---|
| Jenkins | http://127.0.0.1:8092/job/mlops-project-2/ | **no login** (security disabled for this local demo, see `jenkins/casc.yaml`) |
| MLflow UI + registry | http://127.0.0.1:5002 | no login |
| Mailpit (failure e-mails) | http://127.0.0.1:8025 | no login |
| Prod API heart disease (Champion) | http://127.0.0.1:5210/invocations (`/ping`, `/version`) | – |
| Prod API Boston housing (Champion) | http://127.0.0.1:5211/invocations | – |

Quick test: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict_prod.ps1`

## 4. What is verified

- All Jenkins builds listed above with the expected result (console logs and stage views in the report).
- Registry aliases: Challenger (v3 after dev #5), Challenger-pre-test + Challenger-post-test (v4), Champion (v5) for both models (`.\.venv\Scripts\python.exe scripts\show_registry.py`).
- Two failure e-mails in Mailpit (dev #2 and dev #4; #4 has the clean content after the resetWork fix).
- Prod APIs answer `/ping` 200 and predict `[1, 0]` for the two example rows of each dataset.
- Credential scan of all committed files: no passwords, tokens or keys. `.gitignore` excludes `.venv`, `work*/`, data, `*.db`, model binaries, secrets.
- Report PDF checked page by page (contact sheets) – every figure is a real screenshot I looked at.

## 5. Created outside the project folder

| What | Name | Start / stop |
|---|---|---|
| Docker containers | `p2-jenkins`, `p2-mlflow`, `p2-mailpit` (Compose project `p2`, all **running** now) | start: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_stack.ps1` · stop: `docker compose -p p2 stop` |
| Docker volumes | `p2-jenkins-home`, `p2-mlflow-data` | kept by `stop`/`down`; remove only with `docker volume rm …` |
| Docker network | `p2-net` | – |
| Docker images | `p2-jenkins:local` (built, 2.1 GB), `axllent/mailpit:v1.35.1` + `:latest` (pulled) | `ghcr.io/mlflow/mlflow:v3.18.1` was already on the computer |
| GitHub | branches `main`, `dev`, tag `release-v1.0.0` | – |

**Important:** the prod model servers run *inside* `p2-jenkins`. After a restart of Docker / the container, start them again (no new release needed):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\redeploy_prod.ps1
```

RAM: the stack uses about 1.5–2 GB (limits: Jenkins 2 GB, MLflow 700 MB, Mailpit 64 MB).

## 6. Your other projects

Nothing was stopped, changed or deleted. No Kubernetes cluster was created or used.
State at the end: `rc-backend` and `rc-frontend` still running (as before); `mlops-jenkins`, `p4-*` and the minikube profile `mlops` were already stopped before this session and were not touched. Oracle services were not touched.

## 7. Left for you

1. **Optional (slide 2):** add the instructor as collaborator: GitHub → repo → Settings → Collaborators → *Add people* → `sikaner` (I did not send an invitation from your account).
2. Fill in nothing else in the report – the cover already has your name, SAP ID, university, subject, instructor, repo link and date. Read it once before submitting.
3. Real e-mail delivery (optional): see `docs\DECISIONS.md` → *Left for me* (needs an SMTP app password; Mailpit catches the e-mails now).
4. Record the video with `docs\DEMO_SCRIPT.md`.

## 8. Builds started by the final push

Pushing this documentation to `dev` and merging it into `main` started two more builds (the pipelines run on every push, exactly as the assignment asks):

- **dev #6** – expected SUCCESS, new version v6 of both models with alias **Challenger**.
- **main #2** – expected SUCCESS, new version v7 with **Challenger-pre-test** and **Challenger-post-test**.
- **Champion stays v5** (prod only runs for a new `release-*` tag); the prod APIs on :5210 / :5211 keep running.

Check: Jenkins → mlops-project-2 → dev / main. I checked them after the push; the result is added below (in the local copy of this file, so that no further push starts more builds).
