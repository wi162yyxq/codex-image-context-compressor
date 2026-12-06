param(
    [switch]$SkipDependencyInstall,
    [switch]$SkipPluginInstall
)

$ErrorActionPreference = "Stop"
$RepoRoot = $PSScriptRoot
$PluginRoot = Join-Path $RepoRoot "plugins\image-context-compressor"
$Compressor = Join-Path $PluginRoot "hooks\compress_image.py"
$ManageHook = Join-Path $RepoRoot "scripts\manage_hook.py"
$DataRoot = if ($env:LOCALAPPDATA) {
    Join-Path $env:LOCALAPPDATA "Codex\image-context-compressor"
} else {
    Join-Path $HOME ".codex\image-context-compressor"
}

function Get-ActualPython {
    $candidates = @(
        @{ Name = "py"; Prefix = @("-3") },
        @{ Name = "python"; Prefix = @() },
        @{ Name = "python3"; Prefix = @() }
    )

    foreach ($candidate in $candidates) {
        $command = Get-Command $candidate.Name -ErrorAction SilentlyContinue
        if (-not $command) {
            continue
        }
        $actual = & $command.Source @($candidate.Prefix) -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $actual) {
            return [pscustomobject]@{
                Command = $command.Source
                Prefix = @($candidate.Prefix)
                Actual = [string]$actual
            }
        }
    }
    throw "Python 3 was not found. Install Python 3.10 or newer and run this script again."
}

function Test-Pillow($Python) {
    & $Python.Command @($Python.Prefix) -c "import PIL" 2>$null
    return $LASTEXITCODE -eq 0
}

if (-not (Get-Command codex -ErrorAction SilentlyContinue)) {
    throw "Codex CLI was not found on PATH."
}
if (-not (Test-Path -LiteralPath $Compressor)) {
    throw "Compressor script not found: $Compressor"
}

$Python = Get-ActualPython
if (-not (Test-Pillow $Python)) {
    if ($SkipDependencyInstall) {
        throw "Pillow is not installed. Run without -SkipDependencyInstall or install Pillow manually."
    }

    $Venv = Join-Path $DataRoot "venv"
    if (-not (Test-Path -LiteralPath (Join-Path $Venv "Scripts\python.exe"))) {
        New-Item -ItemType Directory -Path $DataRoot -Force | Out-Null
        & $Python.Command @($Python.Prefix) -m venv $Venv
    }
    $VenvPython = Join-Path $Venv "Scripts\python.exe"
    & $VenvPython -m pip install --disable-pip-version-check Pillow
    $Python = [pscustomobject]@{
        Command = $VenvPython
        Prefix = @()
        Actual = $VenvPython
    }
}

New-Item -ItemType Directory -Path $DataRoot -Force | Out-Null
[System.IO.File]::WriteAllText(
    (Join-Path $DataRoot "python-path.txt"),
    $Python.Actual,
    [System.Text.UTF8Encoding]::new($false)
)

if (-not $SkipPluginInstall) {
    & codex plugin marketplace add $RepoRoot --json
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to register the local plugin marketplace."
    }
    & codex plugin add "image-context-compressor@image-context-tools" --json
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to install image-context-compressor."
    }
}

& $Python.Actual $ManageHook --install --python $Python.Actual --compressor $Compressor
if ($LASTEXITCODE -ne 0) {
    throw "Failed to register the compatibility user hook."
}

Write-Host ""
Write-Host "Installation complete."
Write-Host "1. Restart Codex."
Write-Host "2. Open Settings > Hooks."
Write-Host "3. Review and trust 'Compressing image for context'."
