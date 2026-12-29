"""Independent layout plans and optional measured input. SVG coordinates are local metres."""
from math import sin, cos, tau, dist
import re
import xml.etree.ElementTree as ET

from e14_geom import Patch, flip, require, sign, vector


def path(points):
    pts = [vector(pt) for pt in points]
    require(len(pts)>=2 and all(-8<=x<=8 and .4<=s<=16.5 for x,s in pts),
            "路径应在 R01 地编平面界内")
    return pts


def witness():
    """Optional test circuit, not a minimum-width rule."""
    return [(2.06*cos(tau*i/72),8.50+2.06*sin(tau*i/72)) for i in range(73)]


def svg_plan(raw):
    # Only the documented M2 SVG dialect. No rendering, URL loads or script execution.
    require("<!DOCTYPE" not in raw and "<!ENTITY" not in raw, "不支持 SVG 文档类型声明")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as err:
        raise ValueError("SVG 无法解析") from err
    ids = {node.get("id"):node for node in root.iter() if node.get("id")}
    textile = ids["textile"]
    face = ids["face-A"]
    layer = textile[0]
    require(layer.get("fill-rule")=="evenodd" and layer.get("fill") not in ("none",None)
            and not any(g.get("transform") for g in (layer,textile,ids["plan"])),
            "非 M2 米制实心铺毯图层")
    require(all(any(e.get("{http://www.w3.org/1999/xlink}href")==ref and not e.get("transform")
                for e in ids[name]) for name,ref in (("face-A","#plan"),("face-B","#plan"),("plan","#textile"))),
            "缺 A/B 复用图层")
    mirrored = re.search(r"scale\(-([\d.]+)\s+([\d.]+)\)",ids["face-B"].get("transform",""))
    require(mirrored and mirrored[1]==mirrored[2], "方案 B 图未作等比 X 镜像")

    def pts(text):
        return path([tuple(map(float,v.split(","))) for v in text.split()])

    d = layer.get("d")
    require(re.fullmatch(r"\s*(M[\s\d.,\-]+Z\s*)+",d), "只读 M…Z 折线路径")
    rings = [pts(val) for val in re.findall(r"M([^Z]+)Z",d)]
    require(len(rings)==2 and min(p[1] for p in rings[0]) < 4, "需外轮廓和栅孔")
    walks = [pts(e.get("points")) for e in face if e.tag.endswith("polyline") and e.get("stroke")=="#ffdd9b"]
    stops = [(float(e.get("cx")),float(e.get("cy"))) for e in face
             if e.tag.endswith("circle") and e.get("r")=="0.129"]
    require(len(stops)==5 and len(walks)>=8 and stops[-1]==(1.6,7.),"方案站位或支路标记已变化")
    service = next(pts(e.get("points")) for e in ids["service-path"] if e.tag.endswith("polyline"))
    # Cabinet approach, prior to the crouching path. Never use marker #52 as its standing point.
    cupboard = next(pp[-1] for pp in walks if pp[-1]==(-4.02,10.9))
    return dict(outer=rings[0], holes=rings[1:], walks=walks, service=service,
                stops=dict(care=stops[0],desk=stops[1],lamp=stops[2],afterFlip=stops[3],cabinet=cupboard,
                           bedEast=(1.6,4.4),bedWest=(-1.6,4.4)),
                circuit=witness(), declared=False)


def reflection(plan, face):
    k = 1 if face=="A" else -1
    def mirror(points):
        return [flip(p,k) for p in points]
    return dict(stops={name:flip(p,k) for name,p in plan["stops"].items()},
                walks=[mirror(walk) for walk in plan["walks"]], service=mirror(plan["service"]),
                circuit=mirror(plan["circuit"]), declared=plan["declared"])


def from_plan(plan, face):
    k = 1 if face=="A" else -1
    return [Patch([flip(p,k) for p in plan["outer"]],
                  [[flip(p,k) for p in h] for h in plan["holes"]])]


def custom_layout(doc):
    require(doc["source"].strip() and doc["room"]=="R01" and doc["axes"]=="x,s,z" and
            doc["stage"] in ("plan","measured"),"需来源、阶段、R01 与 x,s,z")
    stops = {key:vector(v) for key,v in doc["stops"].items()}
    require({"desk","cabinet","care","lamp","bedEast","bedWest"} <= stops.keys(),
            "需两侧床边、桌前、柜前、照料和灯前脚位")
    require(all(-8<=x<=8 and .4<=s<=16.5 for x,s in stops.values()),"脚位不在 R01")
    walks = [path(line) for line in doc["walks"]]
    require(walks, "缺支路")
    return dict(stops=stops,walks=walks,service=path(doc["service"]),
                circuit=path(doc["circuit"]) if "circuit" in doc else witness(),declared="circuit" in doc)


def custom_patches(doc, face):
    out = []
    for item in doc["surfaces"]:
        group = item["group"]
        k = sign(group,face)
        if group in ("A","B") and group!=face:
            continue
        v = [flip(p,k) for p in item["vertices"]]
        holes = [[flip(p,k) for p in h] for h in item.get("holes",[])]
        require(item.get("z") is not None or (len(v)==3 and len(v[0])==3), "缺毯面高程")
        require(all(-8<=p[0]<=8 and .4<=p[1]<=16.5001 for p in v), "毯面超出 R01")
        out.append(Patch(v,holes,item.get("z")))
    require(out, "该面未提供毯面")
    return out

