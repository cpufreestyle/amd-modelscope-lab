# 从 Wikimedia Commons 检索导盲压测候选图，生成 candidates.json + labels.skeleton.json
# 只做检索与清单，不下载（下载/标注在用户确认候选后进行）。
# 走 Invoke-WebRequest（经本机系统代理可达 commons）。
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$root = "D:\ai share\repo\amd-modelscope-lab"
$outDir = Join-Path $root "outputs\guide-vlm-20261207"
$api = "https://commons.wikimedia.org/w/api.php"

# slug = 已有类别从既有编号之后接续；hint = 建议 scene（仅供参考，真值由人填）
$queries = @(
  @{ slug="tactile_paving";   start=3; want=4; hint="street";    q="tactile paving on sidewalk" }
  @{ slug="stairs";           start=3; want=5; hint="street";    q="outdoor stone stairs city street" }
  @{ slug="crosswalk";        start=3; want=6; hint="street";    q="pedestrian zebra crossing street" }
  @{ slug="barrier";          start=3; want=5; hint="street";    q="road construction barrier sidewalk" }
  @{ slug="sidewalk_obstacle";start=3; want=5; hint="street";    q="bicycle on pavement" }
  @{ slug="escalator";        start=3; want=3; hint="street";    q="escalator station public" }
  @{ slug="night_crosswalk";  start=1; want=4; hint="street";    q="crosswalk night city street lights" }
  @{ slug="wet_sidewalk";     start=1; want=4; hint="street";    q="wet pavement reflection" }
  @{ slug="curb_ramp";        start=1; want=3; hint="street";    q="curb ramp sidewalk" }
  @{ slug="notstreet_meter";  start=1; want=5; hint="not_street";q="parking meter" }
  @{ slug="notstreet_hydrant";start=1; want=4; hint="not_street";q="fire hydrant close up" }
  @{ slug="notstreet_sign";   start=1; want=4; hint="not_street";q="road traffic sign close up pole" }
)

function CleanArtist($html) {
  if (-not $html) { return "" }
  $t = ($html -replace '<[^>]+>', ' ')
  $t = $t -replace '&nbsp;', ' ' -replace '&amp;', '&' -replace '&#160;', ' ' -replace '&quot;','"'
  ($t -replace '\s+', ' ').Trim()
}

$seen = @{}
$cands = @()
foreach ($q in $queries) {
  $limit = [int]($q.want * 6)
  $uri = "$api" + "?action=query&generator=search&gsrsearch=" +
         [Uri]::EscapeDataString($q.q) + "&gsrnamespace=6&gsrlimit=$limit" +
         "&prop=imageinfo&iiprop=url|thumburl|extmetadata&iiurlwidth=640&format=json"
  try {
    $r = Invoke-WebRequest -Uri $uri -TimeoutSec 40 -UseBasicParsing
    $j = $r.Content | ConvertFrom-Json -AsHashtable
    $pages = $j.query.pages.Values
  } catch { Write-Output ("检索失败 " + $q.slug + ": " + $_.Exception.Message); continue }

  $picked = 0; $idx = [int]$q.start
  foreach ($p in $pages) {
    if ($picked -ge $q.want) { break }
    $ii = $p.imageinfo
    if (-not $ii) { continue }
    $ii = $ii[0]
    $url = $ii.url
    if ($p.title -notmatch '(?i)\.(jpg|jpeg)$') { continue }      # 只取 jpg（ii.url 带 ?utm 后缀，用标题判扩展名）
    $title = $p.title
    if ($seen.ContainsKey($title)) { continue }
    $seen[$title] = $true
    $lic = ""
    $artist = ""
    if ($ii.extmetadata) {
      if ($ii.extmetadata.LicenseShortName) { $lic = $ii.extmetadata.LicenseShortName.value }
      if ($ii.extmetadata.Artist)           { $artist = CleanArtist $ii.extmetadata.Artist.value }
    }
    $cands += [ordered]@{
      id = "$($q.slug)_$idx"
      slug = $q.slug
      commons_title = $title
      file_url = $url
      thumb_url = $ii.thumburl
      license = $lic
      author = $artist
      suggested_scene = $q.hint
      scene = ""
      downloaded = $false
    }
    $picked++; $idx++
  }
  Write-Output ("{0,-18} 取到 {1}/{2}" -f $q.slug, $picked, $q.want)
}

$candPath = Join-Path $outDir "candidates.json"
($cands | ConvertTo-Json -Depth 5) | Set-Content -Encoding UTF8 $candPath

# labels 骨架：现有 12 张真值填好 + 候选留空待人工确认
$gt = [ordered]@{
  barrier_1="street"; barrier_2="street"; crosswalk_1="street"; crosswalk_2="street"
  escalator_1="street"; escalator_2="not_street"; sidewalk_obstacle_1="street"
  sidewalk_obstacle_2="street"; stairs_1="street"; stairs_2="street"
  tactile_paving_1="not_street"; tactile_paving_2="street"
}
$labels = [ordered]@{ "_note" = "scene 真值需人工核对后填 street/not_street；suggested_scene 仅是脚本按类别的猜测。" }
foreach ($k in $gt.Keys) { $labels[$k] = $gt[$k] }
foreach ($c in $cands) { $labels[$c.id] = "" }
$labPath = Join-Path $outDir "labels.skeleton.json"
($labels | ConvertTo-Json -Depth 5) | Set-Content -Encoding UTF8 $labPath

Write-Output ("---- 候选合计: " + $cands.Count + " 张  (目标补到 ~50，现有 12)")
Write-Output ("写入 candidates.json / labels.skeleton.json 于 " + $outDir)
$bySug = $cands | Group-Object suggested_scene | ForEach-Object { "$($_.Name)=$($_.Count)" }
Write-Output ("建议 scene 分布: " + ($bySug -join ', '))
