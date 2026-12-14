# Dot-source in every PowerShell window used for this project:   . .\scripts\env.ps1
$env:MLFLOW_TRACKING_URI      = 'http://127.0.0.1:5002'
$env:MLFLOW_DISABLE_TELEMETRY = 'true'
$env:MLFLOW_DISABLE_AGENT_HINT = '1'
$env:P2_WORK_DIR              = 'D:\mlops project 2\work-local'
$env:P2_DATA_CACHE            = 'D:\mlops project 2\data\openml_cache'
$env:GIT_TERMINAL_PROMPT      = '0'
# native tools print UTF-8; decode it correctly when piped
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
