# Qwen3.5-35B-A3B 批量结构化推理驱动（走 curl + 系统代理；token 读环境变量 MS_TOKEN，不落盘）
# 产出 results_stress.json（schema 同 results_v3.json：id/status/ms/raw/parsed）
param([string[]]$Ids, [string]$Out = "results_stress.json")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$dir = "D:\ai share\repo\amd-modelscope-lab\outputs\guide-vlm-20261207"
$tok = $env:MS_TOKEN
if ([string]::IsNullOrEmpty($tok) -or -not $tok.StartsWith("ms-")) { throw "未设置 MS_TOKEN" }
$model = "Qwen/Qwen3.5-35B-A3B"
$api = "https://api-inference.modelscope.cn/v1/chat/completions"
$prompt = @"
你在分析一张照片，供视障导盲使用。只输出 JSON，不要任何解释或代码块标记。
字段：
  "scene": "street" 或 "not_street"（只有真实户外通行场景才算 street）
  "objects": 你确实看到的物体列表，用中文名词，最多 6 个
  "hazard": 最要紧的危险，没有就填 "none"
  "action": 建议动作，没有就填 "none"
  "confidence": "high" 或 "low"
规则：objects 里不许出现你没看见的东西；scene 为 not_street 时 hazard 和 action 都填 none。
"@

$imgs = Get-ChildItem -File $dir -Filter *.jpg | Sort-Object Name
if ($Ids) { $imgs = $imgs | Where-Object { $Ids -contains $_.BaseName } }
$doneIds = @{}
$resFile = Join-Path $dir $Out
if (Test-Path $resFile) {
  try { foreach ($x in (Get-Content -Raw $resFile | ConvertFrom-Json -AsHashtable)) { $doneIds[$x.id] = $true } } catch {}
}
$rows = @()
if (Test-Path $resFile) { $rows = @(Get-Content -Raw $resFile | ConvertFrom-Json -AsHashtable) }

foreach ($img in $imgs) {
  $id = $img.BaseName
  if ($doneIds.ContainsKey($id)) { continue }
  $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($img.FullName))
  $body = @{ model = $model; temperature = 0.1; max_tokens = 300
    messages = @(@{ role = "user"; content = @(
        @{ type = "image_url"; image_url = @{ url = "data:image/jpeg;base64,$b64" } },
        @{ type = "text"; text = $prompt } ) }) } | ConvertTo-Json -Depth 10 -Compress
  $bf = Join-Path $dir "_req.json"
  [IO.File]::WriteAllBytes($bf, [Text.Encoding]::UTF8.GetBytes($body))
  $rec = $null
  for ($a = 0; $a -lt 4; $a++) {
    $t0 = Get-Date
    $rf = Join-Path $dir "_resp.json"
    $code = curl.exe -s --max-time 60 --proxy http://127.0.0.1:7897 -o $rf -w "%{http_code}" -X POST $api -H "Authorization: Bearer $tok" -H "Content-Type: application/json" --data-binary "@$bf" 2>$null
    $ms = [int]((Get-Date) - $t0).TotalMilliseconds
    $txt = if (Test-Path $rf) { Get-Content -Raw $rf -Encoding UTF8 } else { "" }
    Remove-Item $rf -ErrorAction SilentlyContinue
    $content = ""
    if ($code -eq "200") {
      try { $j = $txt | ConvertFrom-Json -AsHashtable; $content = $j.choices[0].message.content } catch { $content = "" }
    }
    if ($code -eq "200" -and $content) { $rec = @{ id = $id; status = 200; ms = $ms; raw = $content.Trim() }; break }
    Start-Sleep -Seconds (4 * ($a + 1))
  }
  if (-not $rec) { $rec = @{ id = $id; status = 0; ms = 0; raw = "FAILED" } }
  $clean = ($rec.raw -replace '^```(?:json)?', '' -replace '```$', '').Trim()
  $parsed = $null
  try { $parsed = $clean | ConvertFrom-Json } catch { $parsed = $null }
  $rows += [pscustomobject]@{ id = $rec.id; status = $rec.status; ms = $rec.ms; raw = $rec.raw; parsed = $parsed }
  ($rows | ConvertTo-Json -Depth 8 -AsArray) | Set-Content -Encoding UTF8 $resFile
  $sc = if ($parsed) { $parsed.scene } else { "PARSE_FAIL" }
  Write-Output ("{0,-22} {1} {2}ms {3}" -f $id, $rec.status, $rec.ms, $sc)
  Start-Sleep -Milliseconds 700
}
Remove-Item (Join-Path $dir "_req.json") -ErrorAction SilentlyContinue
Write-Output ("TOTAL rows=" + $rows.Count)
