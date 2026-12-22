# 线 B · Tressform 借用清单

来源：`H:\3d建模\tools\tressform`（Blender 头发 Agent Skill v0.2：风格化连续薄面头发——开放单层四边面 + 未应用细分，A–G 流程）。本技能**只借工具与取证方法**，不把原技能 HairDeck/Trellis2 发丝链路换掉。

## 1. 看图选择 A/B 页（`scripts\qc\compare_options.py`）

零依赖（Python 3.9+ 标准库），把两张图/两条候选路径做成一个可同步放大、可开关路径的本地 HTML 对比页。适用于：
- 修前 / 修后（例如颈部接纹修复前后 10x 硬光图）；
- 方案 A / 方案 B（例如两种法线/几何修法）；
- 低模头发分束/路径的两种解释（配合 §4）。

`choice.json`（图片路径相对 JSON 所在目录；`focus` = `[x, y, 放大倍数]`，坐标按图宽/高归一化，左上 `[0,0]`）：

```json
{
  "question": "喉部接纹用哪种修法？",
  "a": {"title": "只修法线（推荐）", "effect": "几何/UV 完全不变，只改带内法线", "image": "before_after/hl_orig.png"},
  "b": {"title": "重做颈部剖面", "effect": "改动几何，需重跑全部验收", "image": "before_after/hl_profile.png"}
}
```

带原图 + 候选路径（读图阶段）：

```json
{
  "question": "耳旁的短发要绕到耳后，还是垂在耳前？",
  "reference": "source.png",
  "focus": [0.69, 0.5, 2.5],
  "a": {"title": "向后绕", "effect": "露出耳缘", "paths": [[[0.65,0.38],[0.72,0.46],[0.75,0.59]]]},
  "b": {"title": "垂在前面", "effect": "盖住部分耳缘", "paths": [[[0.65,0.38],[0.66,0.5],[0.64,0.63]]]}
}
```

```powershell
python "H:\3d建模\.trae\skills\human-2d-to-3d-plus\scripts\qc\compare_options.py" choice.json --out choice.html
```

规则：一次只比较一个有影响的差异；A/B 对应关系在页面、文字、提问选项里保持一致；先自己打开核对再发给用户；用户答复后记入任务记录，并在原角度与邻角复验。能用对话内并排图解决时不必开页面。

## 2. 剪影 / 亮带 / 分色正交取证 + 同机位复拍（`scripts\qc\tress_views.ps1`）

包装 `tools\tressform\scripts\render_views.py`：在独立场景对当前帧求值网格做 Workbench 正交渲染，输出 PNG + `manifest.json`（记录取景，可 `--frame-from` 复拍）。

```powershell
$v = "H:\3d建模\.trae\skills\human-2d-to-3d-plus\scripts\qc\tress_views.ps1"
# 灰模（看形体）/ 剪影（看轮廓缺口毛刺）/ 亮带（看高光连续性）/ 分色（按部件着色）
powershell -File $v -Blend model.blend -Collection "Hair" -Style silhouette -Out ".\qc\sil_a"
powershell -File $v -Blend model.blend -Collection "Hair" -Style gloss      -Out ".\qc\gloss_a"
# 同机位复拍（复用上一轮 manifest.json，保证前后同视角同画幅）
powershell -File $v -Blend model_fix.blend -Collection "Hair" -Style gloss -FrameFrom ".\qc\gloss_a\manifest.json" -Out ".\qc\gloss_b"
# 局部放大 / 指定视角 / 只渲某几件 / 加头模试戴
powershell -File $v -Blend model.blend -Collection "Hair" -Style clay -Views front oblique right -Center 0,0,0.367 -Scale 0.10 -Size 1024 -Out ".\qc\clay_neck"
powershell -File $v -Blend model.blend -Collection "Hair" -Style clay -Guide "Head" -Out ".\qc\fit"
```

- 视角默认：front/left/right/back/oblique/rear/top；观察者在世界 −Y、向上 +Z。朝向不同先用 `-Front x y z -Up x y z`（方向从模型指向观察者）；自定义角度写 `偏航:俯仰`（向观察者右侧偏为正，如 `330:8` 即 −30°）。
- 局部放大先设 `-Center` `-Scale`（画幅宽度，米）`-Size`（像素）；同一组对照必须相同取景参数（或 `-FrameFrom`）。
- 和原技能的分工：`render_glb.py`（clay/flat 真实材质）、`render_hardlight.py`（硬光亮度剖面）、`qc_zoom_50x50.py`（平光/`--lit` 50×50）照旧跑；本工具补**剪影、亮带、分色、正交 7 视角、manifest 同机位复拍**。
- 核对 `manifest.json` 的 `objects` / `omitted` / `guide`，确认目标对象都在检查范围（隐藏对象默认不渲，需要时加 `-IncludeHidden`）。
- **对象必须在具名 Collection 里**：`--collection` 查的是 `bpy.data.collections`，根上的 "Scene Collection" 不算（实测传 `-Collection "Scene Collection"` 会报 `Missing collection`）。对象散在根上时先在副本里建一个集合并 link 进去再渲。

## 3. 头发几何检查（`scripts\qc\tress_inspect.ps1`）

包装 `tools\tressform\scripts\inspect_hair.py`（只读、后台、不保存 blend）：

```powershell
$i = "H:\3d建模\.trae\skills\human-2d-to-3d-plus\scripts\qc\tress_inspect.ps1"
powershell -File $i -Blend hair.blend -Inventory -Report ".\qc\inventory.json"
powershell -File $i -Blend hair.blend -Collection "Hair" -Pairs -Modes cage viewport render-levels -Report ".\qc\geom.json"
powershell -File $i -Blend hair.blend -Collection "Hair" -SectionsSvg ".\qc\cuts.svg" -Normal 0 0 1 -Fractions 0.4 0.55 0.7 -Report ".\qc\fit.json"
```

- 适用对象：**低模四边面控制网格**（几千面级）；报告给出对象/集合清单、成对穿插、截面 SVG、各细分级别表现。
- 百万三角面的发丝 GLB 也能跑但 BVH 慢、结论噪声大，只作参考，不替代原技能的发丝质检。

## 4. 什么时候走 Tressform 低模头发路线

**适合**：交付要求干净四边面、可编辑、可绑骨、可加细分/LOD 的风格化动画头发；想要几千面而不是百万面发丝；能接受智能体按图手工建模的多轮迭代（单视图参考最稳，多视图一致性作者仍在改进）。

**不适合**：要自动、忠实还原立绘每一缕发丝与贴图的交付（继续用原技能 HairDeck → Trellis2 → 发丝 ribbon）；写实毛发梳理（Particle Hair / Curves Grooming）。

走法：直接读 `H:\3d建模\tools\tressform\SKILL.md` 与 `references\*.md`，按 A（读图分束）→ B（发量与主发流）→ C（主体宽面）→ D（内部塑形与搭接分叉）→ E（技术复验）→ F（艺术验收）→ G（材质与交付）执行；建模脚本在 `tools\tressform\scripts\`（`surface.py` / `deform_surface.py` / `measure_flow.py` / `study_layers.py` / `inspect_repetition.py` 等），本机 Blender 5.1 已冒烟通过（`render_views.py --help`、`inspect_hair.py --help` 正常）。

关键约束（摘自其 SKILL）：开放单层四边面、视觉零厚度、保留未应用细分；随灰模主动改分束（初稿可改）；关键造型歧义先按 §1 看图选择；不保存/不覆盖用户原工程，取证在临时目录。

## 5. 许可

- `compare_options.py` 与 tressform `scripts\*`：**GPL-3.0-or-later**（保留 SPDX 头；全文见 `tools\tressform\scripts\COPYING`）。
- tressform 的 Skill 材料（`SKILL.md`、`references/`、`assets/`、`docs/`）：个人/工作室可免费用于学习、创作、接单与商业作品；出售、捆绑或托管服务需书面授权。
- `point-edit-3d`：MIT（见 `tools\point-edit-3d\LICENSE` 与第三方许可目录）。
