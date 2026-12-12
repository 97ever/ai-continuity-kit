$ErrorActionPreference = 'Stop'
$runner = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (!$runner) { throw 'Python 3.10+ required on PATH as python' }
& $runner.Source -I (Join-Path $PSScriptRoot 'kit.py') @args
exit $LASTEXITCODE
