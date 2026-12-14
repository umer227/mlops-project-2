# Decisions, problems and solutions

## Decisions

| Topic | Decision | Why |
|---|---|---|
| Datasets | **Disease:** OpenML `heart-statlog` (id 53) – 270 patients, 13 clinical features, label *heart disease present/absent* (120/150). **Boston house:** OpenML `boston` (id 531) – 506 houses, 13 features; the price `MEDV` is turned into a binary label *above the median price* (250/256). Both downloaded with `sklearn.datasets.fetch_openml` (no login). | The PDF names "Disease" and "Boston house" datasets. Boston was removed from scikit-learn 1.2, OpenML still hosts the original. "Disease" is not specified further; heart disease is the classic tabular disease dataset and is clean (no missing values). Because the PDF asks for *classifiers* (Random Forest, Logistic Regression), the Boston regression target is binarised at its median (balanced classes). |
| Models | Both `RandomForestClassifier` (200 trees, depth 6) and `LogisticRegression` (StandardScaler + LR) are trained on **both** datasets; 5-fold stratified CV on the 80 % training split; the model with the best CV F1 per dataset is deployed and tested. | Required models; CV gives a fair comparison, the 20 % hold-out set stays unseen for the Model Test stage. |
| MLflow | Server `p2-mlflow` (image `ghcr.io/mlflow/mlflow:v3.18.1`, already on this computer), SQLite backend + proxied artifact store (`--serve-artifacts`) in volume `p2-mlflow-data`, UI http://127.0.0.1:5002. Experiments `p2-dev`, `p2-preprod`, `p2-prod`; registered models `p2-heart-disease-classifier` and `p2-boston-housing-classifier`. | Same proven set-up as Project 4; port 5000/5001 are used by older projects. |
| Model registry aliases | Exactly the names of the slides: `Challenger` (dev), `Challenger-pre-test` and `Challenger-post-test` (pre-prod), `Champion` (prod). Pre-prod and prod **load** the model behind the previous alias and **log + register** it again as a new version in their own experiment (as drawn in the diagrams), so every environment has its own run and version and the lineage is kept in version tags (`promoted_from`, `git_commit`, `validation_status`). | MLflow 3 replaced stages with aliases; dashes are allowed in alias names. |
| Model Deploy (mlflow) | `mlflow models serve -m <model URI> --env-manager local` started by `src/deploy.py` inside the Jenkins container (REST API `/ping`, `/version`, `/invocations`). Dev and pre-prod servers are temporary (ports 5110/5111, 5120/5121, stopped in `post { always }`); the prod (Champion) servers keep running on ports **5210** (heart) and **5211** (Boston), published on 127.0.0.1. | The diagrams say "Model Deploy (mlflow)"; MLflow's own model server needs no extra image/registry. Jenkins normally kills processes started by a build – the server gets `JENKINS_NODE_COOKIE=dontKillMe` and its own process group. |
| Model Test | `src/model_test.py` sends the hold-out set to the deployed REST API and checks a quality gate from `config/pipeline.yaml`: accuracy ≥ 0.75, F1 ≥ 0.70, latency ≤ 3000 ms, one 0/1 prediction per row. Results are logged to the MLflow run. Exit code 1 = failed → e-mail. | Tests the *deployed* model through its real API, not only the Python object. |
| E-mail | Jenkins Mailer plugin, SMTP server = **Mailpit** (`p2-mailpit`, local SMTP catcher with web inbox http://127.0.0.1:8025). Recipient `mlops-team@mlops.local` (env `P2_NOTIFY_EMAIL`). | Real e-mails are sent and can be shown, without a mail account or password. Sending to a real inbox needs SMTP credentials (e.g. a Gmail app password) – left for me (see below). |
| Jenkins | Container `p2-jenkins` (image `p2-jenkins:local` = `jenkins/jenkins:lts` 2.580.3 + Python venv with MLflow/scikit-learn), UI http://127.0.0.1:8092, **no login** (local demo, bound to 127.0.0.1). Whole configuration as code: `jenkins/plugins.txt`, `jenkins/casc.yaml` (JCasC + Job DSL). | Reproducible; no clicking through the setup wizard. |
| Multibranch job | `mlops-project-2`: Git branch source (public repo, no credentials), traits *Discover branches*, *Discover tags*, *Filter by name (with wildcards)* `dev main release-*`; build strategies *regular branches* + *tags* (Basic Branch Build Strategies plugin; Jenkins does not build discovered tags automatically otherwise); repository scan every minute. | GitHub cannot deliver a webhook to 127.0.0.1, so polling (scan) is the trigger. |
| Pipeline routing | One `Jenkinsfile` on all branches: `library "p2-shared-lib@${BRANCH_NAME}"` + `mlopsPipeline()`. The shared library chooses `devPipeline` (branch dev), `preprodPipeline` (branch main), `prodPipeline` (tag `release-*`). | Each environment is a separate declarative pipeline, the routing rule is in one place (`org.p2.Settings`). |
| Shared library | Folder `shared-library/` in the same repository (`vars/`, `src/org/p2/`), registered as global library `p2-shared-lib` with *library path* `shared-library/` (JCasC). Loaded in the same version as the Jenkinsfile (branch or tag). | No second repository needed (I only have the one repo); versioned together with the code. |
| Git flow | `main` starts with README only (no Jenkinsfile, so not built). All code is pushed to `dev` → dev pipeline; `git merge --no-ff dev` into `main` → pre-prod pipeline; annotated tag `release-v1.0.0` on the merge commit → prod pipeline. | Shows the three triggers exactly as asked. |
| Resource limits | MLflow 700 MB, Jenkins 2 GB (JVM heap 512 MB, 1 executor), Mailpit 64 MB. | 8 GB laptop. |
| Tools | Screenshot/report tools copied from Project 3/4 (`docs/tools`), only paths changed. Python 3.10 venv (`.venv`), same as Project 4. | As instructed. |

## Problems faced and solutions

| # | Problem | Root cause | Solution |
|---|---|---|---|
| 1 | Local test: `mlflow models serve` failed with `Logged model with ID 'm-…' not found`. | The server child process did not get the tracking URI (it was only set inside the Python process), so it looked in a local `./mlruns`/`mlflow.db`. | `deploy.py` passes `MLFLOW_TRACKING_URI` to the server process (and the stray local `mlflow.db` was deleted). |
| 2 | Local test: `FileNotFoundError: [WinError 2]` when starting the model server. | MLflow starts `uvicorn` by name; the venv `Scripts` folder was not on `PATH`. | `deploy.py` puts the folder of the running Python first on `PATH` of the server process. |
| 3 | Long "Hint: Inferred schema contains integer column(s)" warnings. | The model output (class 0/1) is an integer. | Features are converted to float64 during ingest; the hint for the integer label is filtered. |
| 4 | Output order mixed up in logs. | Python buffers stdout when it is not a console (Jenkins). | `PYTHONUNBUFFERED=1` in the shared library and line buffering in `common.utf8_console()`. |
| 5 | The failure e-mail of dev build #2 showed values of build #1 (old run id, old test metrics). | The multibranch job reuses its workspace, so `work/state/*.json` of the previous build was still there when the new build failed. | New shared-library step `resetWork()` (first step of every pipeline) deletes `work/`; the e-mail body is built by `src/report_state.py` from the state of the current build only. Verified with dev build #4 (clean e-mail). |
| 6 | Tags were found by the scan but not built. | Jenkins never builds discovered tags automatically. | Basic Branch Build Strategies plugin: `buildRegularBranches()` + `buildTags(atMostDays 7)`. |
| 7 | After re-running `docker compose up -d --build` the prod model servers (5210/5211) were gone. | With BuildKit the rebuild produced a new image ID, so Compose recreated `p2-jenkins`; processes started by a build live inside the container. The old pid files then pointed to nothing. | `scripts/start_stack.ps1` no longer passes `--build` (the image is only built when it is missing); new `scripts/redeploy_prod.ps1` starts the Champion servers again from the registry (`models:/<name>@Champion`) without a new release; `deploy.py` ignores stale pid files (checks `/proc/<pid>/cmdline`). Verified: both APIs answer again. |
| 8 | MLflow UI screenshots were covered by the assistant side panel / "new model registry" dialog. | MLflow 3.18 UI pop-ups. | The screenshot tool runs a small JavaScript (`docs/tools/mlflow_js.txt`) that only clicks *Close* before the capture; nothing is changed in MLflow. |
| 9 | The Word template was not at `Desktop\MLOps_Assignment_3_Completed.docx`. | It is in `Desktop\mlop Assignment\`. | Read (not changed) from there; the report follows its layout (cover table, "Command(s):", figures, "Explanation:"). |
| 10 | Local test runs (before Jenkins) had filled the MLflow registry with versions from my laptop. | Testing the scripts against the real server. | Before the first Jenkins build the `p2-mlflow` container and its own volume `p2-mlflow-data` (both created in this session) were removed and created again, so the registry only contains pipeline runs. |

## Created outside the project folder

| What | Name / path | Remove with |
|---|---|---|
| Docker containers | `p2-mlflow`, `p2-jenkins`, `p2-mailpit` (Compose project `p2`) | `docker compose -p p2 down` (in the project folder) |
| Docker volumes | `p2-mlflow-data`, `p2-jenkins-home` | `docker volume rm p2-mlflow-data p2-jenkins-home` |
| Docker network | `p2-net` | removed by `docker compose down` |
| Docker images | `p2-jenkins:local` (built), `axllent/mailpit:latest` / `:v1.35.1` (pulled) | `docker rmi p2-jenkins:local axllent/mailpit:v1.35.1 axllent/mailpit:latest` |
| GitHub | branches `main`, `dev`, tag `release-v1.0.0` in https://github.com/umer227/mlops-project-2 | – |
| Temp | console-capture scripts and Edge profiles in `%TEMP%` (deleted by the tools) | – |

## Left for me

- Optional (slide 2): add the instructor as collaborator on GitHub (Settings → Collaborators). It sends an invitation from my account and I do not know the exact GitHub user name, so it was not done.
- Real e-mail delivery: in `jenkins/casc.yaml` set `mailer.smtpHost/smtpPort/authentication/useSsl` (e.g. Gmail `smtp.gmail.com:465` + app password, stored as a Jenkins secret, not in git) and `P2_NOTIFY_EMAIL` in `docker-compose.yml`. Until then the e-mails are caught by Mailpit.
