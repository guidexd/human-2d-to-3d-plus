<#
.SYNOPSIS
  Point Edit 3D 一次性配置（human-2d-to-3d-plus · 线 A）
.DESCRIPTION
  1) 把 point_edit_3d.zip 装进 Blender 用户插件目录并启用（保存 userpref）
  2) 在 tools\point-edit-3d\plugins\point-edit-3d\web 执行 npm install（缺 node_modules 时）
  3) 生成 .trae\mcp.json 的 point-edit-3d 条目（-WriteMcp 才写入；默认只打印片段）
  只做本机配置，不改 point-edit-3d 仓库源码，不改任何 .blend。
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File setup_pe3d.ps1 -DryRun
  powershell -ExecutionPolicy Bypass -File setup_pe3d.ps1 -WriteMcp
#>
param(
  [string]$BlenderExe = 'H:\blender\blender.exe',
  [string]$NodeDir = 'H:\3d建模\tools\node-v22.14.0-win-x64',
  [string]$Pe3dRoot = 'H:\3d建模\tools\point-edit-3d',
  [string]$McpJson = 'H:\3d建模\.trae\mcp.json',
  [int]$Port = 9877,
  [switch]$SkipAddon,
  [switch]$SkipNpm,
  [switch]$WriteMcp,
  [switch]$Force,
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'

$web = Join-Path $Pe3dRoot 'plugins\point-edit-3d\web'
$zip = Join-Path $Pe3dRoot 'plugins\point-edit-3d\blender\point_edit_3d.zip'
$mcpServer = Join-Path $Pe3dRoot 'plugins\point-edit-3d\server.bundle.cjs'
$nodeExe = Join-Path $NodeDir 'node.exe'
$npmCmd = Join-Path $NodeDir 'npm.cmd'
$nodeModules = Join-Path $web 'node_modules'

Write-Host "== Point Edit 3D 配置 =="
Write-Host "Blender : $BlenderExe"
Write-Host "Node    : $NodeDir"
Write-Host "仓库    : $Pe3dRoot"
Write-Host "MCP 配置: $McpJson"
Write-Host "端口    : $Port"

foreach ($p in @($BlenderExe, $zip, $mcpServer, $nodeExe, $npmCmd)) {
  if (-not (Test-Path -LiteralPath $p)) { throw "缺少文件: $p" }
}

# ---------- 1) Blender 插件 ----------
if ($SkipAddon) {
  Write-Host "[1/3] 跳过 Blender 插件安装 (-SkipAddon)"
} else {
  $py = @"
import bpy, addon_utils
r = bpy.ops.preferences.addon_install(filepath=r'$zip', overwrite=True)
print('PE3D_ADDON_INSTALL', r)
mod = addon_utils.enable('point_edit_3d', default_set=True, persistent=True)
print('PE3D_ADDON_ENABLE', bool(mod))
if bpy.context.preferences.use_preferences_save is not None:
    pass
try:
    bpy.ops.wm.save_userpref()
    print('PE3D_USERPREF_SAVED', True)
except Exception as e:
    print('PE3D_USERPREF_SAVED', False, e)
print('PE3D_ADDON_CHECK', addon_utils.check('point_edit_3d'))
"@
  if ($DryRun) {
    Write-Host "[1/3] (DryRun) 将执行: blender -b --factory-startup --python-expr <安装 $zip 并启用 point_edit_3d + save_userpref>"
  } else {
    Write-Host "[1/3] 安装 Blender 插件: $zip"
    $out = & $BlenderExe -b --factory-startup --python-expr $py 2>&1 | Out-String
    $lines = ($out -split "`r?`n") | Where-Object { $_ -match 'PE3D_|Error|Traceback' }
    $lines | ForEach-Object { Write-Host "      $_" }
    if (-not ($out -match 'PE3D_ADDON_CHECK \(True')) {
      Write-Host "      [警告] 插件启用状态未确认，请手动在 Blender 偏好设置里检查 Point Edit 3D。"
    }
  }
}

# ---------- 2) npm install ----------
if ($SkipNpm) {
  Write-Host "[2/3] 跳过 npm install (-SkipNpm)"
} elseif ((Test-Path -LiteralPath $nodeModules) -and (-not $Force)) {
  Write-Host "[2/3] node_modules 已存在，跳过 npm install（-Force 可强制重装）"
} elseif ($DryRun) {
  Write-Host "[2/3] (DryRun) 将在 $web 执行: npm install --no-audit --no-fund"
} else {
  Write-Host "[2/3] npm install（$web）..."
  Push-Location $web
  try {
    $env:Path = "$NodeDir;" + $env:Path
    & $npmCmd install --no-audit --no-fund 2>&1 | Select-Object -Last 6 | ForEach-Object { Write-Host "      $_" }
    if ($LASTEXITCODE -ne 0) { Write-Host "      [警告] npm install 退出码 $LASTEXITCODE" }
  } finally {
    Pop-Location
  }
}

# ---------- 3) MCP 配置 ----------
$entry = [ordered]@{
  command = $nodeExe
  args    = @($mcpServer)
  env     = [ordered]@{ POINT_EDIT_3D_BLENDER_PORT = "$Port" }
}
$snippetObj = [ordered]@{ mcpServers = [ordered]@{ 'point-edit-3d' = $entry } }
$snippet = $snippetObj | ConvertTo-Json -Depth 8

if ($DryRun) {
  Write-Host "[3/3] (DryRun) .trae\mcp.json 将写入/合并以下条目:"
  Write-Host $snippet
} elseif (-not $WriteMcp) {
  Write-Host "[3/3] 未指定 -WriteMcp，仅打印 .trae\mcp.json 片段（加 -WriteMcp 写入）:"
  Write-Host $snippet
} else {
  $dir = Split-Path -Parent $McpJson
  if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
  $doc = $null
  if (Test-Path -LiteralPath $McpJson) {
    $raw = Get-Content -LiteralPath $McpJson -Raw -Encoding UTF8
    if ($raw -and $raw.Trim().Length -gt 0) {
      try { $doc = $raw | ConvertFrom-Json } catch { throw "现有 $McpJson 不是合法 JSON，已中止，未改写" }
    }
  }
  if ($null -eq $doc) { $doc = New-Object psobject }
  if (-not ($doc.PSObject.Properties.Name -contains 'mcpServers')) {
    $doc | Add-Member -MemberType NoteProperty -Name mcpServers -Value (New-Object psobject)
  }
  $servers = $doc.mcpServers
  if ($servers.PSObject.Properties.Name -contains 'point-edit-3d') {
    $servers.'point-edit-3d' = [pscustomobject]$entry
  } else {
    $servers | Add-Member -MemberType NoteProperty -Name 'point-edit-3d' -Value ([pscustomobject]$entry)
  }
  ($doc | ConvertTo-Json -Depth 12) | Set-Content -LiteralPath $McpJson -Encoding UTF8
  Write-Host "[3/3] 已写入 $McpJson"
}

Write-Host "== 完成。下一步：GUI Blender 打开待修 .blend → 侧栏 Point Edit 3D 点 Start → 重开 Trae 会话后调 point_edit_3d_open；无 MCP 时用 pe3d_read_inbox.py 读批注。 =="
