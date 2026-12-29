"""Read the binary Blender export subset used by Env42, without the DCC or its code."""
import struct
import zlib
from math import dist
from e14_geom import require, sub, cross, vector, snap, WELL, segments, inside
from e14_project import digest


def records(data):
    require(data[:23] == b"Kaydara FBX Binary  \x00\x1a\x00", "不是二进制 FBX")
    version, = struct.unpack_from("<I", data, 23)
    require(version in (7400, 7500), "未知 FBX 版本")
    head = struct.Struct("<QQQB" if version >= 7500 else "<IIIB")

    def nodes(start, end):
        while start+head.size <= end:
            stop, count, n, size = head.unpack_from(data, start)
            if stop == 0:
                return
            p = start+head.size
            require(p+size+n <= stop <= end, "FBX 块边界错误")
            yield data[p:p+size], p+size, count, p+size+n, stop
            start = stop

    def values(p, count, end):
        for _ in range(count):
            kind = chr(data[p])
            p += 1
            if kind in "SR":
                length, = struct.unpack_from("<I", data, p)
                p += 4
                yield data[p:p+length]
                p += length
            elif kind in "LIFDYCB":
                scalar = struct.Struct("<"+dict(L="q", I="i", F="f", D="d", Y="h", C="?", B="B")[kind])
                yield scalar.unpack_from(data, p)[0]
                p += scalar.size
            elif kind in "id":
                length, mode, size = struct.unpack_from("<III", data, p)
                p += 12
                require(0 < length < 6000000 and mode in (0,1) and p+size <= end, "FBX 数组错误")
                raw = data[p:p+size]
                p += size
                fmt = struct.Struct("<"+str(length)+kind)
                if mode:
                    decoder = zlib.decompressobj()
                    raw = decoder.decompress(raw, fmt.size+1)
                    require(decoder.eof, "FBX 压缩数组未完")
                require(len(raw) == fmt.size, "FBX 数组大小异常")
                yield fmt.unpack(raw)
            else:
                raise ValueError("不支持的 FBX 属性 "+kind)
        require(p == end, "FBX 属性偏移错误")

    models, mesh, links, settings = {}, {}, {}, {}
    for key, _, _, start, end in nodes(27,len(data)):
        if key == b"GlobalSettings":
            for name, _, _, begin, stop in nodes(start,end):
                if name == b"Properties70":
                    for tag, p, n, q, _ in nodes(begin,stop):
                        if tag == b"P":
                            vals = list(values(p,n,q))
                            settings[vals[0]] = vals[-1]
        if key not in (b"Objects",b"Connections"):
            continue
        for tag, p, n, q, stop in nodes(start,end):
            if tag == b"C":
                v = list(values(p,n,q))
                if v[0] == b"OO":
                    links.setdefault(v[1], []).append(v[2])
            elif tag in (b"Geometry",b"Model"):
                idx, name, kind = values(p,n,q)
                if kind != b"Mesh":
                    continue
                if tag == b"Model":
                    models[idx] = name.split(b"\0")[0].decode()
                else:
                    mesh[idx] = {k:next(values(b,c,d)) for k,b,c,d,_ in nodes(q,stop)
                                 if k in (b"Vertices",b"PolygonVertexIndex")}
    require(settings.get(b"UnitScaleFactor")==100 and settings.get(b"UpAxis")==1, "FBX 单位/上轴异常")
    result = {}
    for idx, geometry in mesh.items():
        for model in links.get(idx,[]):
            if model in models:
                require(models[model] not in result, "FBX 节点重名")
                result[models[model]] = geometry
    return result


def surfaces(data, obj, sha):
    """Validate LOD-local identity and convert exported (-x,z,-s) to (x,s,z)."""
    require(digest(data)==sha, "FBX 与清单不同步")
    require(obj["position"]==[0,0,0] and obj["scale"]==[1,1,1] and
            obj["rotation"]==[0,0,0,1], "非单位变换，需补世界坐标实尺面")
    try:
        geometry = records(data)[obj["source"]]
        v, indices = geometry[b"Vertices"], geometry[b"PolygonVertexIndex"]
    except (struct.error,zlib.error,IndexError,KeyError) as exc:
        raise ValueError("FBX 结构或来源节点异常") from exc
    require(len(v)%3==0 and len(indices)==3*obj["tri"], "FBX 三角数异常")
    points = [vector((-x,-s,z),3) for x,z,s in zip(v[::3],v[1::3],v[2::3])]
    limits = [(min(a),max(a)) for a in zip(*points)]
    center = [(a+b)/2 for a,b in limits]
    sizes = [b-a for a,b in limits]
    x,s,z = center
    w,d,h = sizes
    require(dist((x,z,-s),obj["center"])<.00005 and dist((w,h,d),obj["size"])<.00005,
            "FBX 转换后与 Unity 世界界不符")
    result = []
    # Include the backing and vertical hems for the forbidden disk. Only positive
    # upward area qualifies as walking support.
    nearest = (float("inf"),None,None)
    for number,(a,b,c) in enumerate(zip(indices[::3],indices[1::3],indices[2::3])):
        require(a>=0 and b>=0 and c<0, "仅接收导出三角面")
        tri = points[a],points[b],points[~c]
        ring = [p[:2] for p in tri]
        ring.append(ring[0])
        if inside(WELL,ring):
            candidate = (0.,WELL,number)
        else:
            candidate = min((dist(q,WELL),q,number) for p,r in segments(ring) for q in [snap(p,r,WELL)])
        nearest = min(nearest,candidate)
        # In (x,s,z) south is positive, so the projected top winding is clockwise.
        if cross(sub(tri[1],tri[0]),sub(tri[2],tri[0])) < -1e-12:
            result.append(tri)
    require(result, "FBX 无上表面")
    return result,nearest
