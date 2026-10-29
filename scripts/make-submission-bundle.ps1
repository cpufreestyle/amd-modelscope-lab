$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.IO.Compression.FileSystem

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$bundle = Join-Path $root "submission\amd-modelscope-lab-$stamp.zip"
$items = @(
    "README.md"
    "HANDOFF.md"
    "pyproject.toml"
    "requirements.txt"
    "requirements-dev.txt"
    ".gitignore"
    "src"
    "notebooks"
    "article\template.md"
    "assets"
    "evidence"
    "scripts"
    "tests"
    "submission\checklist.md"
    "submission\gallery-metadata.md"
)

$liveArticle = "article\amd-model-api-practice.md"
$liveChart = "article\assets\benchmark.png"
if (Test-Path -LiteralPath $liveArticle) {
    $items += $liveArticle
}
if (Test-Path -LiteralPath $liveChart) {
    $items += $liveChart
}

$missing = @(
    $items | Where-Object { -not (Test-Path -LiteralPath $_) }
)
if ($missing.Count -gt 0) {
    throw "Missing bundle input(s): $($missing -join ', ')"
}

$archive = [System.IO.Compression.ZipFile]::Open(
    $bundle,
    [System.IO.Compression.ZipArchiveMode]::Create
)
$seen = [System.Collections.Generic.HashSet[string]]::new(
    [System.StringComparer]::OrdinalIgnoreCase
)
try {
    foreach ($item in $items) {
        $fullPath = [System.IO.Path]::GetFullPath((Join-Path $root $item))
        if (Test-Path -LiteralPath $fullPath -PathType Container) {
            $files = Get-ChildItem -LiteralPath $fullPath -Recurse -File -Force
        }
        else {
            $files = @(Get-Item -LiteralPath $fullPath)
        }

        foreach ($file in $files) {
            $relative = [System.IO.Path]::GetRelativePath($root, $file.FullName).Replace("\", "/")
            if ($relative -match '(^|/)(\.git|outputs|__pycache__|\.pytest_cache)(/|$)') {
                continue
            }
            if ($file.Extension -eq ".pyc") {
                continue
            }
            if ($seen.Add($relative)) {
                [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                    $archive,
                    $file.FullName,
                    $relative,
                    [System.IO.Compression.CompressionLevel]::Optimal
                ) | Out-Null
            }
        }
    }
}
finally {
    $archive.Dispose()
}

$sizeKb = [math]::Round((Get-Item -LiteralPath $bundle).Length / 1KB, 1)

Write-Host "Bundle: $bundle"
Write-Host "Size:   $sizeKb KB"
if (Test-Path -LiteralPath $liveArticle) {
    Write-Host "Live article included."
}
else {
    Write-Host "Offline kit only; run a live benchmark before publishing."
}
