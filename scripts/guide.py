"""Generate an offline, photo-backed breadboard assembly guide."""

import argparse, base64, hashlib, io, json, math, re
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parents[1] / "assets"
COLORS = dict(
    VCC="#db333f",
    GND="#254563",
    CLK="#a82cb4",
    RST="#ed8200",
    BCD="#087ebd",
    SEG="#008975",
    RES="#8b551d",
    LOG="#5c49c6",
    OUT="#ce326a",
)


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def load(path):
    obj = json.loads(path.read_text(encoding="utf8"))

    # Template text is also used in SVG and HTML labels.
    def check(v):
        if isinstance(v, str):
            require(not re.search(r"[<>]|@@|__proto__", v), f"标签含保留字符 {v}")
        elif isinstance(v, list):
            for item in v:
                check(item)
        elif isinstance(v, dict):
            for k, item in v.items():
                check(k)
                check(item)
        else:
            require(isinstance(v, (int, float)) and math.isfinite(v), "非法数值")

    check(obj)
    return obj


def board(path):
    b = load(path)
    b.setdefault("notes", "")
    img = ImageOps.exif_transpose(Image.open(path.parent / b["photo"])).convert("RGB")
    scale = 34.5 / b["pitch"]
    require(0 < scale and max(img.size) * scale <= 16000, "检查 pitch")
    img = img.resize(tuple(round(v * scale) for v in img.size))
    holes = b.setdefault("holes", {})
    groups = b.setdefault("groups", {})
    for prefix, first, last, start, end, missing, group in b.get("runs", []):
        for i in range(first, last + 1):
            if i in missing:
                continue
            h = prefix + str(i)
            require(h not in holes, "重复定义 " + h)
            holes[h] = [
                a + (z - a) * (i - first) / max(1, last - first)
                for a, z in zip(start, end)
            ]
            groups.setdefault(group.replace("{i}", str(i)), []).append(h)
    holes.update(b.get("corrections", {}))

    def norm(p):
        x, y = p
        require(
            0 <= x < img.width / scale and 0 <= y < img.height / scale, f"坐标越界 {p}"
        )
        return [round(x * scale, 2), round(y * scale, 2)]

    holes = {h: norm(pt) for h, pt in holes.items()}
    lookup = {}
    for g, names in groups.items():
        for h in names:
            require(h in holes and h not in lookup, "铜条重复或未知孔 " + h)
            lookup[h] = g
    require(lookup.keys() == holes.keys() and holes, "必须为每个孔指定铜条")
    require(len(set(map(tuple, holes.values()))) == len(holes), "不同孔的坐标重合")
    b.update(
        holes=holes,
        lookup=lookup,
        width=img.width,
        height=img.height,
        scale=scale,
        labels={k: norm(v) for k, v in b.get("labels", {}).items()},
    )
    return b, img


def preview(b, img, target):
    im = Image.blend(img, Image.new("RGB", img.size, "white"), 0.33)
    draw = ImageDraw.Draw(im, "RGBA")
    font = ImageFont.load_default(size=17)
    for i, (name, hs) in enumerate(sorted(b["groups"].items())):
        pts = [b["holes"][h] for h in hs]
        color = ["#00796b", "#275cb5", "#aa5832", "#7941a1"][i % 4]
        if len(pts) > 1:
            draw.line(pts, color + "99", 7)
        for x, y in pts:
            draw.ellipse(
                (x - 6, y - 6, x + 6, y + 6), fill=color, outline="white", width=2
            )
    for label, pt in b["labels"].items():
        draw.text(pt, label, "#13293b", font=font, anchor="mm")
    if b.get("defaultGrid"):
        for n in "1234":
            for c in "RJIHGFEDCBAL":
                x, y = b["holes"][n + c + "1"]
                draw.text((x - 55, y), n + c, "#152e42", font=font, anchor="mm")
            for r in range(1, 60):
                x, y = b["holes"][n + "J" + str(r)]
                draw.text((x, y - 105), str(r), "#13293b", font=font, anchor="mm")
    im.save(target)


def compile_plan(b, s):
    holes = b["holes"]
    group = b["lookup"]
    owners = {}
    parent = {g: g for g in b["groups"]}
    pins = {}
    parts = []
    taps = []
    wires = []

    def root(h):
        g = group[h]
        while parent[g] != g:
            g = parent[g]
        return g

    def take(h, name):
        require(h in holes, "无此孔 " + h)
        require(h not in owners, f"{h} 重复占孔 {owners.get(h)} / {name}")
        owners[h] = name

    for p in s.get("parts", []):
        name, typ, role, hs = p[:4]
        require(
            len(hs) >= 2 and not any(v["name"] == name for v in parts),
            "器件名或脚数错误",
        )
        for i, h in enumerate(hs, 1):
            pin = f"{name}.{i}"
            take(h, pin)
            pins[pin] = h
        parts.append(
            dict(
                name=name,
                typ=typ,
                role=role,
                holes=hs,
                pts=[holes[h] for h in hs],
                generic=len(p) > 4 or len(hs) % 2 or len(hs) < 8,
            )
        )
    for role, (h, net) in s.get("taps", {}).items():
        require(
            net in COLORS
            and role not in pins
            and all(p["name"] != role for p in parts),
            "端口定义错误 " + role,
        )
        take(h, role)
        pins[role] = h
        taps.append(dict(h=h, role=role, net=net))

    def add(stage, a, z, kind, label, via=None):
        require(
            kind in COLORS and 1 <= stage <= len(s["stages"]), f"检查步骤或类别 {label}"
        )
        take(a, label)
        take(z, label)
        start, end = holes[a], holes[z]
        path = [start]
        if kind != "RES":
            require(root(a) != root(z), f"重复跳线 {a} {z}")
            parent[root(a)] = root(z)
            if via is None and min(abs(start[i] - end[i]) for i in (0, 1)) > 10:
                path.append([start[0], end[1]])
            elif via:
                path.extend([[x * b["scale"], y * b["scale"]] for x, y in via])
        path.append(end)
        length = round(
            sum(math.dist(u, v) for u, v in zip(path, path[1:])) * 2.54 / 34.5
        )
        ends = [
            " / ".join(n for n, h in pins.items() if group[h] == group[k])
            for k in (a, z)
        ]
        wires.append(
            dict(
                stage=stage,
                a=a,
                b=z,
                kind=kind,
                label=label,
                res=label if kind == "RES" else "",
                path=path,
                length=length,
                ends=ends,
            )
        )

    for row in s["wires"]:
        add(*row)
    # Optional automatic jumpers use only unoccupied holes on the specified copper strips.
    for net, (stage, kind) in s.get("auto", {}).items():
        require(kind != "RES", "自动连线仅用于跳线")
        terminals = [pins.get(node, node) for node in s["nets"][net]]
        require(all(h in holes for h in terminals), "未知端子 " + net)
        while len({root(h) for h in terminals}) > 1:
            free = [
                h
                for g in sorted({group[k] for k in terminals})
                for h in b["groups"][g]
                if h not in owners
            ]
            choices = []
            for i, a in enumerate(free):
                for z in free[i + 1 :]:
                    if root(a) == root(z):
                        continue
                    x, y = holes[a]
                    u, v = holes[z]
                    options = (
                        [[]]
                        if min(abs(x - u), abs(y - v)) < 10
                        else [[[x, v]], [[u, y]]]
                    )
                    for bends in options:
                        path = [holes[a], *bends, holes[z]]
                        cost = abs(x - u) + abs(y - v) + 35 * len(bends)
                        for start, end in zip(path, path[1:]):
                            for part in parts:
                                px, py = zip(*part["pts"])
                                if (
                                    min(start[0], end[0]) <= max(px) + 12
                                    and max(start[0], end[0]) >= min(px) - 12
                                    and min(start[1], end[1]) <= max(py) + 12
                                    and max(start[1], end[1]) >= min(py) - 12
                                ):
                                    cost += 5000
                        choices.append((cost, a, z, bends))
            require(choices, "铜条没有空孔，请调整器件位置 " + net)
            cost, a, z, bends = min(choices)
            if cost >= 5000:
                print("检查走线是否跨越器件，请手动指定折点", net, a, z)
            add(
                stage,
                a,
                z,
                kind,
                net,
                [[x / b["scale"], y / b["scale"]] for x, y in bends],
            )
    for w in wires:
        if w["res"]:
            require(root(w["a"]) != root(w["b"]), "电阻被短接 " + w["a"])
    expected = {}
    for name, nodes in s.get("nets", {}).items():
        for node in nodes:
            h = pins.get(node, node)
            require(h in holes, "未知端子 " + node)
            require(
                expected.setdefault(root(h), name) == name,
                "网络短接 " + name + " / " + expected[root(h)] + " @ " + node,
            )
        require(list(expected.values()).count(name) == 1, "网络断开 " + name)
    for a, z in s.get("separate", []):
        require(root(pins.get(a, a)) != root(pins.get(z, z)), f"意外短接 {a} {z}")
    rails = s.get("rails", {})
    for g, kind in rails.items():
        require(g in parent and kind in ("VCC", "GND"), "检查轨道 " + g)
        net = root(b["groups"][g][0])
        require(
            all(
                not (root(b["groups"][k][0]) == net and v != kind)
                for k, v in rails.items()
            ),
            "电源轨短接",
        )
    for t in taps:
        for u in taps:
            if {t["net"], u["net"]} == {"VCC", "GND"}:
                require(root(t["h"]) != root(u["h"]), "电源短接")
    wires.sort(key=lambda w: w["stage"])
    for i, w in enumerate(wires, 1):
        w["id"] = i
    print(
        s["title"],
        len(owners),
        "occupied,",
        len(wires),
        "items,",
        len(expected),
        "checked nets",
    )
    return dict(
        title=s["title"],
        parts=parts,
        wires=wires,
        taps=taps,
        stages=["器件定位", *s["stages"], "仪器与通电检查"],
        colors=COLORS,
        notes=s.get("notes", ""),
        check=s.get("check", "断电复核供电及连线。"),
        hints=s.get("hints", []),
        rails=rails,
        layers=[
            [kind, [holes[h] for h in b["groups"][g]]] for g, kind in rails.items()
        ],
        bounds=s.get("bounds", [0, 0, b["width"], b["height"]]),
        compact=s.get("compact", False) and b.get("defaultGrid", False),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path, nargs="?")
    ap.add_argument("--board", type=Path, default=ASSETS / "default.json")
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--check-board", action="store_true", help="检查板型与照片，输出孔位和铜条数量")
    ap.add_argument("-o", type=Path)
    args = ap.parse_args()
    b, img = board(args.board)
    if args.check_board:
        print(f"板型检查通过，{len(b['holes'])} 个孔，{len(b['groups'])} 组铜条")
    if args.preview:
        preview(b, img, args.preview)
    if not args.plan:
        if args.o or not (args.preview or args.check_board):
            ap.error("生成 HTML 需要电路方案。仅检查板型可用 --check-board")
        return
    plans = load(args.plan)
    projects = [
        compile_plan(b, s) for s in (plans if isinstance(plans, list) else [plans])
    ]
    if not args.o:
        return
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=94)
    template = (ASSETS / "view.html").read_text(encoding="utf8")
    board_info = {
        k: b[k]
        for k in ["width", "height", "lookup", "labels", "notes", "defaultGrid"]
        if k in b
    }
    values = dict(DATA=projects, HOLES=b["holes"], BOARD=board_info)
    for k, v in values.items():
        template = template.replace(
            "@@" + k + "@@", json.dumps(v, ensure_ascii=False, separators=(",", ":"))
        )
    template = template.replace(
        "@@CAPTION@@", b.get("caption", "逐孔查看 · 拖动与滚轮缩放")
    )
    template = template.replace(
        "@@KEY@@", hashlib.sha256(template.encode()).hexdigest()[:16]
    )
    template = template.replace("@@IMAGE@@", base64.b64encode(buf.getvalue()).decode())
    require(args.o.suffix.lower() == ".html", "输出扩展名须为 .html")
    args.o.write_text(template, encoding="utf8")


if __name__ == "__main__":
    main()
