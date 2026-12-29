"""M7 / 71. Independent fixed-wall accretions for the thirteen non-pilot rooms.
Standalone build. No reads, lights, colliders, export or edits to the base scene.
The channel sections and UV contract are adapted from our original module 11.
Knots use centimetres along the wall and millimetres of half-width.
"""
import math
import re
from bisect import bisect_right
from collections import defaultdict
from math import cos, sin, pi, tau

import bpy
import bmesh
import numpy as np


# Viewport/material-preview values only. Unity uses _Tissue, not this swatch.
SWATCH = {'Vein': ((.141, .021, .035), .27),
          'Membrane': ((.363, .159, .147), .32),
          'Fibre': ((.366, .236, .191), .43)}


def material(key):
    m = bpy.data.materials.get(key)
    if m is None:
        m = bpy.data.materials.new(key)
        rgb, m.roughness = SWATCH[key]
        m.diffuse_color = (*rgb, 1)
    return m


def interpolate(knots, spacing):
    """Chord-length Hermite interpolation with eased width changes at forks."""
    points = np.array(knots, dtype=float)*(.01, .01, .001)
    step = np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1)
    slope = np.diff(points[:, :2], axis=0)/step[:, None]
    velocity = np.vstack((slope[0], (slope[1:]+slope[:-1])/2, slope[-1]))
    rows = []
    for i, length in enumerate(step):
        m = max(2, math.ceil(length/spacing))
        a, b = points[i], points[i+1]
        for j in range(m):
            t = j/m
            k = t*t*(3-2*t)
            p = (1-k)*a+k*b
            p[:2] += t*(1-t)*length*((1-t)*velocity[i]-t*velocity[i+1])
            rows.append(p)
    rows.append(points[-1])
    return np.array(rows)


class Shells:
    """One draw per material, site and stage. All lofts have a buried return."""
    def __init__(self):
        self.xyz, self.uv, self.faces, self.caps = [], [], [], []

    def add(self, rows, uv, opposite, recess=0.):
        count, sides = len(rows), len(rows[0])
        start = len(self.xyz)
        for row in rows:
            self.xyz.extend(row)
        self.uv.extend(uv)
        for i in range(count-1):
            a = start+i*sides
            for j in range(sides):
                p, q = a+j, a+(j+1) % sides
                self.faces.append((p, q, q+sides, p+sides))
        # Triangulate tiny end sections explicitly. Ear clipping across the
        # shallow flutes at a compressed tip produces near-collinear triangles.
        for end in (0, count-1):
            base = start+end*sides
            mid = len(self.xyz)
            center = np.mean([rows[end][0], rows[end][opposite]], axis=0)
            # A gathered sheet can have a concave crown. Sink the cap
            # hub towards the buried return so every spoke stays inside.
            if recess:
                center = (1-recess)*center+recess*np.array(rows[end][-2])
            self.xyz.append(tuple(center))
            u, v, _, _ = uv[end*sides]
            self.uv.append((.5 if u >= 0 else -1.5, v, 0., 0.))
            for j in range(sides):
                p, q = base+j, base+(j+1) % sides
                self.caps.append(len(self.faces))
                self.faces.append((mid,p,q) if end else (mid,q,p))

    def emit(self, name, key):
        xyz = np.array(self.xyz)
        origin = np.round((xyz.min(axis=0)+xyz.max(axis=0))*.5, 4)
        local = xyz-origin
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(local.tolist(), [], self.faces, shade_flat=False)
        mesh.materials.append(material(key))
        mesh.update()
        assert not mesh.validate(verbose=True), name
        idx = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get('vertex_index', idx)
        uv = np.array(self.uv, dtype=np.float32)
        for n, title in enumerate(('UVMap', 'Adhesion')):
            layer = mesh.uv_layers.new(name=title, do_init=False)
            layer.data.foreach_set('uv', np.ascontiguousarray(uv[idx, n*2:n*2+2]).ravel())
        mesh.uv_layers.active_index = 0
        for n in self.caps:
            mesh.polygons[n].use_smooth = False
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = origin
        bpy.context.scene.collection.objects.link(obj)
        return obj


class Patch:
    def __init__(self, room, name, project, seed, tilt=0.):
        self.room, self.name = room, name
        self.phase = seed
        self.project = rotate_surface(project, tilt)
        self.batches = defaultdict(Shells)
        self.channels = []

    def trace(self, kind, knots, spacing, sides, stage):
        """Grow up from a buried foot, with longitudinal tension and a scalloped lip."""
        phase = self.phase
        self.phase += 2.399963
        mark = stage == 2
        p = interpolate(knots, spacing)
        path = p[:, :2]
        length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        # Taper high-frequency wander at each attachment point.
        wave = .00038*np.sin(126*length+phase)+.00017*np.cos(246*length+phase*.41)
        if mark:
            wave *= .26
        fade = np.minimum(1., np.minimum(length, length[-1]-length)*58)
        tangent = np.gradient(path, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        path += np.column_stack((-tangent[:, 1], tangent[:, 0]))*(wave*fade)[:, None]
        tangent = np.gradient(path, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        rows, uv = [], []
        # Keep dense samples on the visible crown. Three edges suffice below stone.
        top = sides//2
        foot = min(top, 3)
        angles = [pi*j/top for j in range(top)] + [pi+pi*j/foot for j in range(foot)]
        cross = [(cos(a), sin(a)) for a in angles]
        for i, (x, z, radius) in enumerate(p):
            s = length[i]
            tx, tz = tangent[i]
            # Longitudinal varicosities, subtler pinching on the thin branches.
            f = .082*sin(48*s+phase)+.051*sin(122*s+phase*.71)+.033*cos(207*s-phase)
            r = radius*(1+f)
            row = []
            for side, crown in cross:
                flute = sin(11*side+phase+4*s)+.46*cos(22*side+3*s)
                if mark:
                    # Shallow dendritic mineral stain. No displacement at D2.
                    height = .00101*crown+.00027
                    extent = r*(1+.155*sin(97*s+3*side+phase))
                else:
                    # Broader contact than a circular tube. Tension tucks each tip into stone.
                    height = r*(.73*crown+.245+.052*flute*max(0, crown))
                    extent = r*(1+.052*cos(4*side+phase+16*s))
                edge = min(1., min(s, length[-1]-s)/(.004+radius))
                if mark or radius < .002:
                    height = height*(.19+.81*edge) - .0013*(1-edge)
                else:
                    height -= (1-edge)*min(.0038, radius*.82+.00055)
                q = extent*side
                row.append(self.project(x-tz*q, z+tx*q, height))
                # Centre = .5, two edges = 0/1. Negative values encode a dry stain.
                u = .5+.5*side
                # UV1.x is compliance. A vessel can widen at its wet lip, while
                # buried returns and both endpoints remain fixed.
                # UV1.y is the signed crown height on this strand.
                weight = max(0., crown)
                if kind == 'Vein' and crown >= 0:
                    weight = .52+.48*crown
                weight *= min(1., r/(.0035 if kind == 'Fibre' else .014))*edge
                uv.append((u-2 if mark else u, s+(phase*.379 % 1), weight, crown))
            rows.append(row)
        self.batches[stage, kind].add(rows, uv, top)
        if kind == 'Vein' and p[:, 2].max() >= .0017:
            self.channels.append(p)

    def transmission(self, uv, samples):
        """Bake the actual vessel shadows below each sheet into its UV1.y.
        Sample the closest point along each tapered segment, not just at knots.
        The shadow therefore follows bends even where the vein is fully buried.
        """
        a = np.vstack([p[:-1] for p in self.channels])
        b = np.vstack([p[1:] for p in self.channels])
        dx, dz, dr = (b-a).T
        inv = 1/(dx*dx+dz*dz)
        for i in range(0, len(samples), 64):
            x, z = np.array(samples[i:i+64]).T
            ox, oz = x[:, None]-a[:, 0], z[:, None]-a[:, 1]
            t = np.clip((ox*dx + oz*dz)*inv, 0., 1.)
            scatter = .0016+1.24*(a[:, 2]+t*dr)
            d2 = ((ox-t*dx)**2 + (oz-t*dz)**2)/scatter**2
            for k, shadow in enumerate(np.exp(-d2.min(axis=1))):
                u, v, w, crown = uv[i+k]
                if crown >= 0:
                    uv[i+k] = (u, v, w, float(shadow))

    def sheet(self, *pins):
        """Tensioned fascia spanning neighbouring channels. Each pin fixes the
        height and both edges in unscaled centimetres on the actual wall.
        Monotone tangents hold the concave scallops clear of surrounding masonry.
        """
        phase = self.phase
        self.phase += 2.399963
        pins = np.array(pins, dtype=float)*.01
        span = np.diff(pins[:, 0])
        sec = np.diff(pins[:, 1:], axis=0)/span[:, None]
        a, b = sec[:-1], sec[1:]
        slopes = np.vstack((sec[0], np.divide(2*a*b, a+b, out=np.zeros_like(a),
                                             where=a*b > 0), sec[-1]))
        edge_rows = []
        for i, dz in enumerate(span):
            n = max(2, math.ceil(dz/.0066))
            for j in range(n):
                t = j/n
                z = pins[i, 0]+dz*t
                k = t*t*(3-2*t)
                sides = pins[i, 1:]*(1-k)+pins[i+1, 1:]*k
                sides += dz*t*(1-t)*((1-t)*slopes[i]-t*slopes[i+1])
                edge_rows.append((z, *sides))
        edge_rows.append(tuple(pins[-1]))
        rows, uv, samples = [], [], []
        # Drape across the gap, with two gathered edges and a slack trough.
        cross = [(cos(j*pi/18), sin(j*pi/18)) for j in range(19)]
        cross += [(-.68, -.8), (0., -1.), (.68, -.8)]
        for z, left, right in edge_rows:
            s = z-pins[0, 0]
            edge = min(1., min(s, pins[-1, 0]-z)/.018)
            half = (right-left)*.5
            assert half > .0005
            taper = min(1., half/.022)
            row = []
            for side, crown in cross:
                u = .5 + .5*side
                x = .5*(left+right)-half*side
                x += edge*min(.0013, .052*half)*sin(149*s + phase + 2*side)
                if crown >= 0:
                    pleat = sin(12*side+8.7*s+phase)+.36*cos(22*side-17.4*s+phase)
                    tension = sin(25*s+phase+3*side)
                    # The wet lip rises beside the vessel and falls away at its tip.
                    d = .0046+.0032*abs(side)+.0013*pleat+.0012*tension
                    d *= crown*(.24+.76*edge)*(.26+.74*taper)
                    d -= .00093+.0019*(1-edge)
                else:
                    d = -.0012+.0048*crown-.0019*(1-edge)
                samples.append((x,z))
                row.append(self.project(x, z, d))
                # Width limits the stroke on the narrow ends of a fold.
                weight = max(0.,crown)*edge*edge*taper*taper*(.71+.13*cos(6*side+phase))
                uv.append((u, s+phase*.379 % 1, weight, crown))
            rows.append(row)
        self.transmission(uv, samples)
        self.batches[4, 'Membrane'].add(rows, uv, len(cross)-4, recess=.35)

    def stain(self, *knots):
        self.trace('Membrane', knots, .010, 8, 2)

    def silk(self, *knots):
        self.trace('Fibre', knots, .0067, 8, 3)

    def vein(self, *knots):
        r = max(w for x,y,w in knots)
        self.trace('Vein', knots, .0051 if r > 5 else .0062,
                   20 if r >= 7 else 14 if r > 3.5 else 10, 4)

    def capillary(self, *knots):
        self.trace('Vein', knots, .0068, 8, 4)

    def cord(self, *knots):
        self.trace('Fibre', knots, .0058, 8, 4)

    def finish(self):
        return [batch.emit(f'{self.room}_D{stage}_{self.name}{kind}', kind)
                for (stage, kind), batch in sorted(self.batches.items())]


def rotate_surface(project, degrees):
    a = math.radians(degrees)
    c,s = cos(a),sin(a)
    return lambda u,v,d: project(c*u-s*v, s*u+c*v, d)


def flat(x, y, z, nx, ny):
    # +u is to the right as seen from inside the room.
    return lambda u,v,d: (x-ny*u+nx*d, y+nx*u+ny*d, z+v)


def drum(cy, r, azimuth, z, openings):
    """Anchor to the polygonal intrados of kit.round_wall including split jambs."""
    n = int(tau*r/.30)
    angles = {round(tau*k/n, 6) for k in range(n)}
    for deg, width in openings:
        a = math.radians(deg)
        h = width*.5/r
        angles = {t for t in angles if abs((t-a+pi)%tau-pi)>h+.004}
        angles.update(round((a-h+2*h*j/20)%tau, 6) for j in range(21))
    angles = sorted(angles)
    angles = [angles[-1]-tau]+angles+[angles[0]+tau]

    def project(u, v, d):
        t = (math.radians(azimuth)-u/r) % tau
        k = bisect_right(angles,t)
        a,b = angles[k-1:k+1]
        rho = r*cos(.5*(b-a))/cos(t-.5*(a+b))-d
        return rho*cos(t), cy+rho*sin(t), z+v
    return project


def flue(u,v,d):
    """41, R09_S_VoussoirsEast. 410 mm of rake in 1312 mm of rise."""
    slope = .41/1.312
    k = 1/math.sqrt(1+slope*slope)
    z = 6.04
    return (4.89-u, -57+1.02-(z-5.61)*slope + (d-slope*v)*k,
            z+(v+slope*d)*k)


def barrel(u,v,d):
    """80 arcade, R14_S_VaultBed03. Face row 4, stone 2, two chord planes."""
    r = 6.022772276024381  # surveyed intrados after the seeded bed offsets
    mid, step = .3779905665935216, .044627144623129805
    a = mid + v/r
    assert abs(u) < .248 and abs(v/r) < step-.001
    rho = r*cos(.5*step)/cos(abs(v/r)-.5*step)-d
    return rho*cos(a), -25.5585-u, -8.796753875968992+rho*sin(a)


def sites():
    # Code, motif, receiver, organic tilt, witness eye, field of view, caption.
    return [
        (2, 'Rinse', flat(-3.56,-27,13.86,0,1), -67, (-3.38,-26.11,14.58), 32, '池南回水'),
        (3, 'Bearing', flat(2.49,-32.2,9.94,0,-1), 16, (2.24,-33.32,9.58), 37, '挑台承压缝'),
        (4, 'Soot', flat(10,-56.39,10.39,-1,0), -6, (8.08,-56.69,9.58), 23, '炉肩烟痕'),
        (5, 'Chalk', flat(-6,-73.31,8.89,1,0), 82, (-5.18,-73.57,9.58), 32, '窗下粉线'),
        (7, 'Helix', drum(-124.5,5.5,72.6,8.96,[(90,2.2)]+
                          [(90+i,1.05) for i in (75,130,180,-130,-75,100,-100)]),
            -34, (.79,-120.42,9.58), 28, '上平台旋缝'),
        (8, 'Seal', drum(-105.5,12.5,37.25,.79,[(90,2.2),(-90,2.2)]),
            65, (9.31,-98.61,1.58), 32, '封门落灰'),
        (9, 'Flue', flue, 5, (4.77,-54.65,4.79), 20, '灶罩斜裂'),
        (10, 'Seep', drum(-60.5,2.4,53.7,4.82,[(90,1.7),(-90,1.8)]),
            -15, (.19,-58.95,4.78), 34, '井壁渗线'),
        (11, 'Runoff', flat(-8.43,-68,1.51,0,-1), 9, (-8.18,-69.08,1.58), 38, '檐沟雨线'),
        (12, 'Wick', flat(3.12,-28,.82,0,-1), -73, (3.55,-29.04,1.58), 27, '供台侧缝'),
        # 80 gate_arch: fourth offset course, j=4. Stay within a single ashlar.
        (13, 'Pressure', flat(3.05,-40.334,-7.55,0,1), 87, (3.26,-39.34,-7.42), 37, '闸拱压缝'),
        (14, 'Vault', barrel, 72, (4.23,-25.53,-7.41), 23, '旧拱倒悬'),
        (15, 'Spandrel', drum(-60.5,6.34,146.25,-3.25,
                              [(90+22.5*k,tau*6.6/16-.62) for k in range(16)]),
            22, (-4.10,-56.74,-3.92), 31, '墓环拱腋')
    ]


# Drawings in local wall coordinates. Each line is one continuous stroke.
# S damp sediment, F pale filament, V vessel, C tributary, L tension cord.
# M draped fascia, given as successive heights and two edge offsets, all cm.
DRAWINGS = {
    # Pool. The outer edge of the tide line leaves a low, elongated backwash.
    2: """
S -2 -22 .5  -1 -15 3  1 -10 6  -1 -3 8  2 4 4  2 13 3  5 21 .4
S -1 -4 3  -4 1 5  -5 8 2  -3 15 .4
F 2 -18 .3  3 -12 1.5  2 -7 2.7  1 -3 1.7  4 3 1  4 8 .4
F 2 -7 1  5 -4 1.4  6 2 .3
F -4 1 .4  -6 4 2  -6 10 1.1  -4 12 .3
V -3 -21 .5  -1 -15 3  .5 -10 5  -.5 -4 9  1 0 8  2 6 6  1 13 3  4 20 .4
V -.5 -4 4  -3 0 6  -4 6 4.2  -2 10 2  1 13 1
V 1 0 3  5 4 4  6 9 2  9 12 .4
C .5 -10 2.5  -3 -9 2  -5 -6 .9  -8 -5 .3
C -4 6 2  -7 8 1.6  -8 14 .4
C 1 13 1.7  -2 16 1  -3 20 .3
L -2 -16 .3  -2.1 -12 1.4  -1.5 -9 1  -1 -5 .4
L 4 3 .5  4.2 6 1.6  2.5 11 .5
L -5.9 9 .4  -5.2 13 1.4  -3 15 1.1  0 17 .4
M -4 -1 -.4   0 -3.1 1.2  4 -4.1 2.4  7 -3.9 1.8  10 -2 1  12 .1 .8
M -15 -1.6 -.9  -11 -2.6 .7  -9 -3.3 1  -6 -1.3 .2  -4 -.9 -.2
""",
    # Cantilever. Two diagonal stress trajectories join under a short spur.
    3: """
S -12 -16 .4  -7 -11 3  -2 -5 5  1 3 7  7 8 4  10 15 .4
S 1 3 3  0 9 4  -4 14 1  -6 20 .3
F -10 -15 .3  -3 -11 1.3  -1 -8 2.6  1 -2 1  5 0 .3
F -8 14 .4  -4 11 1.1  -2 6 2  1 3 1  2 -3 .3
F -2 6 1  -7 6 1.3  -11 10 .3
V -13 -16 .5  -8 -11 2  -4 -9 5.5  0 -3 7  1 2 9.5  6 7 6  8 12 4  12 17 .5
V -4 -9 4  2 -9 4.5  6 -6 3  13 -5 .4
V 1 2 6  -2 8 5.5  -3 12 3  -8 17 .5
V -3 12 3  2 11 2.5  6 7 1.6
C 8 12 2  6 16 1.7  7 20 .4
C 6 -6 1.2  8 -11 2.2  13 -14 .4
C 0 -3 2  -4 0 1.7  -10 1 .35
C -4 0 1.3  -6 -3 .8  -9 -4 .4
L -9 -13 .5  -5 -11 1.8  0 -10 1.2  3 -9 .4
L 2 3 .6  5 4 2  9 10 .4
M -9 -4 -3.2  -8 -3.7 2.9  -6 -2 6.2  -4 -.9 2.4  -2 -.2 .6
M 2 .4 1.2  5 -.8 4.6  7 -1.7 6  10 -2.8 3  11 -2.7 1.4  12 -3.6 -2.7
""",
    # Refectory. Two sooty verticals with a narrow split and a splayed foot.
    4: """
S -8 -17 .5  -4 -12 5  -3 -3 6  -4 4 3  -1 12 4  -3 22 .4
S 6 -19 .3  7 -14 2  4 -8 5  6 1 3  4 9 .4
F -10 -12 .4  -6 -9 1.6  -5 -5 2.3  -6 0 1  -5 5 .4
F 5 -15 .3  4 -8 1.7  2 -4 2.2  4 3 1.1  3 10 .4
F 4 3 1  7 7 1.3  7 13 .4
V -9 -20 .5  -7 -13 3  -3 -9 6  -2 -4 9  -3 3 8  0 11 4  -2 20 .3
V -2 -4 5  2 -1 6  5 5 5  4 11 3  6 17 .3
V 2 -1 4  3 -7 5  7 -12 3  8 -19 .4
V -3 3 3  -7 8 3.2  -8 15 .4
C -3 -9 2  -1 -14 1.4  -2 -19 .4
C 3 -7 2  8 -5 1.8  10 1 .4
C 0 11 2  2 15 1  2 20 .3
L -4 -10 .4  -4 -6 2  -4 2 1.5  -7 7 .4
L 6 -11 .5  6 -7 1.6  5 -1 .4
M -12 -6.6 -5.7  -9 -4.3 .4  -7 -3 3  -4 -2 2.3  -1 .6 1.7
M -2 .2 .9  2 -3 4.1  6 -2 5.4  9 -.4 4.6  11 -.3 2.5  13 .6 1.3
M 3 -3.4 -2.6  7 -6.5 -1.1  10 -7.6 -3  13 -8 -7.1
""",
    # Chalk caught beneath the sill. Offset parallel wipes, frayed on one side.
    5: """
S 2 -22 .5  1 -16 4  1 -11 7  0 -3 4  .4 2 6  -1 13 2  -1 21 .3
S -6 -13 .3  -5 -8 3  -4 -3 5  -6 5 2  -5 11 .4
F 4 -19 .4  3 -15 1.8  3 -8 1  2 -2 .35
F -7 -10 .3  -6 -4 1.1  -7 4 2.4  -5 9 1.3  -5 17 .3
F -7 4 1  -9 11 .7  -8 15 .3
V 1 -21 .4  1.5 -14 3  -.4 -7 7  0 -1 8  -1 5 6  -.5 13 2  -2 21 .4
V -.4 -7 4  -4 -4 5  -4.9 2 4  -3 8 3  -4 15 .4
V 0 -1 4  3 4 4.5  3 10 2.5  5 19 .4
V 3 4 2  5 -2 3  5 -10 .3
C -4 -4 1.8  -4 -11 1.7  -6 -17 .4
C -4.9 2 1.5  -8 5 1.2  -10 10 .3
C 3 10 1.4  6 13 2  9 18 .3
C 1.5 -14 2  -1 -17 1  -1 -21 .3
L 0 -8 .5  1 -4 1.5  2 2 1  2 8 .4
L -4 -5 .4  -5 -2 1.3  -6 2 .5
L 4 -15 .4  5.8 -11 1.8  6.5 -8 1.3  6 -3 .4
M -8 -.9 -.2  -5 -3.3 .3  0 -5 .2  3 -5 -.8  7 -3.7 -1.3  10 -3.3 -2.5
M -5 3.8 4.7  -2 2.4 5.4  1 .8 4.6  4 -.8 3.3  8 -.3 3.1  12 -.8 .1
""",

    # Upper turn. A long sweeping return curls counter to the stair treads.
    7: """
S -7 -19 .4 -1 -14 3 5 -9 5 6 -4 7 4 3 4 -1 8 2 -3 15 .5
S 6 -6 2 8 0 4 7 8 3 2 16 .3
F -8 -16 .4 -2 -13 1.7 5 -6 2.6 5 -1 1 3 3 .4
F -7 -3 .4 -7 3 1.5 -4 8 2 -5 14 1 -3 21 .3
F -4 8 .8 0 9 1.2 5 8 .4
V -8 -20 .4 -1 -15 3 4 -10 6 6 -4 9 4 2 8 -1 7 6 -3 13 4 1 21 .4
V 4 -10 4 -2 -9 4.5 -6 -5 3 -9 1 .4
V 4 2 5 5 8 5 3 13 4 0 19 1
V -1 7 3 -6 5 4 -8 1 2 -7 -4 1
C 6 -4 2 10 1 1.6 11 8 .4
C -3 13 2 -7 12 1 -10 14 .3
C 5 8 2 9 13 1 8 17 .4
C -2 -9 2 -6 -10 1.3 -11 -8 .4
L 5 -9 .5 7 -6 1.7 7 0 1.1 6 4 .5
L -2 7 .4 -1 10 1.7 -2 15 .4
L -5 -8 .4 -9 -5 1.6 -10 0 1.3 -8 4 .3
M -12 1.1 1.9 -10 -1.5 4.8 -8 -3 5.6 -5 .4 6 -2 3 6.2 1 3.9 4.8
M 2 3.6 4.6 6 -.8 5.4 9 -2.4 5 13 -3.4 3 16 -1.9 1.4 18 -.8 .1
M 1 -8.3 -7.4 4 -7.1 -3 6 -4.7 .3 8 -2.1 -1.2
""",
    # False threshold. Short displaced bed joints climbing in separate ledges.
    8: """
S 7 -19 .3 7 -12 3 3 -8 6 3 -3 4 -2 0 6 -3 9 3 -7 16 .4
S -4 -12 .3 -3 -6 2 -6 -2 4 -7 6 .4
F 8 -15 .3 8 -10 2 5 -6 1.5 5 -2 .5
F 1 -1 .4 -1 2 2.1 -1 8 1.1 -5 13 1.6 -5 20 .3
F -1 8 1 2 10 1.2 2 15 .4
V 7 -21 .5 6 -13 4 2 -8 7 2 -4 8 -3 1 9 -4 8 5 -8 13 3 -9 18 .4
V 2 -8 3 -3 -7 5 -7 -3 3 -8 4 .4
V -3 1 5 3 3 5.5 6 7 3 6 15 .4
V 3 3 2.5 5 -2 3 10 -6 .4
C 6 -13 2 1 -14 1.6 -3 -12 .4
C -4 8 2 -1 12 2.5 -2 18 .3
C -3 -7 1.5 -7 -9 1 -11 -8 .4
L -7 -3 .4 -6 2 1.4 -6 6 .4
L 2 3 .4 4 7 1.6 4 12 .4
L -6 -4 .3 -9 -3 1.5 -11 1 1.9 -11 5 .4
M -11 3.8 4.6 -8 -.9 2.6 -6 -4.5 2.3 -3 -7.2 1.6 0 -6 -1.7 3 -4.1 -3.2
M 0 -1.8 -.8 3 -3.9 3.5 6 -4 5.8 8 -4 3 10 -2.6 -.5 12 -1.3 -.6
""",
    # Hood. Three flames of soot coalescing in the draw of the flue.
    9: """
S -11 -16 .4 -6 -10 2 -6 -5 5 0 2 7 1 7 5 0 15 3 3 21 .3
S 11 -18 .3 8 -9 3 9 -5 5 4 3 4 5 12 .4
F -8 -13 .3 -9 -8 1.6 -6 0 2.1 -2 3 1.2 -3 9 .4
F 11 -10 .3 11 -4 1.3 6 2 2.4 5 8 1.3 7 15 .3
F -1 -19 .4 1 -14 1.6 0 -9 1 -2 -6 .3
V -2 -20 .4 0 -14 4 -2 -7 7 0 -1 10 3 5 8 1 13 4 4 21 .4
V 0 -1 6 -6 -4 5 -8 -11 3 -13 -16 .4
V 3 5 4 7 -2 6 6 -9 4 10 -16 .5
V -6 -4 2 -8 1 4 -5 6 2 -6 13 .4
V 7 -2 2.5 11 3 3 10 11 .4
C 1 13 2 -2 16 1.4 -3 20 .4
C -2 -7 2 -5 -13 1.5 -5 -18 .4
C 6 -9 2 4 -13 1.7 5 -17 .4
L -8 -10 .4 -7 -6 1.5 -3 -1 1 1 2 .4
L 6 -9 .4 8 -7 1.8 8 -2 1.2 7 1 .4
L 3 6 .4 2 11 1.6 3.5 16 1.9 6 19 .4
L -8 1 .3 -10 5 1.3 -9 8 .8 -6 12 .4
M -15 -9.7 -9 -11 -8.4 -5.8 -8 -7.6 -2 -4 -6.4 -1 -1 -2.3 .6 2 .8 1.8
M -13 6.8 7.6 -9 4 6.4 -6 2.8 6.5 -3 -.8 7.3 1 .9 5.6 5 2.4 3.4
M -4 -6.3 -5.6 -1 -8 .1 2 -8 -.9 6 -5.5 -4.4
""",
    # Tight stairwell. Fine falling runnel, carried across a single lateral crack.
    10: """
S -3 -22 .4 -1 -13 3 -3 -5 7 0 3 4 -.7 12 3 1 22 .4
S -12 3 .4 -6 5 3 0 3 4 8 6 2 12 11 .4
F -5 -16 .3 -5 -10 1.3 -4 -4 2.2 -3 5 1.3 -5 11 .4
F -10 6 .4 -5 5 1 0 5 2.4 6 7 1.4 10 12 .3
F 0 5 1 2 11 1.7 1 18 .4
V -2 -22 .4 -1 -15 3 -2 -8 5 -1 -2 8.5 1 4 10 -.5 12 4 1 21 .4
V 1 4 5 -5 3 4 -10 6 3 -14 6 .4
V 1 4 5 6 2 4 11 5 2 13 9 .4
V 6 2 3 5 -4 4.5 2 -10 3 3 -17 .3
C -5 3 2 -8 -1 1.7 -8 -8 .3
C 6 2 2 9 -1 1.7 10 -6 .3
C -.5 12 2 -4 15 1.4 -5 19 .4
L 4 -6 .5 6 -4 1.7 7 -.5 1.4 6 2 .4
L 10 5 .4 12 5 1.6 14 8 1 14 11 .3
L -1 -14 .4 0 -10 1.8 0 -6 .5
L -3 -12 .5 -3 -7 1.4 -2 -2 .4
M -14 1.5 2.3 -10 -.9 2.5 -7 -2.2 4 -2 -1 5.8 2 .4 6.3 4 .5 1.4
M 1 -7.4 -6.7 3 -6 .5 5 -3.9 1.2 9 -1.6 .3 12 -.9 -.1
""",

    # Courtyard. Rain separates into uneven drips as it leaves the coping.
    11: """
S -8 18 .4 -8 10 5 -5 6 7 -5 -2 4 -8 -8 2 -7 -19 .4
S -5 6 4 3 8 5 7 5 3 6 -4 2 9 -13 .4
F -10 15 .4 -10 8 1.7 -7 3 2.5 -7 -3 1.4 -10 -10 .3
F 6 10 .4 9 4 1.3 8 -2 2 10 -9 .4
F -1 7 1.5 1 2 1.8 0 -6 .4
V -7 19 .4 -6 14 3 -7 9 6 -4 5 9 -4 -2 7 -7 -9 4 -6 -19 .4
V -4 5 4 2 9 6 6 5 5 5 -2 3 8 -14 .4
V 2 9 3 2 3 4 .2 -2 3 2 -10 .4
V -7 -9 3 -10 -8 2 -13 -12 .4
C -7 9 2 -11 6 1.4 -13 0 .3
C 6 5 2 10 9 1.5 11 15 .4
C -4 -2 2 -3 -9 2 -4 -15 .4
C 2 9 1 -1 13 2 1 17 .4
L -5 8 .5 -2 10 1.5 2 10 .4
L 6 4 .4 7 -2 1.3 7 -7 .4
M -11 -7 -6.2 -7 -6.5 -3.2 -2 -4.4 .3 4 -4.7 2.5 7 -5 2.4 9 .8 2.3
M -6 5.4 6.3 -1 3 5.6 3 1.8 6.8 6 2 5.9 9 1.9 2.8
""",
    # Depository. A seam of capillary bridges like wicking through folded cloth.
    12: """
S -4 -21 .4 -6 -14 3 -2 -8 6 -3 0 6 1 8 5 0 18 .4
S 2 -17 .4 1 -10 2 5 -5 4 4 4 2 8 11 .4
F -6 -17 .4 -7 -12 1.8 -3 -7 2.3 -4 -1 1.6 -2 4 .4
F 2 -10 .4 5 -6 1.8 6 0 1 4 7 2.5 5 14 .3
F 4 7 1 0 13 1.6 -4 15 .4
V -5 -21 .5 -4 -14 4 -1 -8 7 -3 -2 8 .5 6 7 0 12 4 3 21 .4
V -4 -14 3 1 -13 5 4 -7 4 3 -3 5 -1 2 4
V -3 -2 4 1 -4 5 5 0 4 5 7 3 0 12 1
V .5 6 4 -5 8 4 -6 14 2 -10 17 .3
C 1 -13 2 5 -15 1.4 7 -18 .3
C -3 -2 2 -8 0 2 -10 4 .4
C 5 7 2 7 11 1.7 10 13 .3
L -2 -8 .4 -4 -5 1.5 -4 1 .4
L 3 -11 .4 5 -7 1.3 4 -2 .4
L 1 6 .4 -2 10 1.3 -4 13 .4
L -3 1 .4 -7 4 2 -8 8 .9 -6 12 .4
M -14 -4.2 -3.4 -12 -3.2 2 -7 -1.5 4.7 -4 -2.7 3.8 -2 -3.3 1.8 1 -2 -.7
M 0 3.9 4.9 3 -1.3 5.5 7 .1 5.3 10 -.3 2.7 12 -.4 .4
M 6 -.1 .6 9 -5.9 .7 11 -6.1 -1.9 14 -6.3 -5.5
""",
    # Weir. Confined to the single face stone. A compressed double fault.
    13: """
S -1 -22 .3 -1 -15 3 -3 -9 6 -1 -1 8 -2 5 4 0 13 3 0 22 .4
S 8 -12 .3 5 -7 3 6 3 4 4 9 .3
F -4 -18 .4 -5 -13 1.5 -4 -5 2.1 -5 0 1 -4 9 .4
F 6 -11 .4 7 -7 1.8 7 0 1.3 4 7 2.3 5 13 .4
F -2 6 .5 -5 11 1.4 -6 18 .4
V -2 -22 .4 -.5 -14 5 -2 -8 7 -1 -1 10 -2 6 8 1 14 4 0 22 .4
V -2 -8 5 2 -10 5 5 -6 6 5 2 5 1 7 4 1 14 2
V -1 -1 4 -6 -4 5 -7 -10 3 -10 -14 .4
V -2 6 4 -6 4 4 -8 9 2 -8 15 .4
C 5 2 2.5 8 8 2 9 14 .4
C 2 -10 2 3 -15 1.5 7 -19 .4
C -6 -4 2 -8 -1 1.4 -10 0 .4
L 3 -9 .4 3 -4 1.5 4 0 .4
L 0 7 .4 2.5 11 1.8 3 16 .4
L 2 -14 .4 4 -12 1.8 7 -12 1 9 -9 .3
M -11 .4 1.1 -9 -2.1 4 -5 -1.8 5.9 1 -1.5 5.5 5 -2.4 2.7 10 -.8 1.4 13 .3 1.2
M -11 -7.5 -6.7 -8 -7.4 -3 -4 -6.3 -1 -.5 -1.5 -.6
M 2 -3 -2 4 -6.6 -1 7 -7.7 -1.1 10 -8.4 -7.4
""",
    # Drain. An inverted scallop drains into two pendant points.
    14: """
S -2 -21 .4 3 -13 4 2 -6 7 -5 1 5 -6 7 4 -1 14 3 0 22 .4
S -7 -12 .4 -4 -6 4 -8 2 3 -10 9 .4
F 2 -17 .4 5 -11 1.6 4 -6 2 0 0 1.6 1 4 .4
F -8 0 .4 -8 6 2.4 -5 11 1.7 -2 14 1 0 19 .3
F -5 11 1.4 -6 16 1.3 -4 20 .4
V -2 -22 .4 2 -15 4 3 -9 6 0 -4 10 -5 1 8 -5 8 7 -1 14 4 1 22 .4
V 0 -4 5 -4 -7 6 -8 -5 4 -10 2 .4
V -5 8 5 1 8 5 6 4 4 7 -4 .4
V 1 8 4 5 12 3 6 19 .3
C 2 -15 2 -3 -14 2 -8 -16 .4
C -4 -7 2 -5 -11 1.8 -9 -13 .4
C -5 1 2 -8 4 2 -11 12 .3
C 6 4 2 10 9 1.7 10 14 .4
L -1 -5 .5 -4 -9 1.9 -8 -10 1 -11 -8 .4
L -5 7 .4 -2 12 2 2 14 1.7 4 18 .4
L 5 10 .4 8 12 1.6 10 17 .4
L 5 -6 .4 6 -10 1.8 4 -14 1.3 1 -16 .4
M -11 2.3 3.1 -8 -2.1 3.5 -6 -7.6 1.9 -4 -9.1 -.1 0 -10.1 -4.4 2 -8 -5.5 4 -6.3 -5.4
M -1 5.7 6.5 3 1.1 7 6 -5.2 4.7 8 -5.6 1.6 11 -3.7 -1 13 -2.1 -1.3
""",
    # Crypt. A fan that opens from a knot beneath the courses of the ring vault.
    15: """
S -2 -16 .4 -.5 -9 4 -2 -2 7 -6 4 5 -12 7 2 -15 12 .3
S -1 -3 3 3 4 6 9 8 3 12 15 .4
F -4 -12 .4 -4 -7 1.7 -4 0 2 -8 5 1.2 -14 7 .3
F 1 -5 .4 6 2 2.4 12 6 1.6 16 11 .4
F 6 2 1 10 1 1.2 16 4 .4
V -.5 -18 .4 .5 -11 4 -1 -5 8 0 1 10 5 7 7 10 10 4 13 17 .4
V -1 -5 5 -5 1 6 -10 4 4 -16 10 .4
V 0 1 6 -2 8 5 -7 13 3 -9 19 .3
V 5 7 4 3 14 4 6 20 .4
V -1 -5 4 5 -3 5 11 3 3 18 5 .4
C -5 1 2 -10 -1 2 -15 0 .4
C -2 8 2 -2 14 1.5 -4 19 .4
C 5 -3 2 8 -7 1.7 14 -8 .4
C 10 10 2 14 9 1.5 18 12 .4
L -6 2 .4 -8 6 1.6 -12 9 .4
L 3 6 .4 6 10 2 9 14 .4
L -2 -9 .4 -2 -5 1.5 -6 2 .5
M -5 -1.5 -.7 -2 -3.8 -.6 1 -5.3 .5 4 -10.4 -.4 7 -8.2 -1.6 11 -6.2 -4.5 13 -7.3 -6.5
M -5 -1 -.2 -3 -1.3 5.4 1 -.4 9.6 4 2 11.8 7 4.6 6.3
M 2 -.6 .2 6 -1.9 4.7 9 -2.3 4.9 13 1.3 3.4 15 2.8 3.7
"""
}


def cameras():
    return {f'R{n:02d}': dict(eye=list(eye), aim=[round(x, 6) for x in project(0,0,0)],
                            vfov=fov, title=title)
            for n, _, project, _, eye, fov, title in sites()}


def verify(room, objects, anchor):
    expected = {(2, 'Membrane'), (3, 'Fibre'), (4, 'Vein'), (4, 'Membrane'), (4, 'Fibre')}
    assert len(objects) == 5
    triangles = 0
    for obj in objects:
        assert re.fullmatch(room + '_D[234]_[A-Za-z]+', obj.name) and len(obj.name) <= 55
        assert obj.type == 'MESH' and obj.parent is None and min(obj.scale) > 0
        mesh = obj.data
        assert len(mesh.materials) == 1 and len(mesh.uv_layers) == 2
        tag = int(obj.name[5]), mesh.materials[0].name
        expected.remove(tag)
        assert obj.name.endswith(tag[1])
        vertices = np.empty(3*len(mesh.vertices), dtype=np.float32)
        mesh.vertices.foreach_get('co', vertices)
        assert np.isfinite(vertices).all()
        assert np.max(np.abs(vertices.reshape(-1, 3)+obj.location[:]-np.array(anchor))) < .31
        for layer in mesh.uv_layers:
            uv = np.empty(len(mesh.loops)*2, dtype=np.float32)
            layer.data.foreach_get('uv', uv)
            assert np.isfinite(uv).all()
            if layer.name == 'UVMap':
                assert (uv[::2].max() < 0 if tag[0]==2 else uv[::2].min() >= 0)
            else:
                assert uv[::2].min() >= 0 and uv[::2].max() <= 1
        mesh.calc_loop_triangles()
        tri = mesh.loop_triangles
        assert tri and min(t.area for t in tri) > 1e-11, obj.name
        assert min(v.normal.length for v in mesh.vertices) > .99, obj.name
        assert min(f.normal.length for f in mesh.polygons) > .99, obj.name
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
            assert bm.calc_volume(signed=True) > 0, obj.name
        finally:
            bm.free()
        triangles += len(tri)
    assert not expected
    return triangles


def build():
    assert set(DRAWINGS) == {n for n, *_ in sites()} == set(range(2,16))-{6}
    counts = {}
    for n, name, project, tilt, *_ in sites():
        room = f'R{n:02d}'
        patch = Patch(room, name, project, n*1.771, tilt)
        strokes = dict(S=patch.stain, F=patch.silk, V=patch.vein,
                       C=patch.capillary, L=patch.cord, M=patch.sheet)
        for line in DRAWINGS[n].strip().splitlines():
            key, *values = line.split()
            assert len(values)%3 == 0 and len(values) >= 9
            floats = iter(map(float, values))
            strokes[key](*zip(floats, floats, floats))
        counts[room] = verify(room, patch.finish(), project(0,0,0))
    bpy.context.view_layer.update()
    assert len(counts) == 13 and sum(counts.values()) < 160000, counts
    print('M7 / 71', sum(counts.values()), 'triangles', counts)
