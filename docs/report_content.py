"""Content of the assignment report. docs/tools/build_report.py turns this into DOCX + PDF.

Each section = Heading 1. Each step = Heading 2 with optional code file, commands,
screenshots (files in docs/screenshots) and an explanation.
"""

REPO = "https://github.com/umer227/mlops-project-2"

COVER = {
    "title": "MLOps Project 2: MLOps Deployment (Jenkins Multibranch Pipelines + MLflow)",
    "rows": [
        ("University", "The University of Lahore"),
        ("Subject", "MLOps (CS02125)"),
        ("Instructor", "M. Sikandar Hayat"),
        ("Student Name", "M. Umer"),
        ("SAP ID", "70154603"),
        ("GitHub Repository", REPO),
        ("Submission Date", "14-12-2026"),
    ],
}

INTRO = (
    "This project implements the MLOps deployment workflow of the assignment: a GitHub repository is built by a "
    "Jenkins multibranch pipeline that allows the branches dev and main and release tags. A push to dev runs the "
    "dev pipeline, a merge into main runs the pre-prod pipeline and a release tag runs the prod pipeline, exactly "
    "as drawn on slides 3 to 5. The pipelines train Random Forest and Logistic Regression classifiers on a heart "
    "disease dataset and on the Boston house dataset, track every run in MLflow, deploy the models with MLflow's "
    "model server, test the deployed REST API and promote the models through the MLflow model registry with the "
    "aliases Challenger, Challenger-pre-test, Challenger-post-test and Champion. A failed model test sends an "
    "e-mail. All three pipelines are defined once in a Jenkins Shared Library. Environment: Windows 10 Pro, Windows "
    "PowerShell 5.1, Docker Desktop (WSL2 backend), Intel i7-7700HQ (4 cores), 8 GB RAM. Jenkins, MLflow and the "
    "mail server run as Docker containers (all names start with 'p2-', all web UIs on 127.0.0.1 only). Every "
    "command figure is a screenshot of a real Windows PowerShell window; Jenkins, MLflow, Mailpit and GitHub "
    "figures are browser screenshots of the running web pages."
)

WORKFLOW = ("GitHub (dev / main / release-*)  →  Jenkins multibranch + Shared Library  →  "
            "dev | pre-prod | prod pipeline  →  MLflow (tracking, registry, aliases, model serving)  →  "
            "REST API  |  failed test  →  e-mail")

SECTIONS = [
    {
        "title": "Part 0: Environment and Architecture",
        "steps": [
            {
                "title": "Step 0.1: Tools on the laptop",
                "commands": ["docker --version", "docker compose version", "git --version",
                             ".\\.venv\\Scripts\\python.exe --version",
                             ".\\.venv\\Scripts\\python.exe -m pip list | Select-String '^(mlflow|scikit-learn|pandas|numpy|skops) '"],
                "figures": [("fig01_tool_versions.png", "Docker, Docker Compose, Git, Python 3.10 and the ML packages")],
                "explanation": (
                    "Docker Desktop 29.10 (with Docker Compose v5.8) runs all services of the project as containers. "
                    "Git 2.55 pushes the code to GitHub. A Python 3.10 virtual environment (.venv) in the project folder "
                    "contains the same package versions as the Jenkins agent: MLflow 3.18.1, scikit-learn 1.7.2, pandas "
                    "2.3.3, numpy 2.2.6 and skops 0.16.0 (MLflow's safe model format). The laptop has an Intel i7-7700HQ "
                    "and 7.8 GB RAM, so every container gets a memory limit (MLflow 700 MB, Jenkins 2 GB, Mailpit 64 MB)."
                ),
            },
            {
                "title": "Step 0.2: Architecture of the solution",
                "explanation": (
                    "GitHub repository umer227/mlops-project-2 holds the code, the Jenkinsfile and the shared library. "
                    "The Jenkins container p2-jenkins (Jenkins LTS 2.580.3 + Python virtual environment) scans the "
                    "repository every minute (GitHub cannot send a webhook to 127.0.0.1) and builds the branches dev and "
                    "main and every release-* tag. The MLflow container p2-mlflow is the tracking server and the model "
                    "registry (SQLite database and artifact store in the Docker volume p2-mlflow-data). The model servers "
                    "are started by the pipelines with 'mlflow models serve' inside the Jenkins container: temporary "
                    "servers for dev (ports 5110/5111) and pre-prod (5120/5121), and the permanent prod servers "
                    "(5210 heart disease, 5211 Boston housing) that are published on 127.0.0.1. Failure e-mails are sent "
                    "by Jenkins over SMTP to p2-mailpit, a local mail server with a web inbox (127.0.0.1:8025), so that "
                    "real e-mails can be shown without a mail account. All containers are on the Docker network p2-net."
                ),
            },
        ],
    },
    {
        "title": "Step 1: Create a repository on GitHub",
        "steps": [
            {
                "title": "Step 1: Initialise the repository and push the main branch",
                "commands": [
                    "git init -b main",
                    "git remote add origin https://github.com/umer227/mlops-project-2.git",
                    "git add README.md .gitignore",
                    'git commit -m "Initial commit: README and .gitignore"',
                    "git push -u origin main",
                    "git log --oneline --decorate",
                    "git ls-remote origin",
                ],
                "figures": [("fig02_github_repo_init.png", "Local repository created and main pushed to GitHub")],
                "explanation": (
                    "The public repository https://github.com/umer227/mlops-project-2 was created empty on GitHub. "
                    "Locally the project folder was turned into a Git repository with the default branch main, the "
                    "GitHub repository was added as remote 'origin' and a first commit with the README and the "
                    ".gitignore was pushed. 'git ls-remote origin' confirms that GitHub now has refs/heads/main. On "
                    "purpose main contains no Jenkinsfile yet: all code is developed on the dev branch and reaches main "
                    "only through a merge, which is the event that has to trigger the pre-prod pipeline. The .gitignore "
                    "keeps the virtual environment, datasets, MLflow databases, model binaries and any secret files "
                    "(.env, keys, kubeconfigs, state files) out of Git. Adding the instructor as collaborator is "
                    "optional in the assignment and sends an invitation from my account, so it is left to me."
                ),
            },
        ],
    },
    {
        "title": "Step 2: Create the multibranch pipeline on Jenkins (allow dev, main and release tag)",
        "steps": [
            {
                "title": "Step 2 (a): Jenkins, MLflow and the mail server as code (docker-compose.yml)",
                "code_file": "docker-compose.yml",
                "explanation": (
                    "The whole infrastructure is one Docker Compose project 'p2'. p2-mlflow uses the official MLflow "
                    "3.18.1 image with a SQLite backend and a proxied artifact store (--serve-artifacts), so Jenkins and "
                    "the laptop log artifacts through the same HTTP server. MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false "
                    "switches off MLflow's background job workers, which are not needed and would use about 300 MB. "
                    "p2-mailpit is the SMTP server for the notification e-mails. p2-jenkins is built from jenkins/"
                    "Dockerfile and gets the repository URL, the MLflow URL and the SMTP server as environment variables. "
                    "All ports are published on 127.0.0.1 only."
                ),
            },
            {
                "title": "Step 2 (b): Jenkins image and plugins",
                "code_file": "jenkins/Dockerfile",
                "explanation": (
                    "The image extends jenkins/jenkins:lts with a Python virtual environment (/opt/venv) that holds MLflow "
                    "and scikit-learn for the pipeline steps. The plugins are installed at build time from jenkins/"
                    "plugins.txt: workflow-multibranch (multibranch pipelines), git (Git branch source with branch and tag "
                    "discovery), basic-branch-build-strategies (Jenkins does not build discovered tags automatically "
                    "without it), pipeline-groovy-lib (shared libraries), configuration-as-code and job-dsl (the whole "
                    "configuration as code), mailer (e-mail), pipeline-stage-view and pipeline-graph-view (stage "
                    "diagrams) and timestamper. The setup wizard is switched off because the configuration comes from "
                    "casc.yaml."
                ),
            },
            {
                "title": "Step 2 (c): Multibranch job, shared library and e-mail as code (jenkins/casc.yaml)",
                "code_file": "jenkins/casc.yaml",
                "explanation": (
                    "Jenkins Configuration as Code applies this file at every start. 'jobs' contains a Job DSL script "
                    "that creates the multibranch pipeline 'mlops-project-2'. Its Git branch source discovers branches "
                    "and tags and filters the heads by name with the wildcards 'dev main release-*', so exactly the "
                    "branches dev and main and release tags are allowed; any other branch (for example a feature branch) "
                    "is ignored. The build strategies 'regular branches' and 'tags' make Jenkins build a branch when it "
                    "changes and build a newly pushed tag (tags older than 7 days are ignored). The periodic folder "
                    "trigger scans GitHub every minute. 'globalLibraries' registers the shared library p2-shared-lib "
                    "(folder shared-library/ of the same repository) and 'mailer' points the e-mail notifications to "
                    "p2-mailpit. Security is disabled because this is a local demo bound to 127.0.0.1."
                ),
            },
            {
                "title": "Step 2 (d): Start the stack",
                "commands": [
                    "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\start_stack.ps1",
                    'docker ps --filter name=p2- --format "table {{.Names}}\\t{{.Image}}\\t{{.Status}}"',
                    "docker volume ls --filter name=p2-",
                    "docker network ls --filter name=p2-",
                    'docker stats --no-stream --format "table {{.Name}}\\t{{.MemUsage}}" p2-mlflow p2-jenkins p2-mailpit',
                ],
                "figures": [("fig03_start_stack.png", "MLflow, Mailpit and Jenkins running (docker compose project p2)")],
                "explanation": (
                    "start_stack.ps1 runs 'docker compose up -d' (the Jenkins image is built automatically the first "
                    "time) and waits until the MLflow /health, Mailpit /readyz and Jenkins /login endpoints answer. The "
                    "three containers, the volumes p2-jenkins-home and p2-mlflow-data and the network p2-net were created "
                    "with the unique prefix p2- so nothing collides with the containers of my other projects. Memory use "
                    "stays within the limits (MLflow about 440 MB, Jenkins about 1.1 GB while the prod model servers run "
                    "inside it, Mailpit 11 MB). Problem: an earlier version of the script used 'up -d --build'; with "
                    "BuildKit every rebuild produces a new image ID, so Compose recreated p2-jenkins and the prod model "
                    "servers that run inside it stopped. The script now builds only when the image is missing, and "
                    "scripts/redeploy_prod.ps1 restarts the prod servers (Step 5)."
                ),
            },
            {
                "title": "Step 2 (e): The multibranch job in Jenkins",
                "commands": [
                    "Get-Content jenkins\\plugins.txt",
                    "(Invoke-RestMethod 'http://127.0.0.1:8092/job/mlops-project-2/api/json?tree=_class,jobs[name,color]').jobs | Format-Table name, color",
                    "(Invoke-RestMethod 'http://127.0.0.1:8092/job/mlops-project-2/api/json?tree=_class')._class",
                ],
                "figures": [
                    ("web_jenkins_multibranch_config.png", "Branch source: Git repository, Discover branches, Discover tags, filter 'dev main release-*'"),
                    ("web_jenkins_multibranch_config2.png", "Build strategies (regular branches + tags), Jenkinsfile, scan every minute"),
                    ("fig05_jenkins_job_api.png", "Jenkins REST API: the job is a WorkflowMultiBranchProject with the jobs dev, main and release-v1.0.0"),
                    ("web_jenkins_multibranch_branches.png", "Multibranch job: branches dev and main"),
                    ("web_jenkins_multibranch_tags.png", "Multibranch job: tag release-v1.0.0"),
                ],
                "explanation": (
                    "The configuration pages show what casc.yaml created: the GitHub repository as Git source (public, "
                    "no credentials), the behaviours Discover branches, Discover tags and Filter by name 'dev main "
                    "release-*', the build strategies and the scan interval of one minute. For every allowed head that "
                    "contains a Jenkinsfile, Jenkins creates a child job: the REST API and the job page list dev, main and "
                    "release-v1.0.0 (the screenshots were taken after Steps 3 to 5). Before Step 3 the first scan "
                    "reported 'Checking branch main – Jenkinsfile not found – Does not meet criteria', so nothing was "
                    "built until the code was pushed to dev."
                ),
            },
        ],
    },
    {
        "title": "Step 3: Push to dev triggers the dev pipeline (dev environment)",
        "steps": [
            {
                "title": "Step 3 (a): Dev pipeline in the shared library (slide 3)",
                "code_file": "shared-library/vars/devPipeline.groovy",
                "explanation": (
                    "The dev pipeline has exactly the boxes of slide 3. Data Ingest downloads both datasets from OpenML, "
                    "validates them and makes a stratified 80/20 train/test split. Model Train trains Random Forest and "
                    "Logistic Regression on each dataset and logs every run to the MLflow experiment p2-dev. Model Deploy "
                    "(mlflow) serves the best model of each dataset with 'mlflow models serve'. Model Test sends the "
                    "hold-out test set to the deployed REST API and checks the quality gate. On success the last stage "
                    "saves the models in the MLflow registry with the alias 'Challenger'; on failure the stage's post "
                    "section calls notifyEmail (Notify through Email) and the registry stage is skipped. 'post always' "
                    "stops the temporary model servers and archives the results."
                ),
            },
            {
                "title": "Step 3 (b): Push the code to the dev branch",
                "commands": [
                    "git checkout -b dev",
                    "git add .gitignore Jenkinsfile config docker-compose.yml jenkins scripts shared-library src docs/PLAN.md docs/tools",
                    "git status --short",
                    'git commit -m "Add ML pipeline code, Jenkins shared library and infrastructure"',
                    "git push -u origin dev",
                    "git log --oneline --graph --all --decorate",
                ],
                "figures": [
                    ("fig10_push_dev.png", "All code committed on the new branch dev and pushed to GitHub"),
                    ("web_jenkins_dev_graph.png", "Dev pipeline run: Data Ingest → Model Train → Model Deploy (mlflow) → Model Test → Save model in registry (alias Challenger), started by branch indexing"),
                    ("web_jenkins_dev_console_test.png", "Console: two MLflow model servers started, model test passed for both datasets"),
                ],
                "explanation": (
                    "Within a minute the scheduled repository scan found the new branch ('Checking branch dev – Met "
                    "criteria – Scheduled build for branch: dev') and started the dev pipeline; the build page shows the "
                    "cause 'Started by branch indexing', i.e. the push triggered it. Model Train picked Logistic "
                    "Regression for heart disease (CV F1 0.793) and Random Forest for Boston (CV F1 0.866). Model Deploy "
                    "started 'mlflow models serve' for both models on ports 5110/5111 and waited for /ping. Model Test "
                    "posted the 54 heart and 102 Boston hold-out rows to /invocations: accuracy 0.852 / F1 0.846 (heart) "
                    "and accuracy 0.882 / F1 0.878 (Boston), latency 10-40 ms, so the gate (accuracy >= 0.75, F1 >= 0.70, "
                    "latency <= 3 s) passed and both models were registered with the alias Challenger. The whole run "
                    "takes about 1.5 minutes."
                ),
            },
            {
                "title": "Step 3 (c): Failed model test → Notify through Email",
                "commands": [
                    "# config/pipeline.yaml: quality_gate.min_accuracy 0.75 -> 0.95",
                    "git add shared-library src/report_state.py config/pipeline.yaml",
                    'git commit -m "Shared library: reset work dir per build, model summary in failure e-mail; gate 0.95 to test the e-mail"',
                    "git push origin dev",
                ],
                "figures": [
                    ("fig15_push_dev_library_fix.png", "Commit that raises the accuracy gate to 0.95 pushed to dev"),
                    ("web_jenkins_dev_failed_graph.png", "Dev build #4: Model Test FAILED (accuracy below 0.95), registry stage skipped"),
                    ("web_mailpit_failure_email.png", "Failure e-mail sent by Jenkins (received by the Mailpit SMTP server)"),
                ],
                "explanation": (
                    "To show the 'Failed' branch of the diagram, the accuracy gate in config/pipeline.yaml was raised to "
                    "0.95, which neither model reaches. Model Test printed 'FAILED ['accuracy']' for both datasets and "
                    "exited with code 1; the stage's post-failure block called the shared-library step notifyEmail, "
                    "which sent the e-mail '[P2 dev] FAILED: mlops-project-2/dev #4 - stage Model Test' with the build "
                    "link, commit and the measured metrics. The stage 'Save model in registry' was skipped, so the "
                    "Challenger alias stayed on the last good version. Problem found here: the first failure test (build "
                    "#2) worked, but its e-mail also showed values left in the reused workspace by build #1 (an old "
                    "registered version). Solution: the new step resetWork() clears work/state at the start of every "
                    "pipeline, and src/report_state.py prints a clean summary of the current build into the e-mail; this "
                    "fix was pushed in the same commit, and build #4 shows the clean e-mail."
                ),
            },
            {
                "title": "Step 3 (d): Restore the gate – dev pipeline green again",
                "commands": [
                    "git diff config/pipeline.yaml",
                    'git commit -am "Restore quality gate min_accuracy to 0.75"',
                    "git push origin dev",
                    "git log --oneline -6",
                ],
                "figures": [
                    ("fig17_push_dev_fix.png", "Gate restored to 0.75 and pushed"),
                    ("web_jenkins_dev_stage_view.png", "Stage view of the dev branch: builds #1-#5 (two intentional failures at Model Test)"),
                    ("web_mlflow_registry_after_dev.png", "MLflow registry after the dev pipeline: version 3 has the alias Challenger"),
                ],
                "explanation": (
                    "After restoring the gate, build #5 passed every stage and registered version 3 of each model with "
                    "the alias Challenger (an alias always points to one version, so it moved from v2 to v3). The stage "
                    "view shows the history of all five dev builds; for the failed builds the last stage is drawn red "
                    "because it did not run. The registry version carries tags with the Git commit, branch, Jenkins build, "
                    "model type, test accuracy/F1 and 'validation_status: dev-test-passed'."
                ),
            },
        ],
    },
    {
        "title": "Step 4: Merge to main triggers the pre-prod pipeline",
        "steps": [
            {
                "title": "Step 4 (a): Pre-prod pipeline in the shared library (slide 4)",
                "code_file": "shared-library/vars/preprodPipeline.groovy",
                "explanation": (
                    "Boxes of slide 4: 'Load the model (Challenger alias)' loads models:/<name>@Challenger from the "
                    "registry and fails if the alias does not exist. 'Log and Register the model' logs the loaded model "
                    "in a new run of the experiment p2-preprod and registers it as a new version with the alias "
                    "'Challenger-pre-test' (src/promote.py). 'Model Deploy (mlflow)' serves models:/<name>@Challenger-"
                    "pre-test, 'Model Test' downloads the same hold-out set and tests the REST API with the same gate. On "
                    "success the alias of the tested version is updated with 'Challenger-post-test' (src/set_alias.py); "
                    "on failure an e-mail is sent."
                ),
            },
            {
                "title": "Step 4 (b): Merge dev into main",
                "commands": [
                    "git checkout main",
                    'git merge --no-ff dev -m "Merge branch dev into main (pre-prod)"',
                    "git push origin main",
                    "git log --oneline --graph --decorate -9",
                ],
                "figures": [
                    ("fig20_merge_dev_to_main.png", "dev merged into main with a merge commit and pushed"),
                    ("web_jenkins_preprod_graph.png", "Pre-prod pipeline on main: Load (Challenger) → Log and Register (Challenger-pre-test) → Deploy → Test → Update alias (Challenger-post-test)"),
                    ("web_jenkins_preprod_console.png", "Console: model loaded from @Challenger (version 3) and registered as version 4"),
                    ("web_jenkins_preprod_console_test.png", "Console: pre-prod deployment of @Challenger-pre-test and hold-out data for the test"),
                    ("web_mlflow_registry_after_preprod.png", "Registry: version 4 has the aliases Challenger-pre-test and Challenger-post-test"),
                ],
                "explanation": (
                    "'git merge --no-ff' keeps a real merge commit, so the history shows that dev was merged into main. "
                    "After the push, the next scan found that main now contains a Jenkinsfile and started the main job, "
                    "and the shared library selected the pre-prod pipeline ('Branch/tag main -> preprod pipeline'). It "
                    "loaded version 3 (alias Challenger) of both models, logged them in the experiment p2-preprod (created "
                    "automatically) and registered version 4 with the alias Challenger-pre-test, deployed them on ports "
                    "5120/5121 and tested them (accuracy 0.852 / 0.882). Because the test passed, version 4 also received "
                    "the alias Challenger-post-test. The version tags 'promoted_from: v3 (@Challenger)', 'git_branch: "
                    "main' and 'validation_status: preprod-test-passed' document the promotion."
                ),
            },
        ],
    },
    {
        "title": "Step 5: Adding a release tag to a commit triggers the prod pipeline",
        "steps": [
            {
                "title": "Step 5 (a): Prod pipeline in the shared library (slide 5)",
                "code_file": "shared-library/vars/prodPipeline.groovy",
                "explanation": (
                    "Boxes of slide 5: 'Load the model (Challenger-post-test alias)', 'Log and Register the model' with "
                    "the alias 'Champion' (new run in the experiment p2-prod, new registry version) and 'Model Deploy "
                    "(mlflow)'. The prod model servers listen on 0.0.0.0 inside the container (Docker publishes them on "
                    "127.0.0.1:5210 and :5211 of the laptop) and keep running after the build: deploy.py starts them in "
                    "their own process group with JENKINS_NODE_COOKIE=dontKillMe, otherwise Jenkins kills every process "
                    "a build leaves behind. A short check calls /ping and /version of both servers."
                ),
            },
            {
                "title": "Step 5 (b): Tag the merge commit and push the tag",
                "commands": [
                    'git tag -a release-v1.0.0 -m "Release v1.0.0: heart disease + Boston housing classifiers"',
                    'git show release-v1.0.0 --no-patch --format="%H %s"',
                    "git push origin release-v1.0.0",
                    "git ls-remote --tags origin",
                ],
                "figures": [
                    ("fig25_release_tag.png", "Annotated tag release-v1.0.0 on the merge commit pushed to GitHub"),
                    ("web_jenkins_prod_graph.png", "Prod pipeline on the tag: Load (Challenger-post-test) → Log and Register (Champion) → Model Deploy (mlflow)"),
                    ("web_mlflow_registry_heart_final.png", "Registry: v3 Challenger (dev), v4 Challenger-pre-test + Challenger-post-test (pre-prod), v5 Champion (prod)"),
                ],
                "explanation": (
                    "The annotated tag release-v1.0.0 marks the merge commit 4647479 that passed pre-prod. The repository "
                    "scan discovered the tag, the 'tags' build strategy built it and the shared library selected the prod "
                    "pipeline because the tag name matches release-*. The pipeline loaded version 4 (alias "
                    "Challenger-post-test), registered it as version 5 with the alias Champion and deployed it. The model "
                    "registry now shows the complete promotion chain of the slides, one version per environment."
                ),
            },
            {
                "title": "Step 5 (c): Use the production models (REST API)",
                "commands": [
                    'docker exec p2-jenkins sh -c "ps -eo pid,args | grep [u]vicorn | cut -c1-120"',
                    "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\predict_prod.ps1",
                    'curl.exe -s -o NUL -w "GET http://127.0.0.1:5210/ping -> HTTP %{http_code}" http://127.0.0.1:5210/ping',
                ],
                "figures": [("fig28_prod_api.png", "Champion model servers running after the build and answering from Windows")],
                "explanation": (
                    "The two uvicorn processes of 'mlflow models serve' are still running inside p2-jenkins after the build "
                    "finished. predict_prod.ps1 posts two patients and two houses in MLflow's dataframe_split format to "
                    "/invocations: the 70-year-old patient with chest pain type 4 and three affected vessels is "
                    "classified 1 (disease present), the second patient 0; the first Boston house (MEDV 24.0, above the "
                    "median 21.2) gives 1 and the high-crime, low-room house 0. The same requests are in the Postman "
                    "collection docs/p2-model-api.postman_collection.json."
                ),
            },
            {
                "title": "Step 5 (d): Restart of the prod model servers without a new release",
                "commands": ["powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\redeploy_prod.ps1",
                             "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\predict_prod.ps1"],
                "figures": [
                    ("fig29_redeploy_prod.png", "Champion models deployed again from the registry after p2-jenkins was recreated"),
                    ("web_github_branches.png", "GitHub: branches main (default) and dev"),
                    ("web_github_tags.png", "GitHub: tag release-v1.0.0"),
                ],
                "explanation": (
                    "Problem faced: the prod servers run inside the Jenkins container, so when p2-jenkins was recreated "
                    "(see Step 2 d) they stopped and the old pid files pointed to processes that no longer existed. "
                    "Solution: redeploy_prod.ps1 runs deploy.py in the release workspace with models:/<name>@Champion, i.e. "
                    "exactly the registered Champion versions, without creating a new version; deploy.py now only stops "
                    "a process whose command line really is an MLflow server (stale pid files are ignored). The last two "
                    "figures show the final branches and the tag on GitHub."
                ),
            },
        ],
    },
    {
        "title": "Step 6: Disease and Boston house datasets, Random Forest and Logistic Regression, MLflow logging, model registry and experiment tracking",
        "steps": [
            {
                "title": "Step 6 (a): Datasets and data ingest",
                "commands": [".\\.venv\\Scripts\\python.exe src\\ingest.py --dataset all",
                             "Get-ChildItem work-local\\data -Recurse -File | Select-Object File, Length"],
                "figures": [("fig30_data_ingest.png", "Data Ingest: both datasets downloaded from OpenML, validated and split")],
                "explanation": (
                    "Disease dataset: OpenML 'heart-statlog' (id 53), 270 patients with 13 clinical features (age, sex, "
                    "chest pain type, blood pressure, cholesterol, max heart rate, ...) and the label heart disease "
                    "present (120) / absent (150). Boston house dataset: OpenML 'boston' (id 531), 506 houses with 13 "
                    "features (crime rate, rooms, LSTAT, ...). The assignment asks for classifiers, so the price MEDV is "
                    "turned into the label 'above the median price' (250 / 256, balanced). Boston was removed from "
                    "scikit-learn 1.2, OpenML still provides the original data without a login. The ingest step checks "
                    "row count, missing values, a binary label and class balance, converts all features to float64 and "
                    "writes a stratified 80/20 split plus a hash of the data (meta.json)."
                ),
            },
            {
                "title": "Step 6 (b): Training with MLflow tracking (src/train.py)",
                "code_file": "src/train.py",
                "figures": [
                    ("web_mlflow_experiment_dev.png", "Experiment p2-dev: 4 runs per build (2 datasets x 2 models), each with its training dataset and logged model"),
                    ("web_mlflow_run_detail.png", "Run heart-logistic_regression: metrics (CV, training, dev test), parameters, tags, registered model version"),
                    ("web_mlflow_compare_runs.png", "Comparison of the 4 runs of dev build #5 (columns: boston-LR, boston-RF, heart-LR, heart-RF)"),
                ],
                "explanation": (
                    "For each dataset both classifiers are trained: RandomForestClassifier (200 trees, max depth 6) and a "
                    "pipeline StandardScaler + LogisticRegression. 5-fold stratified cross-validation on the training "
                    "split gives cv_accuracy, cv_f1 and cv_roc_auc; every run logs its parameters, metrics, the training "
                    "dataset (mlflow.log_input), tags (Git commit, branch, Jenkins build) and the model with signature and "
                    "input example. The model is stored in skops format; the Random Forest tree type has to be listed in "
                    "skops_trusted_types so that the model server is allowed to load it. The run with the best CV F1 is "
                    "tagged selected_as_best and goes to deployment; the Model Test stage later adds the dev_test_* "
                    "metrics measured through the REST API to the same run."
                ),
            },
            {
                "title": "Step 6 (c): Model registry and aliases",
                "commands": [".\\.venv\\Scripts\\python.exe scripts\\show_registry.py"],
                "figures": [
                    ("fig33_registry_cli.png", "All registry versions with pipeline, model type, branch/tag, aliases and validation status"),
                    ("web_mlflow_models_list.png", "MLflow Model registry: both models, latest version 5 with the alias Champion"),
                ],
                "explanation": (
                    "The registry contains p2-heart-disease-classifier (Logistic Regression won) and p2-boston-housing-"
                    "classifier (Random Forest won). Versions 1-3 come from the three successful dev builds, version 4 "
                    "from pre-prod and version 5 from prod. The aliases follow the slides: Challenger (v3, dev), "
                    "Challenger-pre-test and Challenger-post-test (v4, pre-prod) and Champion (v5, prod). MLflow 3 uses "
                    "aliases instead of the old stages, and dashes are allowed in alias names. The experiments p2-dev (20 "
                    "runs incl. the two failed builds), p2-preprod and p2-prod contain one run per environment and build."
                ),
            },
        ],
    },
    {
        "title": "Step 7: Incorporate the Jenkins Shared Library",
        "steps": [
            {
                "title": "Step 7 (a): Library structure and Jenkinsfile",
                "commands": ["Get-ChildItem shared-library -Recurse -File | Select-Object File, Length",
                             "Get-Content Jenkinsfile"],
                "figures": [("fig36_shared_library_files.png", "Files of the shared library and the 2-line Jenkinsfile")],
                "explanation": (
                    "The library follows the standard layout: vars/ contains the global steps that a Jenkinsfile can call "
                    "(mlopsPipeline, devPipeline, preprodPipeline, prodPipeline, runPy, notifyEmail, resetWork) and "
                    "src/org/p2/Settings.groovy a class with the alias names and the branch/tag rule. The Jenkinsfile is "
                    "the same on every branch and tag: it loads the library in the version of the code being built "
                    "(library \"p2-shared-lib@${env.BRANCH_NAME}\", i.e. dev, main or release-v1.0.0) and calls "
                    "mlopsPipeline(). All pipeline logic therefore lives in one versioned place."
                ),
            },
            {
                "title": "Step 7 (b): Router and settings",
                "code_file": "shared-library/vars/mlopsPipeline.groovy",
                "explanation": (
                    "mlopsPipeline() asks Settings.pipelineFor(BRANCH_NAME, TAG_NAME) which pipeline belongs to the head "
                    "being built: a tag that matches release-* gives prod, main gives pre-prod and dev gives dev. Any "
                    "other head stops with a clear error (they are already excluded by the branch filter)."
                ),
            },
            {
                "title": "Step 7 (c): Shared steps runPy and notifyEmail",
                "code_file": "shared-library/vars/notifyEmail.groovy",
                "explanation": (
                    "runPy runs a script of src/ with the Python virtual environment of the Jenkins image and a work "
                    "directory inside the workspace, so the stages exchange their results (run ids, model URIs, test "
                    "metrics) through small JSON state files. notifyEmail builds and sends the failure e-mail (Mailer "
                    "plugin) once per build, with job, build number, branch, commit, failed stage, console link and the "
                    "model results of the build."
                ),
            },
            {
                "title": "Step 7 (d): Library registered in Jenkins and loaded by the builds",
                "figures": [
                    ("web_jenkins_shared_library_config.png", "Manage Jenkins → System: global trusted library p2-shared-lib, Modern SCM (Git), library path shared-library/"),
                    ("web_jenkins_dev_console_library.png", "Dev build: 'Loading library p2-shared-lib@dev' (refs/heads/dev)"),
                    ("web_jenkins_prod_console.png", "Prod build: 'Loading library p2-shared-lib@release-v1.0.0' resolved from the tag"),
                ],
                "explanation": (
                    "The library is defined by casc.yaml as a global trusted library with the Git retriever and the "
                    "library path shared-library/, so it can live in the same repository as the code. 'Allow default "
                    "version to be overridden' lets each build choose the version: the console logs show that the dev "
                    "build loaded the library from refs/heads/dev and the prod build resolved it from the tag "
                    "refs/tags/release-v1.0.0. Because of this, the library changes of Step 3 (c) were tested on dev "
                    "before they reached main and the release."
                ),
            },
        ],
    },
    {
        "title": "Conclusion",
        "steps": [
            {
                "title": "Summary and problems solved",
                "explanation": (
                    "All tasks of the assignment were implemented and run for real: GitHub repository; Jenkins multibranch "
                    "pipeline that allows dev, main and release tags; push to dev → dev pipeline, merge to main → pre-prod "
                    "pipeline, release tag → prod pipeline; heart disease and Boston house datasets with Random Forest and "
                    "Logistic Regression; MLflow logging, experiment tracking and model registry with the aliases "
                    "Challenger, Challenger-pre-test, Challenger-post-test and Champion; e-mail on a failed model test; "
                    "and a Jenkins Shared Library that contains all pipelines. Problems solved on the way: the MLflow "
                    "model server could not find logged models until the tracking URI and the virtual environment's PATH "
                    "were passed to it; Jenkins does not build tags without the Basic Branch Build Strategies plugin; "
                    "Jenkins kills processes left by a build, so the prod servers use JENKINS_NODE_COOKIE=dontKillMe; the "
                    "reused workspace leaked old results into the e-mail (fixed with resetWork); and recreating the "
                    "Jenkins container stopped the prod servers (start script fixed, redeploy script added). Details are "
                    "in docs/DECISIONS.md."
                ),
            },
        ],
    },
]
