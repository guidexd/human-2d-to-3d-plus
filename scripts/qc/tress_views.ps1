<#
.SYNOPSIS
  包装 tressform 的 render_views.py：正交灰模 / 剪影 / 亮带 / 分色渲染 + manifest 同机位复拍。
.DESCRIPTION
  只读：在独立场景对当前帧求值网格渲染，不保存 .blend，不改源工程。
  输出目录必须是新目录（已存在会由脚本自己拒绝）。
.EXAMPLE
  powershell -File tress_views.ps1 -Blend hair.blend -Collection "Hair" -Style silhouette -Out ".\qc\sil_a"
  powershell -File tress_views.ps1 -Blend hair_fix.blend -Collection "Hair" -Style silhouette -FrameFrom ".\qc\sil_a\manifest.json" -Out ".\qc\sil_b"
  powershell -File tress_views.ps1 -Blend hair.blend -Collection "Hair" -Style clay -Views front,oblique,right -Center 0,0,0.367 -Scale 0.10 -Size 1024 -Out ".\qc\neck"
#>
param(
  [Parameter(Mandatory = $true)][string]$Blend,
  [Parameter(Mandatory = $true)][string]$Collection,
  [Parameter(Mandatory = $true)][string]$Out,
  [ValidateSet('clay', 'gloss', 'silhouette', 'parts')][string]$Style = 'clay',
  [string[]]$Views,
  [string]$FrameFrom,
  [double[]]$Center,
  [double]$Scale = 0,
  [int]$Size = 0,
  [string[]]$Only,
  [string[]]$Hide,
  [string]$Guide,
  [double[]]$Front,
  [double[]]$Up,
  [string]$Levels = '',
  [switch]$IncludeHidden,
  [string]$BlenderExe = 'H:\blender\blender.exe',
  [string]$TressformRoot = 'H:\3d建模\tools\tressform'
)
$ErrorActionPreference = 'Stop'
$script = Join-Path $TressformRoot 'scripts\render_views.py'
if (-not (Test-Path -LiteralPath $script)) { throw "找不到 $script（先克隆 tressform 到 tools 目录）" }
if (-not (Test-Path -LiteralPath $Blend)) { throw "找不到 blend: $Blend" }
if (-not (Test-Path -LiteralPath $BlenderExe)) { throw "找不到 Blender: $BlenderExe" }

$forward = @()
$forward += '--collection'; $forward += $Collection
$forward += '--out'; $forward += $Out
$forward += '--style'; $forward += $Style
if ($Views) { $forward += '--views'; $forward += $Views }
if ($FrameFrom) { $forward += '--frame-from'; $forward += $FrameFrom }
if ($Center) {
  if ($Center.Count -ne 3) { throw '-Center 需要 3 个数，如 0,0,0.367' }
  $forward += '--center'; $forward += "$($Center[0])"; $forward += "$($Center[1])"; $forward += "$($Center[2])"
}
if ($Scale -gt 0) { $forward += '--scale'; $forward += "$Scale" }
if ($Size -gt 0) { $forward += '--size'; $forward += "$Size" }
if ($Only) { foreach ($x in $Only) { $forward += '--only'; $forward += $x } }
if ($Hide) { foreach ($x in $Hide) { $forward += '--hide'; $forward += $x } }
if ($Guide) { $forward += '--guide'; $forward += $Guide }
if ($Front) {
  if ($Front.Count -ne 3) { throw '-Front 需要 3 个数' }
  $forward += '--front'; $forward += "$($Front[0])"; $forward += "$($Front[1])"; $forward += "$($Front[2])"
}
if ($Up) {
  if ($Up.Count -ne 3) { throw '-Up 需要 3 个数' }
  $forward += '--up'; $forward += "$($Up[0])"; $forward += "$($Up[1])"; $forward += "$($Up[2])"
}
if ($Levels) { $forward += '--levels'; $forward += $Levels }
if ($IncludeHidden) { $forward += '--include-hidden' }

$common = @('--background', '--factory-startup', '--disable-autoexec', $Blend, '--python-exit-code', '1', '--python', $script, '--')
& $BlenderExe @common @forward
exit $LASTEXITCODE
