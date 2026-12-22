<#
.SYNOPSIS
  包装 tressform 的 inspect_hair.py：对象清单 / 成对穿插 / 截面 SVG（只读，后台，不保存 blend）。
.DESCRIPTION
  面向低模四边面控制网格（几千面级）；百万三角面发丝 GLB 慎用（BVH 慢，结论仅参考）。
.EXAMPLE
  powershell -File tress_inspect.ps1 -Blend hair.blend -Inventory -Report ".\qc\inventory.json"
  powershell -File tress_inspect.ps1 -Blend hair.blend -Collection "Hair" -Pairs -Modes cage,viewport,render-levels -Report ".\qc\geom.json"
  powershell -File tress_inspect.ps1 -Blend hair.blend -Collection "Hair" -SectionsSvg ".\qc\cuts.svg" -Normal 0,0,1 -Fractions 0.4,0.55,0.7 -Report ".\qc\fit.json"
#>
param(
  [Parameter(Mandatory = $true)][string]$Blend,
  [string]$Collection,
  [switch]$Inventory,
  [switch]$Pairs,
  [string[]]$Modes,
  [string]$Guide,
  [string]$SectionsSvg,
  [string]$SectionMode,
  [double[]]$Normal,
  [double[]]$Fractions,
  [string]$Report,
  [switch]$IncludeHidden,
  [string]$BlenderExe = 'H:\blender\blender.exe',
  [string]$TressformRoot = 'H:\3d建模\tools\tressform'
)
$ErrorActionPreference = 'Stop'
$script = Join-Path $TressformRoot 'scripts\inspect_hair.py'
if (-not (Test-Path -LiteralPath $script)) { throw "找不到 $script（先克隆 tressform 到 tools 目录）" }
if (-not (Test-Path -LiteralPath $Blend)) { throw "找不到 blend: $Blend" }
if (-not (Test-Path -LiteralPath $BlenderExe)) { throw "找不到 Blender: $BlenderExe" }
if ((-not $Inventory) -and (-not $Collection)) { throw '非 -Inventory 模式需要 -Collection' }

$forward = @()
if ($Collection) { $forward += '--collection'; $forward += $Collection }
if ($Inventory) { $forward += '--inventory' }
if ($Pairs) { $forward += '--pairs' }
if ($Modes) { $forward += '--modes'; $forward += $Modes }
if ($Guide) { $forward += '--guide'; $forward += $Guide }
if ($SectionsSvg) { $forward += '--sections-svg'; $forward += $SectionsSvg }
if ($SectionMode) { $forward += '--section-mode'; $forward += $SectionMode }
if ($Normal) {
  if ($Normal.Count -ne 3) { throw '-Normal 需要 3 个数，如 0,0,1' }
  $forward += '--normal'; $forward += "$($Normal[0])"; $forward += "$($Normal[1])"; $forward += "$($Normal[2])"
}
if ($Fractions) { $forward += '--fractions'; foreach ($f in $Fractions) { $forward += "$f" } }
if ($Report) { $forward += '--report'; $forward += $Report }
if ($IncludeHidden) { $forward += '--include-hidden' }

$common = @('--background', '--factory-startup', '--disable-autoexec', $Blend, '--python-exit-code', '1', '--python', $script, '--')
& $BlenderExe @common @forward
exit $LASTEXITCODE
