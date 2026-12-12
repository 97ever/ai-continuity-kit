[CmdletBinding()]
param([string]$Ref = 'HEAD')
$ErrorActionPreference = 'Stop'

function Invoke-ProjectGit {
    param([string[]]$Arguments)
    $output = & git @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Git object check failed ($($Arguments[0]))"
    }
    return ($output -join "`n")
}

$delivery = Invoke-ProjectGit @('rev-parse', '--verify', '--end-of-options', "$Ref^{commit}")
$path = '.ai/handoff/VERIFY_TASK.md'
$blob = Invoke-ProjectGit @('rev-parse', '--verify', "${delivery}:$path")
$body = Invoke-ProjectGit @('cat-file', 'blob', $blob)
$lines = @($body -split "`n" | Where-Object { $_ -cmatch '^Commit:' })
if ($lines.Count -ne 1 -or $lines[0] -cnotmatch '^Commit: *([0-9a-f]{40}|[0-9a-f]{64})$') {
    throw 'Missing or ambiguous implementation commit'
}
$target = $Matches[1]
if ((Invoke-ProjectGit @('rev-parse', '--verify', "$delivery^1")) -cne $target) {
    throw 'Implementation is not the first parent'
}
if ((Invoke-ProjectGit @('diff-tree', '--no-commit-id', '--name-only', '-r', $target, $delivery)) -cne $path) {
    throw 'Expected a task-only delivery'
}
Write-Output "Delivery: $delivery"
Write-Output "Task blob: $blob"
Write-Output $body
