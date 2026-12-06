$ErrorActionPreference = "Stop"

$compressor = Join-Path $PSScriptRoot "compress_image.py"
$eventFile = Join-Path ([System.IO.Path]::GetTempPath()) (
    "image-context-hook-" + [guid]::NewGuid().ToString("N") + ".json"
)

try {
    $inputStream = [Console]::OpenStandardInput()
    $fileStream = [System.IO.File]::Open(
        $eventFile,
        [System.IO.FileMode]::CreateNew,
        [System.IO.FileAccess]::Write,
        [System.IO.FileShare]::None
    )
    try {
        $inputStream.CopyTo($fileStream)
    } finally {
        $fileStream.Dispose()
    }

    $launchers = @()
    if ($env:LOCALAPPDATA) {
        $pythonConfig = Join-Path $env:LOCALAPPDATA "Codex\image-context-compressor\python-path.txt"
        if (Test-Path -LiteralPath $pythonConfig) {
            $configuredPython = (Get-Content -Raw -LiteralPath $pythonConfig).Trim()
            if ($configuredPython) {
                $launchers += @{ Command = $configuredPython; Prefix = @() }
            }
        }
    }
    $launchers += @(
        @{ Command = "python.exe"; Prefix = @() },
        @{ Command = "py.exe"; Prefix = @("-3") },
        @{ Command = "python3.exe"; Prefix = @() }
    )

    $venvPython = if ($env:LOCALAPPDATA) {
        Join-Path $env:LOCALAPPDATA "Codex\image-context-compressor\venv\Scripts\python.exe"
    }
    if ($venvPython -and (Test-Path -LiteralPath $venvPython)) {
        $launchers = @(@{ Command = $venvPython; Prefix = @() }) + $launchers
    }

    foreach ($launcher in $launchers) {
        $command = Get-Command $launcher.Command -ErrorAction SilentlyContinue
        $commandPath = if ($command) { $command.Source } else { $launcher.Command }
        if (-not (Test-Path -LiteralPath $commandPath)) {
            continue
        }

        $startInfo = [System.Diagnostics.ProcessStartInfo]::new()
        $startInfo.FileName = $commandPath
        $arguments = @($launcher.Prefix) + @('"' + $compressor.Replace('"', '\"') + '"')
        $startInfo.Arguments = $arguments -join " "
        $startInfo.UseShellExecute = $false
        $startInfo.RedirectStandardInput = $false
        $startInfo.RedirectStandardOutput = $false
        $startInfo.RedirectStandardError = $false
        $startInfo.Environment["CODEX_IMAGE_COMPRESSOR_EVENT_PATH"] = $eventFile

        $process = [System.Diagnostics.Process]::Start($startInfo)
        $process.WaitForExit()
        exit $process.ExitCode
    }

    [Console]::Out.WriteLine("{}")
    exit 0
} finally {
    Remove-Item -LiteralPath $eventFile -Force -ErrorAction SilentlyContinue
}
