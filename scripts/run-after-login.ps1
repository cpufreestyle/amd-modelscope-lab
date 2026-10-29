#!/usr/bin/env pwsh
# Verify ModelScope login from a Playwright session, then run the 10-call live matrix.
# Token is read from the browser cookie and passed only through this process env.
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$session = if ($env:PLAYWRIGHT_SESSION) { $env:PLAYWRIGHT_SESSION } else { "fresh-probe" }
$cli = "npx", "--yes", "--package", "@playwright/cli", "playwright-cli", "-s=$session", "--raw", "run-code"

Write-Host "== 1. verify ModelScope login in session '$session' =="
$probe = @'
async () => {
  const r = await page.evaluate(async () => {
    const info = await fetch("/api/v1/users/login/info", { credentials: "include" });
    const infoTxt = await info.text();
    let user = null;
    try { const j = JSON.parse(infoTxt); user = j && j.Data && j.Data.UserName ? j.Data.UserName : null; } catch (e) {}
    return { loginStatus: info.status, user, infoBody: infoTxt.slice(0, 200) };
  });
  return JSON.stringify(r);
}
'@
$probe | Out-File -FilePath "$env:TEMP\amd_probe.js" -Encoding utf8
$raw = & $cli (Get-Content "$env:TEMP\amd_probe.js" -Raw) 2>&1
Remove-Item "$env:TEMP\amd_probe.js" -ErrorAction SilentlyContinue
Write-Host $raw

$parsed = $raw | ConvertFrom-Json
if (-not $parsed -or $parsed.loginStatus -ne 200 -or -not $parsed.user -or $parsed.user -eq "current") {
    Write-Error "ModelScope login not confirmed. Log in at https://modelscope.cn/my/settings/token first, then re-run."
    exit 3
}

Write-Host "Login confirmed as: $($parsed.user)"
Write-Host ""
Write-Host "== 2. read the SDK token from /v1/users/tokens =="
$tok = @'
async () => {
  const r = await page.evaluate(async () => {
    const res = await fetch("/api/v1/users/tokens", { credentials: "include" });
    const txt = await res.text();
    let token = "";
    try {
      const j = JSON.parse(txt);
      const d = j && j.Data;
      if (Array.isArray(d)) { token = (d[0] && (d[0].Token || d[0].token)) || ""; }
      else if (d) { token = d.Token || d.token || d.AccessToken || ""; }
      if (!token) { token = j && (j.Token || j.token) || ""; }
    } catch (e) {}
    return { status: res.status, body: txt.slice(0, 400), token };
  });
  return JSON.stringify(r);
}
'@
$tok | Out-File -FilePath "$env:TEMP\amd_tok.js" -Encoding utf8
$traw = & $cli (Get-Content "$env:TEMP\amd_tok.js" -Raw) 2>&1
Remove-Item "$env:TEMP\amd_tok.js" -ErrorAction SilentlyContinue
Write-Host ($traw -replace '"token":"[^"]*"', '"token":"<redacted>"')

$tp = $traw | ConvertFrom-Json
if (-not $tp -or $tp.status -ne 200 -or -not $tp.token) {
    Write-Error "Could not read the SDK token. Create one at https://modelscope.cn/my/settings/token, then re-run."
    exit 4
}

Write-Host "Token acquired (fingerprint only, value never printed)."
Write-Host ""
Write-Host "== 3. run 5 scenarios x 2 models = 10 live calls =="
$env:MODELSCOPE_SDK_TOKEN = $tp.token
$env:PYTHONPATH = "$root\src;$env:PYTHONPATH"

python -m amd_lab doctor
if ($LASTEXITCODE -ne 0) { Write-Error "doctor failed"; exit $LASTEXITCODE }

python -m amd_lab run --profile free --yes --out "outputs\run-live-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
if ($LASTEXITCODE -ne 0) { Write-Error "live run failed"; exit $LASTEXITCODE }

python -m amd_lab render --latest
if ($LASTEXITCODE -ne 0) { Write-Error "render failed"; exit $LASTEXITCODE }

Write-Host ""
Write-Host "Done. Check outputs/run-live-*/ and article/amd-model-api-practice.md"
