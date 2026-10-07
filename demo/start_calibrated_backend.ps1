# Explicit local demo selection; does not generate/import/reconstruct a case.
$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $PSScriptRoot
$demoDirectory = Join-Path $PSScriptRoot 'generated-rich'
if (-not (Test-Path -LiteralPath (Join-Path $demoDirectory 'diagnostics/calibrated/dense/fused.ply'))) {
    throw 'Existing calibrated dense cloud is missing. No reconstruction will be started.'
}
$env:FORENSIC_DEMO_DIRECTORY = $demoDirectory
Set-Location -LiteralPath $projectDirectory
& (Join-Path $projectDirectory '.runtime/python311/python.exe') -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
exit $LASTEXITCODE
