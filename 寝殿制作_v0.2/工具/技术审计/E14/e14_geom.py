"""R01 geometry. All planar calculations use metres (x, s), never Unity XY."""
from collections import defaultdict
from math import cos, sin, radians, hypot, sqrt, dist, floor, isfinite

EPS = 1e-8
WELL = (0., 8.5)
BED = (0., 4.15)
RADIUS = 1.30
STEP = .34
BODY = .27
LOW, HIGH = -.006, .060


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def vector(v, n=2):
    require(isinstance(v, (list, tuple)) and len(v) == n and all(
        type(x) in (int, float) and isfinite(x) and abs(x) < 10000 for x in v), "无效坐标")
    return tuple(v)


def sign(group, face):
    require(group in ("C", "S", "A", "B") and face in "AB", "未知面别/组")
    return -1 if group == "C" and face == "B" else 1


def flip(p, k):
    return (p[0]*k, *p[1:])


def sub(a, b):
    return a[0]-b[0], a[1]-b[1]


def cross(a, b):
    return a[0]*b[1]-a[1]*b[0]


def lerp(a, b, t):
    return a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])


def snap(a, b, p):
    u, v = sub(b, a)
    x, y = sub(p, a)
    norm = u*u+v*v
    return lerp(a, b, min(1, max(0, (x*u+y*v)/norm))) if norm else a


def segments(path):
    return zip(path, path[1:])


def cuts(a, b, c, d):
    """Parameters on AB for contacts with CD, including collinear overlap."""
    r, s, w = sub(b, a), sub(d, c), sub(c, a)
    den = cross(r, s)
    if abs(den) > 1e-13:
        t, u = cross(w, s)/den, cross(w, r)/den
        if -EPS <= t <= 1+EPS and -EPS <= u <= 1+EPS:
            yield min(1., max(0., t))
    elif abs(cross(w, r)) < 1e-12:
        j = int(abs(r[1]) > abs(r[0]))
        if abs(r[j]) > EPS:
            for p in (c, d):
                t = (p[j]-a[j])/r[j]
                if 0 <= t <= 1:
                    yield t


def circle_cuts(a, b, radius):
    u, v = sub(b, a)
    x, y = sub(a, BED)
    m, n = u*u+v*v, u*x+v*y
    det = n*n-m*(x*x+y*y-radius*radius)
    if m > EPS*EPS and det >= 0:
        for t in ((-n-sqrt(det))/m, (-n+sqrt(det))/m):
            if 0 < t < 1:
                yield t


def ring(points):
    pp = [vector(p) for p in points]
    if len(pp) > 1 and pp[0] == pp[-1]:
        pp.pop()
    require(len(pp) >= 3 and abs(sum(cross(p, q) for p, q in segments(pp+[pp[0]]))) > 1e-12,
            "毯面退化，需水平投影非零的上表面")
    return pp+[pp[0]]


def inside(p, boundary):
    """1 interior, 0 outside, 2 exactly on an edge."""
    x, y = p
    hit = False
    for a, b in segments(boundary):
        if min(a[1], b[1])-EPS <= y <= max(a[1], b[1])+EPS:
            if dist(p, snap(a, b, p)) <= EPS:
                return 2
            if (a[1] > y) != (b[1] > y) and x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]):
                hit = not hit
    return int(hit)


class Patch:
    """One simple outer ring with holes or one sloped triangle, in one face."""
    def __init__(self, vertices, holes=(), z=None):
        self.gradient = (0., 0.)
        if vertices and len(vertices[0]) == 3:
            require(len(vertices) == 3 and z is None and not holes, "仅三角面可逐顶点给高程")
            a, b, c = (vector(p, 3) for p in vertices)
            u, v = sub(b, a), sub(c, a)
            area = cross(u, v)
            require(abs(area) > 1e-12, "零投影三角面")
            m, n = b[2]-a[2], c[2]-a[2]
            self.gradient = ((m*v[1]-n*u[1])/area, (u[0]*n-v[0]*m)/area)
            z = a[2]
            vertices = [p[:2] for p in vertices]
        if z is not None:
            vector((z, 0))
        self.z = z
        self.rings = [ring(vertices)] + [ring(h) for h in holes]
        self.edges = [edge for r in self.rings for edge in segments(r)]
        self.bounds = tuple((min(d), max(d)) for d in zip(*self.rings[0]))

    def has(self, p):
        return (all(lo-EPS <= x <= hi+EPS for x, (lo, hi) in zip(p, self.bounds))
                and bool(inside(p, self.rings[0]))
                and all(inside(p, h) != 1 for h in self.rings[1:]))

    def height(self, p):
        if self.z is None:
            return None
        dx, ds = sub(p, self.rings[0][0])
        return self.z + dx*self.gradient[0] + ds*self.gradient[1]

    def near_well(self):
        if self.has(WELL):
            return 0., WELL
        return min((dist(q, WELL), q) for a, b in self.edges for q in [snap(a, b, WELL)])


class Contact:
    """Blender box (x, -s, z), horizontal rotation about Z, reflected exactly once."""
    def __init__(self, name, row, face):
        require(row["group"] in ("S", "C"), "碰撞组需 S/C")
        k = sign(row["group"], face)
        x, y, z = vector(row["center"], 3)
        w, d, h = vector(row["size"], 3)
        require(min(w, d, h) > 0, "碰撞盒尺寸应为正")
        self.name = name
        self.center = k*x, -y
        self.half = w/2, d/2
        self.bottom, self.top = z-h/2, z+h/2
        self.yaw = -k*vector((row["yaw"], 0))[0]
        self.c, self.s = cos(radians(self.yaw)), sin(radians(self.yaw))
        self.outline = [(self.center[0]+self.c*u-self.s*v, self.center[1]+self.s*u+self.c*v)
                        for u, v in ((w/2, d/2), (-w/2, d/2), (-w/2, -d/2), (w/2, -d/2), (w/2, d/2))]

    def planar(self, p):
        u, v = sub(p, self.center)
        return hypot(max(0., abs(u*self.c+v*self.s)-self.half[0]),
                     max(0., abs(-u*self.s+v*self.c)-self.half[1]))

    def margin(self, p, foot, height):
        vertical = max(0., foot+BODY-self.top, self.bottom-(foot+height-BODY))
        return hypot(self.planar(p), vertical)-BODY


def platform(p):
    r = dist(p, BED)
    return 13.31 if r < 2.5 else (13.15 if r < 2.85 else 13.)


def support(p, boxes=()):
    h = platform(p)
    return max([h]+[b.top for b in boxes if h < b.top <= h+STEP+EPS and
                    b.bottom <= h+EPS and b.planar(p) <= EPS])


def margin_hits(p, height, boxes):
    z = support(p, boxes)
    return [(box.name, round(d, 5)) for box in boxes
            if (d := box.margin(p, z, height)) < -EPS]


def merge(pairs):
    out = []
    for lo, hi in sorted(pairs):
        if hi-lo <= EPS:
            continue
        if out and lo <= out[-1][1]+EPS:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


class Cloth:
    def __init__(self, patches, boxes=()):
        self.patches = patches
        # Only low contact bases can change the support level.
        self.bases = [b for b in boxes if b.top <= 13.31+STEP+EPS and b.top > 13]
        self.grid = defaultdict(list)
        for i, patch in enumerate(patches):
            for cell in self.cells(patch.bounds):
                self.grid[cell].append(i)

    @staticmethod
    def cells(bounds):
        a, b = (range(floor(2*(lo-EPS)), floor(2*(hi+EPS))+1) for lo, hi in bounds)
        return ((x, s) for x in a for s in b)

    def candidates(self, a, b):
        cells = self.cells([(min(x, y), max(x, y)) for x, y in zip(a, b)])
        return (self.patches[i] for i in sorted({i for k in cells for i in self.grid.get(k, ())}))

    def foot(self, p):
        return support(p, self.bases)

    def at(self, p):
        z = self.foot(p)
        values = [patch.height(p) for patch in self.candidates(p, p) if patch.has(p)]
        return any(v is None or LOW-EPS <= v-z <= HIGH+EPS for v in values), values

    def intervals(self, a, b, projection=False, relaxed=False):
        """Split at each boundary, stair, contact base and linear height crossing."""
        base = {0., 1.}
        for r in ((2.44,2.5,2.56,2.79,2.85,2.91) if relaxed else (2.50, 2.85)):
            base.update(circle_cuts(a, b, r))
        for box in self.bases:
            for c, d in segments(box.outline):
                base.update(cuts(a, b, c, d))
                if relaxed:
                    dx, dy = sub(d,c)
                    n = hypot(dx,dy)
                    for offset in (-.06,.06):
                        def shift(p):
                            return (p[0]-dy*offset/n, p[1]+dx*offset/n)
                        base.update(cuts(a,b,shift(c),shift(d)))
        result = []
        for patch in self.candidates(a, b):
            if len(patch.rings[0])==4:
                # A triangle strictly on one side of the supporting line cannot intersect.
                sides = [cross(sub(b,a), sub(p,a)) for p in patch.rings[0][:3]]
                if min(sides)>EPS or max(sides)<-EPS:
                    continue
            params = base.copy()
            for c, d in patch.edges:
                params.update(cuts(a, b, c, d))
            for l, h in segments(sorted(params)):
                mid = lerp(a, b, (l+h)/2)
                if h-l < EPS or not patch.has(mid):
                    continue
                if not projection and patch.z is not None:
                    z = self.foot(mid)
                    lo, hi = LOW, HIGH
                    if relaxed:
                        # A height difference inside a folded stair lip is ambiguous.
                        rad = dist(mid,BED)
                        if abs(rad-2.5) <= .06:
                            lo,hi = 13.15+LOW-z, 13.31+HIGH-z
                        if abs(rad-2.85) <= .06:
                            lo,hi = 13.+LOW-z, 13.17+HIGH-z
                        for box in self.bases:
                            if box.top-box.bottom <= STEP and any(
                                    dist(snap(c,d,mid),mid) <= .06 for c,d in segments(box.outline)):
                                lo,hi = box.bottom+LOW-z, box.top+HIGH-z
                    start = patch.height(a)-z
                    slope = patch.height(b)-patch.height(a)
                    if abs(slope) < 1e-12:
                        if not lo-EPS <= start <= hi+EPS:
                            continue
                    else:
                        t1, t2 = sorted(((lo-start)/slope, (hi-start)/slope))
                        l, h = max(l, t1), min(h, t2)
                if h-l > EPS:
                    result.append((l, h))
        return merge(result)

    def scan(self, path, stone=False, projection=False, relaxed=False):
        """Walk cumulative arc length to report the first contiguous gap, even across vertices."""
        gaps, detail, length = [], None, 0.
        for idx, (a, b) in enumerate(segments(path), 1):
            n = dist(a, b)
            if n <= EPS:
                continue
            spans = self.intervals(a, b, projection=stone or projection, relaxed=relaxed)
            if not stone:
                spans = [(p[1], q[0]) for p, q in segments([[0, 0]]+spans+[[1, 1]])]
            for l, h in spans:
                if h-l <= EPS:
                    continue
                gaps.append((length+n*l, length+n*h))
                if detail is None:
                    q = lerp(a, b, min(l+1e-5/n, (l+h)/2))
                    vals = self.at(q)[1]
                    detail = dict(segment=idx, xs=lerp(a, b, l), offset_m=length+n*l,
                                  foot_z=self.foot(q), surface_z=vals[:6])
            length += n
        require(length > EPS, "路线长度为零")
        if gaps:
            parts = merge(gaps)
            if parts:
                detail.update(length_m=parts[0][1]-parts[0][0],
                              total_m=sum(h-l for l, h in parts), count=len(parts))
                return detail
        return None
