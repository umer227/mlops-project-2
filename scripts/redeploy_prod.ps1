<#
  Starts the production model servers again WITHOUT a new release, e.g. after the container
  p2-jenkins was restarted or recreated (the servers run inside it and stop with it).
  Serves exactly the versions that have the alias "Champion" in the MLflow registry
  (no new model version is created), with the code of the release tag workspace.
    heart disease   http://127.0.0.1:5210      Boston housing  http://127.0.0.1:5211
  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\redeploy_prod.ps1 [-Tag release-v1.0.0]
#>
param([string] $Tag = 'release-v1.0.0')
$ErrorActionPreference = 'Stop'
$ws = "/var/jenkins_home/workspace/mlops-project-2_$Tag"
$models = @(@{ds = 'heart'; name = 'p2-heart-disease-classifier'; port = 5210},
            @{ds = 'boston'; name = 'p2-boston-housing-classifier'; port = 5211})
foreach ($m in $models) {
    $cmd = "cd $ws && P2_WORK_DIR=/var/jenkins_home/p2-prod-work P2_PID_DIR=/var/jenkins_home/p2-pids " +
           "/opt/venv/bin/python src/deploy.py --env prod --host 0.0.0.0 --dataset $($m.ds) " +
           "--model-uri models:/$($m.name)@Champion --port $($m.port)"
    docker exec p2-jenkins sh -c $cmd
    if ($LASTEXITCODE) { throw "deploy of $($m.ds) failed" }
}
