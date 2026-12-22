# -*- coding: utf-8 -*-
"""读取 Point Edit 3D 的批注快照（默认 %USERPROFILE%\\.point-edit-3d\\inbox），
并把预览坐标（glTF Y-up）换算成 Blender 坐标（Z-up，正面 -Y）。

本脚本只读磁盘 JSON、只用标准库，不需要启动 Blender / MCP。

用法:
  python pe3d_read_inbox.py                 # 最新一条快照
  python pe3d_read_inbox.py --list          # 列出所有会话
  python pe3d_read_inbox.py --session <id>  # 指定会话
  python pe3d_read_inbox.py --json          # 机器可读输出（坐标已换算）
  python pe3d_read_inbox.py --inbox <dir>   # 自定义 inbox 目录
  python pe3d_read_inbox.py --raw           # 附带原始未换算坐标
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^\d+-[a-f0-9-]+\.json$")


def default_inbox():
    env = os.environ.get("POINT_EDIT_3D_DATA_DIR")
    if env:
        return Path(env)
    return Path.home() / ".point-edit-3d" / "inbox"


def g2b(p):
    """glTF Y-up (x, y, z) -> Blender Z-up (x, -z, y)。本流水线 P_gltf = (x_b, z_b, -y_b)。"""
    if not isinstance(p, (list, tuple)) or len(p) != 3:
        return None
    try:
        x, y, z = float(p[0]), float(p[1]), float(p[2])
    except (TypeError, ValueError):
        return None
    return [round(x, 5), round(-z, 5), round(y, 5)]


def box_g2b(v):
    if not isinstance(v, dict):
        return None
    a, b = v.get("min"), v.get("max")
    if not (isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == 3 and len(b) == 3):
        return None
    try:
        a = [float(x) for x in a]
        b = [float(x) for x in b]
    except (TypeError, ValueError):
        return None
    # 轴对齐盒：Blender min=(x_min, -z_max, y_min), max=(x_max, -z_min, y_max)
    return {
        "min": [round(a[0], 5), round(-b[2], 5), round(a[1], 5)],
        "max": [round(b[0], 5), round(-a[2], 5), round(b[1], 5)],
    }


def load_records(inbox):
    recs = []
    if not inbox.is_dir():
        return recs
    for name in sorted((p.name for p in inbox.iterdir() if NAME_RE.match(p.name)), reverse=True):
        try:
            r = json.loads((inbox / name).read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(r, dict) and r.get("app") == "point-edit-3d" and isinstance(r.get("annotations"), list):
            r["_file"] = name
            recs.append(r)
    return recs


def convert(rec):
    out = {
        "sessionId": rec.get("sessionId"),
        "submissionId": rec.get("submissionId"),
        "receivedAt": rec.get("receivedAt"),
        "source": (rec.get("source") or {}).get("kind"),
        "sceneUid": rec.get("sceneUid"),
        "identity": rec.get("identity"),
        "file": rec.get("_file"),
        "annotations": [],
    }
    for a in rec.get("annotations", []):
        na = {
            "id": a.get("id"),
            "number": a.get("number"),
            "intent": a.get("intent"),
            "text": a.get("text"),
            "scope": a.get("scope"),
            "targets": [],
            "selectionVolumes": [],
        }
        for t in a.get("targets", []) or []:
            nt = {
                "objectId": t.get("objectId"),
                "name": t.get("name"),
                "role": t.get("role"),
                "included": t.get("included"),
                "coverage": t.get("coverage"),
                "depth": t.get("depth"),
                "score": t.get("score"),
                "point_blender": g2b(t.get("point")),
                "point_gltf": t.get("point"),
            }
            if isinstance(t.get("samples"), list):
                pts = [g2b(s.get("point")) if isinstance(s, dict) else g2b(s) for s in t["samples"]]
                nt["samples_blender"] = [p for p in pts if p is not None][:16]
                nt["sample_count"] = len(t["samples"])
            na["targets"].append(nt)
        vols = a.get("selectionVolumes")
        if not isinstance(vols, list):
            vols = [a.get("selectionVolume")] if a.get("selectionVolume") else []
        for v in vols:
            if not isinstance(v, dict):
                continue
            raw_vol = v.get("volume") if isinstance(v.get("volume"), dict) else v
            b = box_g2b(raw_vol)
            if b:
                na["selectionVolumes"].append({
                    "id": v.get("id"),
                    "min_blender": b["min"],
                    "max_blender": b["max"],
                    "objectIds": v.get("objectIds"),
                })
        if a.get("references"):
            na["references"] = a["references"]
        out["annotations"].append(na)
    return out


def fmt_pt(p):
    return "(%.4f, %.4f, %.4f)" % tuple(p)


def print_record(c, raw=None):
    print("会话 %s | 提交 %s | 收到 %s | 来源 %s | sceneUid %s" % (
        c.get("sessionId"), c.get("submissionId"), c.get("receivedAt"), c.get("source"), c.get("sceneUid")))
    if not c["annotations"]:
        print("  （空提交：最新快照没有批注）")
        return
    for i, a in enumerate(c["annotations"], 1):
        print("-" * 60)
        print("批注 #%s  [%s]  id=%s" % (a.get("number") or i, a.get("intent"), a.get("id")))
        print("  原文: %s" % (a.get("text") or "").replace("\n", "\n        "))
        for t in a["targets"]:
            line = "  目标: role=%s name=%s objectId=%s" % (t.get("role"), t.get("name"), t.get("objectId"))
            if t.get("included") is False:
                line += " (未纳入)"
            print(line)
            if t.get("point_blender"):
                gp = t.get("point_gltf")
                gtxt = fmt_pt(gp) if isinstance(gp, (list, tuple)) and len(gp) == 3 else "-"
                print("        落点 Blender%s  [glTF %s]" % (fmt_pt(t["point_blender"]), gtxt))
            if t.get("samples_blender"):
                for s in t["samples_blender"][:8]:
                    print("        落点样本 Blender%s" % fmt_pt(s))
                if t.get("sample_count", 0) > 8:
                    print("        … 共 %d 个样本" % t["sample_count"])
        for v in a["selectionVolumes"]:
            print("  3D框: min Blender%s  max Blender%s  objects=%s" % (
                fmt_pt(v["min_blender"]), fmt_pt(v["max_blender"]), v.get("objectIds")))
        if a.get("references"):
            print("  引用: %s" % json.dumps(a["references"], ensure_ascii=False))
    print("-" * 60)


def main():
    ap = argparse.ArgumentParser(description="读取 Point Edit 3D 批注快照并换算坐标")
    ap.add_argument("--inbox", default=str(default_inbox()))
    ap.add_argument("--session")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--raw", action="store_true")
    args = ap.parse_args()
    inbox = Path(args.inbox)
    recs = load_records(inbox)
    if args.list:
        seen = set()
        rows = []
        for r in recs:
            sid = r.get("sessionId")
            if sid in seen:
                continue
            seen.add(sid)
            rows.append({
                "sessionId": sid,
                "receivedAt": r.get("receivedAt"),
                "annotations": len(r.get("annotations", [])),
                "source": (r.get("source") or {}).get("kind"),
                "sceneUid": r.get("sceneUid"),
            })
        if args.json:
            print(json.dumps({"inbox": str(inbox), "sessions": rows}, ensure_ascii=False, indent=2))
        else:
            print("inbox: %s" % inbox)
            for x in rows:
                print("  %s | %s | %d 条批注 | %s | sceneUid %s" % (
                    x["sessionId"], x["receivedAt"], x["annotations"], x["source"], x["sceneUid"]))
        return 0
    if not recs:
        print("没有找到批注快照（inbox: %s）。先在 GUI Blender 里打开预览并让用户提交批注。" % inbox)
        return 1
    rec = None
    if args.session:
        for r in recs:
            if r.get("sessionId") == args.session:
                rec = r
                break
        if rec is None:
            print("找不到会话 %s（--list 查看可用会话）" % args.session)
            return 1
    else:
        rec = recs[0]
    c = convert(rec)
    if args.json:
        out = dict(c)
        if args.raw:
            out["raw"] = {k: v for k, v in rec.items() if k != "_file"}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print("inbox: %s  文件: %s" % (inbox, rec.get("_file")))
    if args.raw:
        print("原始快照:", json.dumps({k: v for k, v in rec.items() if k != "_file"}, ensure_ascii=False)[:4000])
    print_record(c)
    print("提示: 坐标已从 glTF Y-up 换算为 Blender Z-up（x_b=x, y_b=-z, z_b=y）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
