$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$hadSdkToken = Test-Path Env:MODELSCOPE_SDK_TOKEN
$previousSdkToken = $env:MODELSCOPE_SDK_TOKEN
$exitCode = 0

try {
    if (-not $env:MODELSCOPE_SDK_TOKEN -and -not $env:MODELSCOPE_API_TOKEN) {
        $secure = Read-Host -AsSecureString "Paste ModelScope SDK Token (input hidden)"
        $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try {
            $env:MODELSCOPE_SDK_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
        }
        finally {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
        }
    }

    $src = Join-Path $root "src"
    $env:PYTHONPATH = if ($env:PYTHONPATH) { "$src;$env:PYTHONPATH" } else { $src }

    python -m amd_lab doctor
    $exitCode = $LASTEXITCODE

    if ($exitCode -eq 0) {
        python -m amd_lab run --profile free --yes
        $exitCode = $LASTEXITCODE
    }

    if ($exitCode -eq 0) {
        python -m amd_lab render --latest
        $exitCode = $LASTEXITCODE
    }

    if ($exitCode -eq 0) {
        Write-Host ""
        Write-Host "Done. Check article/amd-model-api-practice.md"
    }
}
finally {
    if ($hadSdkToken) {
        $env:MODELSCOPE_SDK_TOKEN = $previousSdkToken
    }
    else {
        Remove-Item Env:MODELSCOPE_SDK_TOKEN -ErrorAction SilentlyContinue
    }
}

exit $exitCode
