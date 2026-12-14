<#
  Calls the two production (Champion) model APIs deployed by the prod pipeline.
    heart disease   http://127.0.0.1:5210/invocations
    Boston housing  http://127.0.0.1:5211/invocations
  Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\predict_prod.ps1
#>
$ErrorActionPreference = 'Stop'

function Invoke-Model($Name, $Port, $Columns, $Rows) {
    $body = @{ dataframe_split = @{ columns = $Columns; data = $Rows } } | ConvertTo-Json -Depth 6 -Compress
    $ping = (Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$Port/ping").StatusCode
    $ver  = (Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$Port/version").Content
    $res  = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$Port/invocations" -ContentType 'application/json' -Body $body
    Write-Host ("{0} (port {1}): /ping={2}, MLflow {3}, predictions = [{4}]" -f $Name, $Port, $ping, $ver, ($res.predictions -join ', '))
}

$heartCols = 'age','sex','chest','resting_blood_pressure','serum_cholestoral','fasting_blood_sugar',
             'resting_electrocardiographic_results','maximum_heart_rate_achieved','exercise_induced_angina',
             'oldpeak','slope','number_of_major_vessels','thal'
# patient 1: 70 y, chest pain type 4, 3 vessels, thal 3 -> disease expected; patient 2: young, healthy values
Invoke-Model 'Heart disease  ' 5210 $heartCols @(@(70,1,4,130,322,0,2,109,0,2.4,2,3,3), @(45,0,2,120,200,0,0,170,0,0.0,1,0,3))

$bostonCols = 'CRIM','ZN','INDUS','CHAS','NOX','RM','AGE','DIS','RAD','TAX','PTRATIO','B','LSTAT'
# house 1: first row of the dataset (MEDV 24.0 > median 21.2 -> 1); house 2: high crime, few rooms, high LSTAT -> 0
Invoke-Model 'Boston housing ' 5211 $bostonCols @(@(0.00632,18,2.31,0,0.538,6.575,65.2,4.09,1,296,15.3,396.9,4.98), @(15.0,0,18.1,0,0.7,5.5,95,1.6,24,666,20.2,350,25.0))
Write-Host '1 = heart disease present / house above the median price'
