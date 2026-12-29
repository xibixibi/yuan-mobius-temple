"""Read-only subset of Blender's binary FBX. No SDK, imports of project code or temporary files."""
from array import array
from bisect import bisect_left
from collections import Counter, defaultdict
import math
import mmap
import struct
import sys
import zlib


def need(ok, why):
    if not ok:
        raise ValueError(why)


class Binary:
    """Index only OO connections, Model and Geometry. Decode arrays lazily."""
    def __init__(self, data):
        self.data = d = data
        need(d[:23] == b'Kaydara FBX Binary  \0\x1a\0', '非二进制 FBX 或 LFS 占位')
        version, = struct.unpack_from('<I', d, 23)
        need(7000 <= version <= 7700, '未知 FBX 版本')
        self.head = struct.Struct('<IIIB' if version < 7500 else '<QQQB')
        self.models, self.geo, self.parents = {}, {}, {}
        self.meshes = defaultdict(list)
        for key, _, start, end in self.nodes(27, len(d)):
            if key not in ('Objects', 'Connections'):
                continue
            for kind, at, first, last in self.nodes(start, end):
                if kind == 'Model':
                    uid, name, typ = self.props(at, first)[:3]
                    self.models[uid] = (name.split('\0')[0], typ, first, last)
                elif kind == 'Geometry':
                    uid = self.props(at, first)[0]
                    self.geo[uid] = first, last
                elif kind == 'C':
                    rel, src, dst = self.props(at, first)[:3]
                    if rel == 'OO':
                        if src in self.geo:
                            self.meshes[dst].append(src)
                        if src in self.models:
                            self.parents[src] = dst
        need(self.models and self.geo, '缺 Model/Geometry')
        self.index = {}
        for uid, (name, typ, _, _) in self.models.items():
            if typ == 'Mesh':
                need(name not in self.index, 'FBX 模型重名 '+name)
                self.index[name] = uid

    def nodes(self, p, end):
        h = self.head
        while p+h.size <= end:
            stop, _, size, n = h.unpack_from(self.data, p)
            if not stop:
                break
            at = p+h.size+n
            need(at+size <= stop <= end, 'FBX 节点越界')
            yield self.data[at-n:at].decode(), at, at+size, stop
            p = stop

    def props(self, p, end):
        fields, d = [], self.data
        while p < end:
            tag = chr(d[p])
            p += 1
            if tag in 'SR':
                n, = struct.unpack_from('<I', d, p)
                v = d[p+4:p+4+n]
                if tag == 'S':
                    v = v.decode()
                p += 4+n
            elif tag in 'ilfd':
                n, fmt, size = struct.unpack_from('<III', d, p)
                a = array('q' if tag == 'l' else tag)
                raw = d[p+12:p+12+size]
                need(fmt in (0, 1) and n*a.itemsize <= 128_000_000, 'FBX 数组范围')
                if fmt:
                    dec = zlib.decompressobj()
                    raw = dec.decompress(raw, n*a.itemsize+1)
                    need(dec.eof, 'FBX 压缩数据不完整')
                need(len(raw) == n*a.itemsize, 'FBX 数组长度')
                a.frombytes(raw)
                if sys.byteorder != 'little':
                    a.byteswap()
                v = a
                p += 12+size
            else:
                fmt = {'I':'i','L':'q','C':'?','D':'d','F':'f','Y':'h'}[tag]
                v, = struct.unpack_from('<'+fmt, d, p)
                p += struct.calcsize('<'+fmt)
            fields.append(v)
        need(p == end, 'FBX 属性长度')
        return fields

    def check_identity(self, uid):
        visited = set()
        while uid:
            need(uid not in visited, 'FBX 父级环')
            visited.add(uid)
            name, _, first, last = self.models[uid]
            for kind, _, a, b in self.nodes(first, last):
                if kind != 'Properties70':
                    continue
                for k, p, q, _ in self.nodes(a, b):
                    if k == 'P':
                        fields = self.props(p, q)
                        if fields[0] in ('Lcl Translation','Lcl Rotation','Lcl Scaling','PreRotation',
                                         'PostRotation','GeometricTranslation','GeometricRotation','GeometricScaling'):
                            target = 1 if fields[0].endswith('Scaling') else 0
                            need(max(abs(x-target) for x in fields[-3:]) < .0001, name+' 原件非单位变换')
            uid = self.parents.get(uid)

    def mesh(self, name, entry=None):
        uid = self.index[name]
        if entry is None:
            self.check_identity(uid)
        need(len(self.meshes[uid]) == 1, name+' 几何连接不唯一')
        attrs = {k:self.props(p,q)[0] for k,p,q,_ in self.nodes(*self.geo[self.meshes[uid][0]])
                 if k in ('Vertices','PolygonVertexIndex')}
        raw, indices = attrs['Vertices'], attrs['PolygonVertexIndex']
        need(len(raw) % 3 == 0 and raw and indices, '空几何或位置残缺')
        transform = transform_for(entry)
        points = [transform(-x,y,z) for x,y,z in zip(*[iter(raw)]*3)]
        need(all(math.isfinite(c) for v in points for c in v), '顶点非有限')
        faces, face = [], []
        for j in indices:
            face.append(points[~j if j < 0 else j])
            if j < 0:
                need(len(face) >= 3, '退化多边形')
                faces.append(face)
                face = []
        need(not face and faces, '多边形索引未闭')
        if entry is not None:
            need(sum(len(f)-2 for f in faces) == entry['tri'], name+' FBX/JSON 面数差异')
        return faces


def transform_for(q):
    if q is None:
        return lambda x,y,z: (x,y,z)
    i,j,k,w = q['rotation']
    need(abs(i*i+j*j+k*k+w*w-1) < .001, '非单位四元数')
    a,b,c = q['scale']
    dx,dy,dz = q['position']
    def transform(x,y,z):
        x,y,z = a*x,b*y,c*z
        u,v,t = 2*(j*z-k*y),2*(k*x-i*z),2*(i*y-j*x)
        return (x+w*u+j*t-k*v+dx, y+w*v+k*u-i*t+dy, z+w*t+i*v-j*u+dz)
    return transform


def load_meshes(path, entries):
    with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        source = Binary(data)
        return {label:source.mesh(node, q) for label,node,q in entries}


def extent(faces):
    coords = list(zip(*(p for f in faces for p in f)))
    low, high = list(map(min,coords)), list(map(max,coords))
    return [round((l+h)/2,5) for l,h in zip(low,high)], [round(h-l,5) for l,h in zip(low,high)]


def closed_edges(faces):
    edges = Counter()
    for face in faces:
        for a,b in zip(face, face[1:]+face[:1]):
            if a != b:
                edges[tuple(sorted((a,b)))] += 1
    return bool(edges) and all(n == 2 for n in edges.values())


def cuts(face, axis, level):
    """Polygon/plane crossings with a half-open edge rule (including n-gons)."""
    a = face[-1]
    for b in face:
        if (a[axis] > level) != (b[axis] > level):
            t = (level-a[axis])/(b[axis]-a[axis])
            yield tuple(x+t*(y-x) for x,y in zip(a,b))
        a = b


def section(faces, y):
    result = []
    for face in faces:
        pts = list(cuts(face, 1, y))
        if len(pts) > 2:
            pts.sort(key=lambda p:p[0]+.037*p[2])
        result.extend(zip(pts[::2],pts[1::2]))
    return result


def radial(lines, angle, side):
    """Return all distinct radii. The first/last are the inside/outside hits."""
    x,z = math.sin(angle),math.cos(angle)
    hits = set()
    for a,b in lines:
        u = a[0]*z-(a[2]+8.5)*x-side
        v = b[0]*z-(b[2]+8.5)*x-side
        if (u > 0) != (v > 0):
            t = u/(u-v)
            r = (a[0]+t*(b[0]-a[0]))*x+(a[2]+8.5+t*(b[2]-a[2]))*z
            if 6.8 < r < 8.6:
                hits.add(round(math.hypot(r,side),4))
    return sorted(hits)


ANGLES = (0,-45,45,-90,90)


def wall_samples(faces):
    levels = (14.94,15.66,16.72,17.45,18.11,18.42)
    sections = {y:section(faces,y) for y in (*levels,13.19,14.37,15.01)}
    bays = {}
    for degrees in ANGLES:
        bad, widths = [], []
        for y in levels:
            for u in (-.73,-.4,0,.4,.73):
                hits = radial(sections[y], math.radians(degrees), u)
                if (len(hits) < 2 or abs(hits[0]-7.5) > .032 or abs(hits[-1]-8) > .025
                        or hits[-1]-hits[0] < .45):
                    bad.append([y,u,hits])
                else:
                    widths.append(round(hits[-1]-hits[0],4))
        bays[degrees] = {'rays':30,'bad':len(bad),'first':bad[:1],
                          'min_thickness':min(widths,default=None)}
    door = []
    for y in (13.19,14.37,15.01):
        for side in (-.98,-.55,0,.55,.98):
            hits = radial(sections[y], math.pi, side)
            if hits:
                door.append([y,side,hits])
    return bays,door


def vertical(faces, rays, low, high):
    """Collect heights where vertical probes cross the original polygons."""
    rows = defaultdict(list)
    for x,z in rays:
        rows[z].append(x)
    zs = sorted(rows)
    hits = {pt:[] for pt in rays}
    for face in faces:
        depths = [v[2] for v in face]
        for z in zs[bisect_left(zs,min(depths)):bisect_left(zs,max(depths))]:
            pts = sorted(cuts(face,2,z))
            for a,b in zip(pts[::2],pts[1::2]):
                if b[0]-a[0] < 1e-8:
                    continue
                for x in rows[z]:
                    if a[0] <= x < b[0]:
                        h = a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
                        if low <= h <= high:
                            hits[x,z].append(h)
    return hits


def glass_samples(faces):
    rays = [(.00123,-8.5)]
    for j in range(1,7):
        for i in range(36):
            t = math.radians(i*10+2.7)
            rays.append((1.035*j/6*math.cos(t), -8.5+1.035*j/6*math.sin(t)))
    hits = vertical(faces,rays,24,25.5)
    bad = [list(map(lambda x:round(x,4),ray)) for ray,v in hits.items()
           if len(v)<2 or abs(min(v)-24.790)>.004 or abs(max(v)-24.814)>.004]
    return {'rays':len(rays),'miss':len(bad),'first':bad[:1],'closed':closed_edges(faces)}


def grate_samples(faces):
    pts = [(.04*x+.003, -8.5+.04*z+.007) for x in range(-25,26) for z in range(-25,26)
           if .62 < math.hypot(.04*x+.003,.04*z+.007) < 1.02]
    v = vertical(faces,pts,12.35,13.15)
    slots = [0]*12
    for (x,z),h in v.items():
        if not h:
            slots[math.floor(6*math.atan2(z+8.5,x)/math.pi)%12] += 1
    return {'rays':len(pts),'open':sum(slots),'by_30deg':slots}
