# SPDX-License-Identifier: GPL-3.0-or-later
# See COPYING in this directory. Distributed without warranty.
"""Make a local A/B decision page from stills or proposed paths. Standard library only."""
import argparse
import base64
from html import escape
import json
import math
from pathlib import Path
import sys


def caption(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing text for {key}")
    return escape(value.strip())


def coordinate(value, low=0, high=1):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Expected a finite number in [{low}, {high}]")
    return float(value)


def image_uri(path):
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        kind = "png"
    elif data.startswith(b"\xff\xd8\xff"):
        kind = "jpeg"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        kind = "webp"
    else:
        raise ValueError(f"Use a PNG, JPEG or WebP still: {path.name}")
    return f'data:image/{kind};base64,' + base64.b64encode(data).decode("ascii")


def routes(paths):
    if not isinstance(paths, list):
        raise ValueError("paths must be an array of polylines")
    curves = []
    for path in paths:
        if not isinstance(path, list) or len(path) < 2:
            raise ValueError("Each route needs at least two [x,y] pairs")
        points = []
        for pair in path:
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError("Each point must be an [x,y] pair")
            x, y = (coordinate(n) * 1000 for n in pair)
            points.append(f"{x:.3f},{y:.3f}")
        if len(set(points)) < 2:
            raise ValueError("A route must have length")
        pts = " ".join(points)
        curves.append(f'<polyline class="halo" points="{pts}"/><polyline points="{pts}"/>')
    if not curves:
        return ""
    return '<svg viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-hidden="true">' + "".join(curves) + "</svg>"


def page(spec, folder):
    if not isinstance(spec, dict):
        raise ValueError("Expected a JSON object")
    question = caption(spec, "question")
    reference = spec.get("reference")
    pictures = {}
    cards = []
    have_routes = False
    choices = []
    for key, label in (("reference", "参考"), ("a", "A"), ("b", "B")):
        if key == "reference":
            if reference is None:
                continue
            obj = {"image": reference, "title": "原图", "effect": "先看原图，再对照两种走向。"}
        else:
            obj = spec.get(key)
            if not isinstance(obj, dict):
                raise ValueError(f"Missing option {key}")
        title, effect = caption(obj, "title"), caption(obj, "effect")
        filename = obj.get("image", reference)
        if not isinstance(filename, str) or not filename.strip():
            raise ValueError(f"Missing image for {key}")
        file = (folder / filename).resolve(strict=True)
        if file not in pictures:
            pictures[file] = image_uri(file)
        overlay = routes(obj.get("paths", []))
        have_routes |= bool(overlay)
        if key != "reference":
            if reference and file == (folder / reference).resolve() and not overlay:
                raise ValueError("A proposed reading of the original needs paths")
            choices.append((file, overlay))
        cards.append(f"""<article><h2><b>{label}</b>{title}</h2>
<div class="window"><div class="stack"><img src="{pictures[file]}" alt="{label} · {title}">{overlay}</div></div>
<p>{effect}</p></article>""")
    (first, first_overlay), (second, second_overlay) = choices
    if first_overlay == second_overlay and pictures[first] == pictures[second]:
        raise ValueError("Supply two visually distinct alternatives")
    focus = spec.get("focus", [0.5, 0.5, 2])
    if not isinstance(focus, list) or len(focus) != 3:
        raise ValueError("focus must be [x,y,zoom]")
    x, y, zoom = coordinate(focus[0]), coordinate(focus[1]), coordinate(focus[2], 1.1, 6)
    # Keep the view inside the image when the point of interest is near its edge.
    def offset(c):
        return 100 * max(1 - zoom, min(0, 0.5 - zoom * c))
    transformation = f"translate({offset(x):.5f}%,{offset(y):.5f}%) scale({zoom})"
    marks = ('<input type="checkbox" id="routes" checked><label for="routes"> 显示虚线推测路径</label>'
             if have_routes else "")
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>{question}</title><style>{CSS}
#detail:checked ~ section .stack {{transform:{transformation}}}
section {{grid-template-columns:repeat({len(cards)},minmax(0,1fr))}}
@media(max-width:740px){{section{{grid-template-columns:1fr}}}}
</style><main><header>TRESSFORM　/　造型对照</header><h1>{question}</h1>
<input type="checkbox" id="detail"><label for="detail"> 同步放大局部</label> {marks}
<section>{''.join(cards)}</section>
<footer>请回到对话中回答 A、B，或描述你想保留的部分。这里的开关只用于看图。</footer>
</main></html>"""


CSS = """
*{box-sizing:border-box}body{margin:0;background:#f4f4f8;color:#242441;font:16px/1.6 system-ui,sans-serif}
main{max-width:1500px;margin:auto;padding:3vw}header{letter-spacing:.125em;font-size:13px;color:#585789;font-weight:bold}
h1{font-size:clamp(20px,2.5vw,32px);margin:6px 0 14px}input{accent-color:#493a98;cursor:pointer}
label{font-size:15px;cursor:pointer;margin-right:16px}section{display:grid;gap:16px;margin:20px 0}
article{overflow:hidden;background:white;border-radius:14px;border:1px solid #d9daea}
h2{font-size:18px;margin:14px 16px}b{padding:3px 9px;background:#e7e8ee;border-radius:6px;margin-right:10px}
article:nth-last-child(2) b{background:#d1f3ef;color:#125654}article:last-child b{background:#e9e1ff;color:#553495}
p{margin:14px 18px}footer{color:#565976;font-size:14px}.window{overflow:hidden;background:#f8f8fa}
.stack{position:relative;transform-origin:0 0}img{display:block;width:100%;height:auto}
svg{position:absolute;top:0;left:0;width:100%;height:100%;pointer-events:none}
polyline{fill:none;stroke:#b8271d;stroke-width:2;stroke-dasharray:6 5;stroke-linecap:round;vector-effect:non-scaling-stroke}
.halo{stroke:white;stroke-width:4;opacity:.9}
#routes:not(:checked) ~ section svg{display:none}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    try:
        if args.out.suffix.lower() != ".html":
            raise ValueError("Use a new .html output file")
        data = json.loads(args.spec.read_text(encoding="utf-8-sig"))
        html = page(data, args.spec.resolve().parent)
        output_path = str(args.out.resolve())
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(html)
    except (ValueError, OSError, OverflowError) as error:
        parser.error(str(error))

    # A legacy output pipe may not support the path. Leave Blender's stdout settings intact.
    try:
        print(output_path)
    except UnicodeEncodeError:
        print(output_path.encode("ascii", "backslashreplace").decode("ascii"))


if __name__ == "__main__":
    main()
