param(
    [switch]$KeepPlugin
)

$ErrorActionPreference = "Stop"
$RepoRoot = $PSScriptRoot
$ManageHook = Join-Path $RepoRoot "scripts\manage_hook.py"
$VenvPython = Join-Path $env:LOCALAPPDATA "Codex\image-context-compressor\venv\Scripts\python.exe"

$Python = if (Test-Path -LiteralPath $VenvPython) {
    $VenvPython
} else {
    $command = Get-Command py, python, python3 -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $command) {
        throw "Python 3 was not found."
    }
    $command.Source
}

& $Python $ManageHook --remove

if (-not $KeepPlugin -and (Get-Command codex -ErrorAction SilentlyContinue)) {
    & codex plugin remove "image-context-compressor@image-context-tools"
    & codex plugin marketplace remove "image-context-tools"
}

Write-Host "Uninstall complete. Restart Codex to reload hooks."
