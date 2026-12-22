---
name: human-2d-to-3d-plus
description: human-2d-to-3d 的增强分支（原技能一字不改）：在原 S1–S5「2D 立绘 → 3D 人体」流水线上叠加两件工具——① Point Edit 3D 3D 批注闭环（用户在网页 3D 预览里点选/框选/3D 框标出问题并写字，智能体读快照拿物体 UID 与 3D 坐标后再精修）② Tressform 借用（A/B 看图选择页、剪影/亮带/分色正交取证与同机位复拍、低模可编辑四边面头发路线）。用于「在已有 3D 成品上按用户标出的位置修缺陷」「给用户看 A/B 方案」「需要剪影/亮带/正交多视图证据」「要做干净可绑骨的低模头发」。
---

# human-2d-to-3d-plus · 2D 立绘转 3D 人体（增强分支）

本技能是 `human-2d-to-3d` 的**叠加层**，不是替代品：

- 原技能 `H:\3d建模\.trae\skills\human-2d-to-3d`（S1 头、S2 身体、S3 头身焊、S4 脚、S5 手、各阶段验收门、脚本 `scripts\*`）**照旧全部适用**，命令、参数、验收门一律以原技能为准，不要复制修改它。
- 本技能只加两块新能力，各自独立、按需触发：
  - **线 A · Point Edit 3D**：把「用户在 3D 上指哪修哪」变成精确坐标 + 物体 UID，替代"看截图猜位置"。
  - **线 B · Tressform 借用**：A/B 看图选择页、剪影/亮带/分色正交渲染与同机位复拍、低模可编辑头发（四边面控制网格）路线。

## 选择入口

| 场景 | 走哪条 | 读哪里 |
|---|---|---|
| 成品上还有缺陷（接纹、色带、破洞、穿插），用户想直接在模型上指出位置 | 线 A | [references/point-edit-3d.md](references/point-edit-3d.md) |
| 有两个候选修法/造型，想让用户拍板 | 线 B | [references/tressform-borrow.md](references/tressform-borrow.md) §1 |
| 需要剪影/亮带/分色/正交多视图，或同机位前后复拍 | 线 B | [references/tressform-borrow.md](references/tressform-borrow.md) §2 |
| 头发要交付低模、可编辑、可绑骨的四边面版本 | 线 B | [references/tressform-borrow.md](references/tressform-borrow.md) §4（再读 `tools\tressform\SKILL.md`） |
| 全新 2D → 3D 建模 / 原技能已有流程 | 原技能 | `human-2d-to-3d\SKILL.md` |

## 线 A · Point Edit 3D 批注闭环（4 步）

依赖已克隆在本机：`H:\3d建模\tools\point-edit-3d`（Blender 插件 v0.2.2 + Three.js 预览 + Node MCP 服务，需 GUI Blender）。

1. **一次性配置**：`scripts\pe3d\setup_pe3d.ps1`（装 Blender 插件、`npm install` web 依赖、生成 `.trae\mcp.json` 条目；`-DryRun` 先看会做什么，`-WriteMcp` 才写 MCP 配置）。**本机已配置完成**：插件已装入 Blender 5.1 并启用、`web\node_modules` 已装、`.trae\mcp.json` 已写入 `server.bundle.cjs` 入口（重开 Trae 会话后出现 `point_edit_3d_*` 工具）；实测最终成品 blend 预览导出 4.5s / 89MB。
2. **开批注**：用 **GUI**（非 `-b`）Blender 打开待修 `.blend` → 3D 视图侧栏 `Point Edit 3D` 面板 Start → 在 Trae 调 MCP 工具 `point_edit_3d_open`（`scene: "blender"`）→ 把返回的 `http://127.0.0.1:<port>/?session=<id>` 链接给用户。用户点选/框选/3D 框 + 写「询问」或「编辑」批注并提交。
   - 没有 MCP 工具时（本机无 codex CLI / MCP 未注册）：同一台机器上插件已把批注存进 `~\.point-edit-3d\inbox`，用 `scripts\pe3d\pe3d_read_inbox.py` 直接读最新快照（自动把 glTF Y-up 坐标换算成 Blender 坐标），见 reference。
3. **读批注**：MCP `point_edit_3d_read`（或 `pe3d_read_inbox.py`）。快照里拿到：批注原文、`intent`（question/edit）、目标物体 `objectId`、落点 `point`/`samples`、3D 框 `selectionVolumes`、`sceneUid`、`submissionId`。**只按原文范围修**，落点只是位置证据，不是整件授权。
4. **修复并复验**：按原技能的门（硬光 10x/20x 剖面、50×50、法线门等）修；改完在 GUI Blender 里重开预览让用户复看。MCP `point_edit_3d_execute` 会在执行前自动建 `~\.point-edit-3d\backups\before-*.blend` 恢复副本且不保存原文件；本机流水线也可以照旧用 headless `blender -b --python ...` 改副本，再让用户重开预览。

## 线 B · Tressform 借用（不整套接管头发流程）

- **§1 看图选择 A/B 页**：`scripts\qc\compare_options.py`（自 tressform 复制的零依赖脚本，GPL-3.0-or-later）。写 `choice.json`（`question` / `a`,`b` 各带 `title` `effect` + `image` 或 `paths` / 可选 `reference` `focus`）→ `python compare_options.py choice.json --out choice.html` → 打开核对再发给用户。适合「修前/修后」「方案 A/方案 B」。
- **§2 剪影 / 亮带 / 分色正交取证 + 同机位复拍**：`scripts\qc\tress_views.ps1` 包装 `tools\tressform\scripts\render_views.py`（Workbench，`clay|gloss|silhouette|parts`，默认 7 视角，`manifest.json` 记录取景；`-FrameFrom <上一轮 manifest.json>` 保证前后同机位同画幅）。和原技能 `render_glb.py` / `render_hardlight.py` / `qc_zoom_50x50.py` 互补：原技能看材质/亮度剖面/50×50，这个看轮廓剪影、高光亮带、部件分色。
- **§3 头发几何检查**：`scripts\qc\tress_inspect.ps1` 包装 `inspect_hair.py`（对象清单、`--pairs` 穿插、`--sections-svg` 截面、`--modes cage|viewport|render-levels`）。面向**低模四边面控制网格**；百万三角面的发丝 GLB 慎用（BVH 慢，结论需人工复核）。
- **§4 低模可编辑头发路线**：当交付要求「干净四边面、可编辑、可绑骨、可加细分」时，直接按 `H:\3d建模\tools\tressform\SKILL.md` 的 A–G 流程走（读图分束 → 粗形 → 宽面 → 分叉 → 复验 → 艺术验收 → 交付），它是手工建模方法论，**不替代**原技能 HairDeck/Trellis2 发丝链路的自动还原；细节与许可见 reference。

## 新增验收门（叠加在原技能门上，不放松任何原有门）

| 门 | 做法 | 通过线 |
|---|---|---|
| 批注点复验 | 按批注落点/3D 框换算出的 Blender 坐标，用原技能渲染脚本同机位复拍修前/修后 | 批注区域缺陷消失，且邻域无新增接纹/暗带 |
| A/B 选择 | 方案有实质歧义时先出 `choice.html`（或对话内并排图）再动手 | 用户选定后再执行；A/B 对应关系全链路一致 |
| 剪影/亮带 | 涉及轮廓、发片、亮带问题加跑 `tress_views.ps1`（`silhouette` / `gloss`） | 轮廓无缺口/毛刺，亮带连续无折断 |

## 常见坑

1. **Point Edit 3D 的 Blender 桥接拒绝 `-b` 后台模式**（`Open Blender normally to start ...`）——必须开 GUI Blender；批注页是导出那一刻的快照，改完要重开预览再批注。
2. **批注坐标是 glTF Y-up**（`P_gltf=(x, z_b, -y_b)`），换算 Blender：`x_b=x, y_b=-z, z_b=y`；`pe3d_read_inbox.py` 已自动换算并标注。
3. **89MB / 230 万面的模型**预览导出本身很快（实测 4.5s），但浏览器加载与 BVH 建树是否流畅需实测；预览材质是 glTF PBR 近似，材质问题仍以 Blender 渲染为准。
4. **批注不是执行沙箱**，`point_edit_3d_execute` 的 UID 校验只保证目标没认错；改完不自动保存原 `.blend`，要保存需用户明确授权。
5. **tressform 的 `inspect_hair.py` / `render_views.py` 按集合（Collection）取对象**——blend 里对象不在集合/命名不匹配时先 `--inventory` 或 `--include-hidden` 核对清单。
6. **许可**：`compare_options.py` 与 tressform `scripts\*` 是 GPL-3.0-or-later（保留文件头与 COPYING）；tressform 的 Skill 材料（references/assets/docs）可自用，捆绑/转售需授权；`point-edit-3d` 为 MIT（Blender 桥基于 mcp-for-blender，MIT）。

## 目录

```
human-2d-to-3d-plus/
├── SKILL.md
├── references/
│   ├── point-edit-3d.md        # 线 A：安装/启动/MCP 工具/坐标/流程/限制
│   └── tressform-borrow.md     # 线 B：借用清单、命令模板、低模路线、许可
└── scripts/
    ├── pe3d/
    │   ├── setup_pe3d.ps1      # 一次性配置（插件 + npm + mcp.json 片段）
    │   └── pe3d_read_inbox.py  # 无 MCP 时读 ~/.point-edit-3d/inbox 最新快照
    └── qc/
        ├── compare_options.py  # 看图选择 A/B 页（GPL-3.0-or-later）
        ├── tress_views.ps1     # render_views.py 包装：剪影/亮带/分色/同机位复拍
        └── tress_inspect.ps1   # inspect_hair.py 包装：清单/穿插/截面
```
