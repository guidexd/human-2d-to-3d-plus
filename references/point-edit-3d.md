# 线 A · Point Edit 3D 批注闭环

把「用户指出 3D 成品上的问题位置」变成 **3D 坐标 + 物体 UID + 批注原文**，智能体据此精修，不再靠截图猜位置。

- 工具仓库：`H:\3d建模\tools\point-edit-3d`（MIT；Blender 桥基于 mcp-for-blender，MIT）
- 组成：Blender 插件（`plugins\point-edit-3d\blender\point_edit_3d.zip`，本机已测 v0.2.2 可在 Blender 5.1 注册）+ Three.js 预览（`web\dist`，已构建）+ Node MCP 服务（`web\mcp-server.mjs`）+ C4D 插件（本项目不用）。

## 1. 一次性配置

```powershell
# 先看会做什么（不写任何东西）
powershell -ExecutionPolicy Bypass -File "H:\3d建模\.trae\skills\human-2d-to-3d-plus\scripts\pe3d\setup_pe3d.ps1" -DryRun

# 实际执行：装 Blender 插件（写入用户 scripts 并启用）、web 目录 npm install、写 .trae\mcp.json
powershell -ExecutionPolicy Bypass -File "H:\3d建模\.trae\skills\human-2d-to-3d-plus\scripts\pe3d\setup_pe3d.ps1" -WriteMcp
```

- 默认路径：Blender `H:\blender\blender.exe`、Node `H:\3d建模\tools\node-v22.14.0-win-x64`、仓库 `H:\3d建模\tools\point-edit-3d`、MCP 配置 `H:\3d建模\.trae\mcp.json`（可用参数覆盖）。
- 插件依赖 Blender 自带 `requests`（本机 2.32.3，满足）。
- 已在本机验证：插件 `addon_utils.enable('point_edit_3d')` 成功；最终成品 `hyb2body_headQ_feet_hands_fix.blend`（1,364,452 顶点）走 `point_edit_3d_export_preview` 导出 **4.5s / 89,053,784 bytes**，带 `scene_uid` 与对象 UID。
- `.trae\mcp.json` 期望内容（脚本 `-WriteMcp` 自动生成）：

```json
{
  "mcpServers": {
    "point-edit-3d": {
      "command": "H:\\3d建模\\tools\\node-v22.14.0-win-x64\\node.exe",
      "args": ["H:\\3d建模\\tools\\point-edit-3d\\plugins\\point-edit-3d\\server.bundle.cjs"],
      "env": { "POINT_EDIT_3D_BLENDER_PORT": "9877" }
    }
  }
}
```

- **入口必须用 `plugins\point-edit-3d\server.bundle.cjs`**（官方 `.mcp.json` 即 `node ./server.bundle.cjs`，cwd=插件根）。仓库里的 `web\mcp-server.mjs` 是源码，在 `"type":"module"` 下直接跑会报 `ReferenceError: __dirname is not defined in ES module scope`，不要拿它当入口。
- 本机已执行过 `setup_pe3d.ps1 -WriteMcp`：插件已装入 Blender 并启用、`web\node_modules` 已装（188 包）、`.trae\mcp.json` 已写入上述条目。**需要重开 Trae 会话/重载 MCP** 后 `point_edit_3d_*` 工具才会出现。
- 服务端冒烟：`server.bundle.cjs` 能正常启动并等待 stdio（首次运行会创建 `%USERPROFILE%\.point-edit-3d\inbox` 与 `backups`）。

## 2. 启动与批注

1. **GUI Blender**（不能用 `-b`）打开待修 `.blend`，3D 视图侧栏 `Point Edit 3D` 面板点 Start（监听 `127.0.0.1:9877`；插件 `start()` 在后台模式会直接抛错）。
2. Trae 里调 MCP `point_edit_3d_open`（默认 `scene: "blender"`）→ 得到 `sessionId` 与本地链接 `http://127.0.0.1:<port>/?session=<id>`，把链接给用户。
3. 用户在网页里：`2` 点选 / `3` 框选 / `4` 三维框（`A` 移动、`D` 改尺寸、`Y` 确认选区）→ 选「询问」或「编辑」→ 写要求 → 保存提交。
   - 预览是导出那一刻的快照；改完模型要让用户重新打开预览再批注。
4. 回到对话，调 `point_edit_3d_read`（需 `sessionId`）或本地 `pe3d_read_inbox.py`。

## 3. 读取批注

**MCP 工具**（注册成功时）：

| 工具 | 用途 |
|---|---|
| `point_edit_3d_open` | 打开预览，返回 `sessionId` + 链接 |
| `point_edit_3d_read` | 读指定会话最新完整快照（空提交会覆盖旧提交） |
| `point_edit_3d_sessions` | 列出历史会话（上下文丢了先查它） |
| `point_edit_3d_verify` / `point_edit_3d_object_info` | 按 `sceneUid` + UID 核验物体身份/取包围盒 |
| `point_edit_3d_execute` | 对编辑批注执行 Blender Python（仅目标 UID 纳入范围；执行前自动存恢复副本） |

**无 MCP 时**（本机无 codex CLI 或未重载 MCP）：直接读磁盘快照——

```powershell
python "H:\3d建模\.trae\skills\human-2d-to-3d-plus\scripts\pe3d\pe3d_read_inbox.py"            # 最新一条
python "...\pe3d_read_inbox.py" --list                                                        # 列出会话
python "...\pe3d_read_inbox.py" --session <sessionId> --json                                  # 指定会话，机器可读
python "...\pe3d_read_inbox.py" --inbox "D:\some\inbox"                                       # 自定义 inbox 目录
```

快照位置：`%USERPROFILE%\.point-edit-3d\inbox\<序号>-<submissionId>.json`（`app="point-edit-3d"`，按文件名倒序最新在前）。脚本输出：批注原文、`intent`、目标（`objectId`/`name`/`role`/`point`/`samples`）、3D 框（`selectionVolumes`）、`sceneUid`、`submissionId`，**并已把坐标换算成 Blender 坐标**。

### 坐标换算

- 预览/批注坐标是 glTF **Y-up**：`P_gltf = (x_b, z_b, −y_b)`。
- 换算 Blender（Z-up，本流水线约定正面 −Y）：`x_b = x_g`，`y_b = −z_g`，`z_b = y_g`。
- 3D 框（轴对齐）：`min_b = (min.x, −max.z, min.y)`，`max_b = (max.x, −min.z, max.y)`。
- 本机成品例：颈部接缝平面 `z_b = 0.367`，喉前点应为 `y_b ≈ −0.023`、`x_b ≈ 0`；若换算后落在这里，就与 `neck_fix` 的带（`zb=0.367, cx=-0.00016, cy=0.03073`）对得上。

## 4. 批注 → 修复 → 复验（推荐流程）

1. 读快照：确认 `intent`（`question` 只分析，`edit` 才改）、原文范围、目标 UID、落点/3D 框。
2. 用换算后的 Blender 坐标定位：对 blend/glb 做局部统计（如 `dump_seam_rows.py`、`diag_normal_step.py` 那类带内检查），把批注区域对应到具体网格带/材质/图集位置。
3. 在**副本**上修（`blender -b --python ...` 或 MCP `point_edit_3d_execute`），保留原文件；按原技能验收门验证（硬光 10x/20x 亮度剖面、50×50、法线门等）。
4. 复验：同机位复拍修前/修后；涉及方案分歧时按线 B 出 `choice.html`。
5. 告知用户：修改范围（仅哪些顶点/loop/法线/贴图）、验收数据、改完请在 GUI Blender 重开预览确认。

## 5. 限制与坑

- **必须 GUI Blender**：桥接 `start()` 遇到 `bpy.app.background` 直接抛 `Open Blender normally to start the Point Edit 3D bridge`；headless 流程里只能用 `pe3d_read_inbox.py` 读历史批注，或在 GUI 里开着。
- **预览是快照**：导出后对场景的修改不会出现在旧页面；对象 UID 在重启/换文档后失效，`point_edit_3d_verify`/`execute` 会拒绝并报原因，不要绕开。
- **大模型**：89MB / 230 万三角面预览导出 4.5s，但浏览器端加载 + BVH 建树（three-mesh-bvh）在低配机可能慢/吃内存；卡顿就让用户只开必要对象或换小副本批注。
- **材质近似**：非标准节点会以视口色/近似 PBR 显示，材质/贴图问题仍以 Blender 渲染为准。
- **坐标精度**：Blender 路线落点来自射线命中，精度高；仍要做坐标换算，不能把 glTF 坐标直接当 Blender 世界坐标。
- **执行权限**：`execute` 以 Blender Python 全权限运行，不是沙箱；只改原文点名的对象，别顺手改共享材质/父级。
- **自动备份**：`~\.point-edit-3d\backups\before-*.blend`（每次执行前一份）；失败可能留部分修改，不会自动回滚，也不会保存原 `.blend`。
