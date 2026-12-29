"""V0.2 / 11. Fixed masonry growth, compiled as cumulative D2..4 mesh groups.
No scene reset, exports, lighting, dependencies on other modules or external art.
Design knots on the unrolled surface are (right cm, up cm, half-width mm).
UV0 carries signed transverse position and arclength, see EnvironmentTissue.shader.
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


def south(x, z, d):
    # The wall face is at -118.0, not at the glazing or the centre of the panel.
    assert abs(x) < 1.40 and 8.74 < 9.05+z < 12.15
    return (-3.39-x, -118+d, 9.05+z)


def shaft(x, y, base_angle, turn, z0):
    """An exposed flute of the existing nave pier, between fillet and collar."""
    r, sides = .17*1.15, 14
    origin = .52+.42*r
    cx, cy = x+origin*cos(base_angle), y+origin*sin(base_angle)

    def project(u, z, d):
        a = turn+u/r
        t = base_angle+a
        delta = (a % (tau/sides))-pi/sides
        rho = r*cos(pi/sides)/cos(delta)+d
        assert .695 < abs(a) < 1.70 and (
            9.06 < z0+z < 10.94 or 11.18 < z0+z < 13.03), (a, z0+z)
        return (cx+rho*cos(t), cy+rho*sin(t), z0+z)
    return project


def interpolate(knots, spacing):
    """Chord-length Hermite interpolation with eased width changes at forks."""
    points = np.array(knots, dtype=float)*(.01, .01, .001)
    step = np.linalg.norm(np.diff(points[:, :2], axis=0), axis=1)
    slope = np.diff(points[:, :2], axis=0)/step[:, None]
    velocity = np.vstack((slope[0], (slope[1:]+slope[:-1])/2, slope[-1]))
    rows = []
    for i, length in enumerate(step):
        m = max(3, math.ceil(length/spacing))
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
        self.xyz, self.uv, self.faces, self.starts = [], [], [], []

    def add(self, rows, uv):
        count, sides = len(rows), len(rows[0])
        start = len(self.xyz)
        self.starts.append((start, len(self.faces)))
        for row in rows:
            self.xyz.extend(row)
        self.uv.extend(uv)
        for i in range(count-1):
            a = start+i*sides
            for j in range(sides):
                p, q = a+j, a+(j+1) % sides
                self.faces.append((p, q, q+sides, p+sides))
        # Planar section caps lie under the stone or within the parent vessel.
        last = start+(count-1)*sides
        self.faces.extend([tuple(reversed(range(start, start+sides))),
                           tuple(range(last, last+sides))])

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
        for _, n in self.starts:
            if n:
                mesh.polygons[n-1].use_smooth = mesh.polygons[n-2].use_smooth = False
        mesh.polygons[-1].use_smooth = mesh.polygons[-2].use_smooth = False
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = origin
        bpy.context.scene.collection.objects.link(obj)
        return obj


class Patch:
    def __init__(self, room, name, project, seed, sx=1., radial=1.):
        self.room, self.name, self.project = room, name, project
        self.phase, self.sx, self.radial = seed, sx, radial
        self.batches = defaultdict(Shells)
        self.channels = []

    def trace(self, kind, knots, spacing, sides, stage):
        """Grow up from a buried foot, with longitudinal tension and a scalloped lip."""
        phase = self.phase
        self.phase += 2.399963
        mark = stage == 2
        p = interpolate([(x*self.sx, y, w*self.radial) for x, y, w in knots], spacing)
        path = p[:, :2]
        length = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        # Taper high-frequency wander before the attachment points. Leave all knots in place.
        wave = .00091*np.sin(43*length+phase)+.00048*np.cos(94*length+phase*.41)
        if mark:
            wave *= .26
        fade = np.minimum(1., np.minimum(length, length[-1]-length)*20)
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
            f = .082*sin(17*s+phase)+.051*sin(42*s+phase*.71)+.033*cos(79*s-phase)
            r = radius*(1+f)
            row = []
            for side, crown in cross:
                flute = sin(11*side+phase+4*s)+.46*cos(22*side+3*s)
                if mark:
                    # Shallow dendritic mineral stain. No displacement at D2.
                    height = .00128*crown+.00026
                    extent = r*(1+.155*sin(32*s+3*side+phase))
                else:
                    # Broader contact than a circular tube. Tension tucks each tip into stone.
                    height = r*(.73*crown+.245+.052*flute*max(0, crown))
                    extent = r*(1+.052*cos(4*side+phase+16*s))
                edge = min(1., min(s, length[-1]-s)/(.008+radius))
                if mark or radius < .002:
                    height = height*(.19+.81*edge) - .00185*(1-edge)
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
                weight *= min(1., r/(.005 if kind == 'Fibre' else .018))*edge
                uv.append((u-2 if mark else u, s+(phase*.379 % 1), weight, crown))
            rows.append(row)
        self.batches[stage, kind].add(rows, uv)
        if kind == 'Vein' and p[:, 2].max() >= .003:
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
            scatter = .0035+1.24*(a[:, 2]+t*dr)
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
            n = max(2, math.ceil(dz/.021))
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
        cross = [(cos(j*pi/14), sin(j*pi/14)) for j in range(15)]
        cross += [(-.68, -.8), (0., -1.), (.68, -.8)]
        for z, left, right in edge_rows:
            s = z-pins[0, 0]
            edge = min(1., min(s, pins[-1, 0]-z)/.045)
            half = (right-left)*.5
            assert half > .001
            taper = min(1., half/.031)
            row = []
            for side, crown in cross:
                u = .5 + .5*side
                x = .5*(left+right)-half*side
                x += edge*min(.0029, .06*half)*sin(59*s + phase + 2*side)
                if crown >= 0:
                    pleat = sin(12*side+2.7*s+phase)+.36*cos(22*side-6.4*s+phase)
                    tension = sin(8.5*s+phase+3*side)
                    # The wet lip rises beside the vessel and falls away at its tip.
                    d = .0061+.0042*abs(side)+.0021*pleat+.0018*tension
                    d *= crown*(.24+.76*edge)*(.26+.74*taper)
                    d -= .0012+.0027*(1-edge)
                else:
                    d = -.0012+.0065*crown-.0027*(1-edge)
                samples.append((x,z))
                row.append(self.project(x, z, d))
                # Width limits the stroke on the narrow ends of a fold.
                weight = max(0.,crown)*edge*edge*taper*taper*(.81+.18*cos(6*side+phase))
                uv.append((u, s+phase*.379 % 1, weight, crown))
            rows.append(row)
        self.transmission(uv, samples)
        self.batches[4, 'Membrane'].add(rows, uv)

    def stain(self, *knots):
        self.trace('Membrane', knots, .029, 8, 2)

    def silk(self, *knots):
        self.trace('Fibre', knots, .018, 8, 3)

    def vein(self, *knots):
        r = max(p[2] for p in knots)
        # Expose a little more of the smaller tributaries through the fascia.
        if r < 15:
            knots = [(x,y,w*1.18) for x,y,w in knots]
        self.trace('Vein', knots, .015 if r > 11 else .018,
                   16 if r > 18 else 12 if r > 8 else 8, 4)

    def capillary(self, *knots):
        # Small cross-links close the open forks. Lowest section density, no extra batch.
        self.trace('Vein', knots, .020, 6, 4)

    def cord(self, *knots):
        self.trace('Fibre', knots, .018, 8, 4)

    def finish(self):
        return [batch.emit(f'{self.room}_D{stage}_{self.name}{kind}', kind)
                for (stage, kind), batch in sorted(self.batches.items())]


# R01: two small colonies. Local axes are screen-right, up and into the room.
# Sample the actual chord planes rather than the ideal surface of revolution.
def wood_faces():
    """02 South, door-side fold on the east leaf of the fixed dado."""
    r = 7.5
    left, right = 1.244, r*pi/8-.218
    pitch = (right-left-.09)*.5
    mid = left+.045+pitch*.5
    width = pitch*.5-.097
    sections = [(-1,.054)]
    for k in range(5):
        for t, d in ((.08,.054),(.39,.070),(.56,.069),(.86,.054)):
            sections.append((-1+2*(k+t)/5, d))
    sections.append((1,.054))

    def chords(samples, z0, bottom, top):
        # Decreasing u on the south wall is viewer's right.
        verts = [((r-d)*sin(u/r), -8.5-(r-d)*cos(u/r)) for u,d in samples]
        marks = [u for u,d in samples]

        def project(x,z,d):
            u = mid-x
            j = bisect_right(marks,u)
            assert 0 < j < len(marks) and bottom < z0+z < top, (u,z0+z)
            a = (u-marks[j-1])/(marks[j]-marks[j-1])
            p, q = verts[j-1], verts[j]
            return (p[0]+a*(q[0]-p[0])-d*sin(u/r),
                    p[1]+a*(q[1]-p[1])+d*cos(u/r), 13+z0+z)
        return project

    def course(a,b,depth,z0,bottom,top):
        n = max(1,round((b-a)/.207))
        return chords([(a+(b-a)*i/n,depth) for i in range(n+1)],z0,bottom,top)

    # Piece.loft negates depth before the south bay's half-turn. The east
    # return is the negative-u member, including the handed fluting.
    fold = chords([(mid-width*t,d) for t,d in reversed(sections)],1.012,.800,1.243)
    # The ashlar and timber have different facet spacing and a recessed joint.
    stone = course(left+.002,right-.002,.084,.560,.554,.571)
    oak = course(left,right,.101,.594,.581,.610)
    return fold, stone, oak


def pier_faces():
    """03 north-east bundled pier at 67.5 degrees. Front rib, core and base."""
    a = 3*pi/8
    ca, sa = cos(a), sin(a)
    cx, cy = 7.376*ca, -8.5+7.376*sa
    def axes(x,y,h):
        return cx+sa*x-ca*y, cy-ca*x-sa*y, 13+h

    def polygon(n,phase):
        # turned() uses Z.orthogonal(), whose azimuth in Blender 5.3 is pi/4.
        rays = []
        for j in range(n):
            angle = pi/4+phase+tau*(j+.5)/n-a
            if cos(angle)<-1e-6:
                rays.append((cos(pi/n)/-cos(angle), -sin(angle)/cos(angle)))
        return rays

    core, rib = polygon(28,a), polygon(14,0.)
    def flute_face(x,z,d):
        h = .796+z
        assert .571 < h < 1.235 and abs(x)<.118, (x,h)
        r = .174-.002*(h-.536)/.714
        front = min(r*b+x*m for b,m in core)
        small = .066*(1-.15*(h-.555)/4.65)
        if abs(x)<.066:
            front = max(front,.12+min(small*b+x*m for b,m in rib))
        return axes(x,front+d,h)

    def base(x,z,d):
        # Seat below the shaft. Stay below the bronze collar and above the bead.
        h = .382+z
        assert .35<h<.428 and abs(x)<.268, (x,h)
        ledge = [(.349,.255),(.370,.266),(.390,.266),(.415,.254),(.430,.215)]
        i = bisect_right(ledge,(h,1))
        h0, r0 = ledge[i-1]
        h1, r1 = ledge[i]
        r = r0+(r1-r0)*(h-h0)/(h1-h0)
        theta = x/.266
        delta = (a+pi+theta-pi/4)%(tau/24)-pi/24
        rho = r*cos(pi/24)/cos(delta)+d
        return axes(rho*sin(theta),rho*cos(theta),h)

    return flute_face, base


class MineralShells(Shells):
    def __init__(self):
        super().__init__()
        self.crowns = []
        self.sharp_caps = []

    def add(self, rows, uv):
        # The fluted ends can be fractions of a millimetre across. Avoid
        # near-collinear triangles when importing a pinched cap.
        super().add(rows, uv)
        rims = self.faces[-2:]
        del self.faces[-2:]
        n = len(rows[0])
        for end, rim in zip((0,len(rows)-1),rims):
            mid = len(self.xyz)
            self.xyz.append(tuple(np.mean([rows[end][0],rows[end][n-3]],axis=0)))
            u,v,_,_ = uv[end*n]
            self.uv.append((.5 if u>=0 else -1.5,v,0.,0.))
            for x,y in zip(rim,rim[1:]+rim[:1]):
                self.sharp_caps.append(len(self.faces))
                self.faces.append((x,y,mid))

    def dome(self,rows,uv,tip,channels):
        """Round off the moving crown with a smooth fan, not a flat split cap."""
        super().add(rows,uv)
        rim = self.faces.pop()
        buried = self.faces.pop()
        k = len(self.xyz)
        self.xyz.append(tip)
        self.uv.append(channels)
        for v,w in zip(rim,rim[1:]+rim[:1]):
            self.faces.append((v,w,k))
        self.crowns.append(len(self.faces)-1)
        self.faces.append(buried)

    def emit(self,name,key):
        o = super().emit(name,key)
        # Shells emits two sharp caps per strip. Only the back is sharp here.
        for i in self.sharp_caps:
            o.data.polygons[i].use_smooth = False
        for i in self.crowns:
            o.data.polygons[i].use_smooth = True
        o.data.update()
        return o


class Accretion(Patch):
    """Fixed seats for layered scale, mineral fringes and mobile nacre."""
    def __init__(self,*args):
        super().__init__(*args)
        self.batches = defaultdict(MineralShells)

    def line(self, stage, kind, step, sides, path, lift=1., pulse=1.):
        surface = self.project
        self.project = lambda x,z,d: surface(x,z,d*lift if d>0 else d)
        batch = self.batches[stage,kind]
        start = len(batch.uv)
        self.trace(kind,path,step,sides,stage)
        self.project = surface
        for i in range(start,len(batch.uv)):
            u,v,w,h = batch.uv[i]
            batch.uv[i] = (u,v,w*pulse,h)

    def tide(self, *path):
        self.line(2,'Membrane',.008,8,path,.67,0.)

    def hair(self, *path):
        self.line(2,'Membrane',.0065,6,path,.32,0.)

    def split(self, *path):
        self.line(3,'Vein',.0055,10,path,.83,.54)

    def rind(self, *path):
        self.line(3,'Fibre',.0058,10,path,.74,.62)

    def vein(self, *path):
        self.line(4,'Vein',.0048,14,path)

    def capillary(self, *path):
        self.line(4,'Vein',.0045,8,path)

    def cord(self, *path):
        self.line(4,'Fibre',.0046,8,path)

    def deposit(self, stage, x, z, length, breadth, rise, tilt):
        """A flattened asymmetric nodule. Coordinates in cm, radii/rise in mm.
        A buried cutting edge, low terrace and a travelling lip distinguish
        the scales from a trail of spheres. The smaller chips use fewer rings.
        """
        phase = self.phase
        self.phase += 2.399963
        ca, sa = cos(math.radians(tilt)), sin(math.radians(tilt))
        x, z, a, b, h = x*.01, z*.01, length*.001, breadth*.001, rise*.001
        pearl = stage == 4
        kind = 'Membrane' if pearl else 'Fibre'
        n = (20 if length>=19 else 16 if length>=10 else 12) if pearl else (
            16 if length>=16 else 12 if length>=8 else 9)
        # radius, height relative to crown, longitudinal bias. The high side
        # is compressed and the opposite rim feathers out along the grain.
        if pearl:
            profile = [(.86,-.36,0),(1,-.06,0),(.992,.13,.006),(.94,.34,.035),
                       (.81,.57,.088),(.66,.74,.126),(.47,.89,.158),
                       (.28,.966,.182),(.113,.996,.19)]
        else:
            profile = [(.86,-.40,0),(1,-.09,0),(.98,.24,0),(.91,.34,.012),
                       (.77,.39,.028),(.71,.68,.06),(.43,.91,.14),(.18,1,.168)]
        if length<10:
            profile = [profile[i] for i in (0,1,3,5,-2,-1)]
        rows, uv = [], []
        # Fade out substrate corners towards the crown. A thin wet skin
        # bridges a crease rather than inheriting every angle of the wood.
        def seat(s,t,d=0.):
            return np.array(self.project(x+ca*a*s-sa*b*t,z+sa*a*s+ca*b*t,d))
        along = (seat(.62,0)-seat(-.62,0))/1.24
        across = (seat(0,.62)-seat(0,-.62))/1.24

        def curved(s,t,d,blend):
            contact = seat(s,t,d)
            plane = seat(0,0,d)+s*along+t*across
            return tuple(contact+(plane-contact)*blend)

        for r, height, bias in profile:
            row = []
            for j in range(n):
                t = tau*j/n
                f = (.064 if pearl else .112)*(sin(3*t+phase)+.46*cos(5*t-phase))
                q = r*(1+f)
                u = q*cos(t)+bias
                v = q*sin(t)*(1+.186*cos(t))+.115*u*u
                edge = max(0.,height)
                detail = (.045 if pearl else .122)*(sin(4*t+phase)+.5*sin(7*t))
                depth = height*max(h,.005) if height<0 else h*height*(1+r**3*detail)
                row.append(curved(u,v,depth,edge*edge))
                # Shade the compressed rim with a fine off-centre line, leave
                # the broad top clear for the existing moving wet reflection.
                mask = .58*math.exp(-38*(v-.25+.27*u+.13*sin(4*u+phase))**2)
                weight = edge*(.89 if pearl else .24)*min(1.,h/.010)
                uv.append((max(.008,min(.992,.49+.391*v)),phase*.127%1+a*u,
                           weight,mask if pearl and height>=0 else height))
            rows.append(row)
        u, v = bias, .115*bias*bias
        tip = curved(u,v,h*(1.005 if pearl else 1.015),1.)
        mask = .58*math.exp(-38*(v-.25+.27*u+.13*sin(4*u+phase))**2)
        tip_weight = (.89 if pearl else .24)*min(1.,h/.010)
        channels = (.49+.391*v,phase*.127%1+a*u,tip_weight,mask if pearl else 1.)
        self.batches[stage,kind].dome(rows,uv,tip,channels)

    def scales(self,*specs):
        for spec in specs:
            self.deposit(3,*spec)

    def nacre(self,*specs):
        for spec in specs:
            self.deposit(4,*spec)


def door_joint():
    """A waterline by the door, fed by the low channels of two adjacent folds."""
    fold, stone, oak = wood_faces()
    p = Accretion('R01','DoorGrain',fold,1.74)
    p.tide((-5.7,-20,.4),(-5.4,-14,3),(-4.2,-9,8),(-4.6,-3,9),
           (-3.9,4,5),(-4.3,12,2),(-3.1,18,.4))
    p.tide((-4,-8,3),(-.5,-6,6),(4,-8,7),(6,-4,3),(5,3,.6))
    p.hair((-6,-16,.4),(-6.6,-9,1.2),(-6,-4,.8),(-7,1,.3))
    p.hair((4,-8,.5),(4.3,-13,1.5),(3,-18,.4))
    p.hair((-4,6,.4),(-2,9,1.1),(-1.4,16,.3))

    # Thin delamination along the grain. The pale margins split before the vein.
    p.split((-5.2,-17,.5),(-5,-11,2),(-4.1,-7,3.4),(-4.6,-2,2.8),
            (-4,4,2),(-4.4,10,.4))
    p.split((-4.1,-7,1.4),(0,-5,2.2),(4.3,-7,1.1),(7,-4,.4))
    # Both tapered ends bury into the unbroken tide. Keep the original phase
    # for all subsequent deposits, including the lower rails.
    p.rind((-5,-11,.6),(-6.2,-7,2.5),(-5.9,-3.5,3),(-5.18,-2,2.9),(-4.96,-1.14,.4))
    next_phase = p.phase
    p.rind((-5.02,-1.56,.4),(-5.03,-.6,2.9),(-5.58,.74,2.6),(-6.2,3,.4))
    p.phase = next_phase
    p.rind((4,-14,.4),(5.3,-10,1.2),(5,-5,2.8),(4.4,-2,.4))
    p.scales((-5.4,-8.5,21,7,4.6,69),(-3.9,-6,17,9,5.1,56),
             (-5.4,-3.4,15,4,4.2,86),(-4.3,1,13,4,3.7,76),
             (-4.4,2.6,6,3,2.3,91),(-1.8,-5.5,13,5,3.3,18),
             (3.9,-7.6,16,6.5,4.1,-36),(5.1,-5.5,9,4,3.4,78))

    # A gathered knot with a small secondary wick offset into the next hollow.
    p.vein((-5.4,-19,.45),(-4,-13,2.5),(-3.4,-9,5),(-4.2,-5,6.8),
           (-3.5,1,4.5),(-5,6,3),(-4.4,12,2),(-5.3,19,.4))
    p.vein((-4.2,-5,3),(-1.4,-3,4.5),(2,-4,3.8),(4.7,-7,4),
           (6.3,-8,2.4),(9,-7,.4))
    p.capillary((-3.4,-9,2),(-1,-10,1.9),(1.5,-8,1.1),(4.7,-7,.4))
    p.capillary((-4.2,-5,2.3),(-7,-5,1.4),(-10,-2,.4))
    p.capillary((-3.5,1,2),(-1.4,5,1.6),(-2,8,.35))
    p.capillary((4.7,-7,1.8),(3.7,-3,2.2),(5,1,1),(4.5,6,.35))
    p.cord((-5,-14,.4),(-6.8,-9,1.5),(-6.3,-5,2.1),(-7.4,-1,.4))
    p.cord((-3.8,2,.5),(-3.2,6,1.3),(-4,11,.45))
    p.cord((2,-4,.45),(5,-4,1.4),(6.5,-1,1),(6.3,3,.4))
    p.nacre((-4.1,-7.9,22,11,11.5,64),(-5.4,-5.6,15,8,8.3,79),
            (-3.5,-4.1,21,12,13.8,43),(-2.3,-2.4,11,5,6.8,20),
            (-4.5,-.6,16,2.3,4.1,88),(-5.2,.6,7,4,4.7,33),
            (-1.2,-4.1,9,4.7,5.7,-23),(3.6,-6.1,16,7,8.4,-48),
            (4.9,-7.7,8,4,5,-12),(4.9,-9,4.2,2.7,3.2,72),
            (-4.9,-11,7,4,4.4,81),(-5,-12.1,3.5,2,2.1,68))

    # Capillary break at each change of material. No sheet across the rebates.
    p.project = oak
    p.tide((-16,.35,.4),(-10,.25,3),(-5,-.12,5),(-1,.24,3),(6,.15,.4))
    p.rind((-11,.3,.4),(-7,-.1,1.6),(-4,.12,2.3),(1,0,.4))
    p.scales((-7.9,.15,10,3.9,3.3,-9),(-5.8,.05,12,5.5,4.2,6))
    p.capillary((-8,.1,.4),(-5,.37,1.8),(-1,.26,1.1),(4,.48,.4))
    p.nacre((-5.1,-.14,13,5.5,6.6,4),(-3,.14,6.7,3.5,3.6,-15))
    p.project = stone
    p.hair((-14,.45,.35),(-7,.27,1.2),(-2,.5,1.1),(6,.2,.4))
    p.scales((-6,.16,9,3,3.3,6),(-4,.2,6,2,2,-8))
    p.nacre((-8,.2,10,4.1,4.7,2),(-6.6,.3,4,2.6,2.8,5))
    return p.finish()


def bed_joint():
    """Broader compression fan along the pier foot, rising in the fluted joint."""
    flute_face, seat = pier_faces()
    p = Accretion('R01','PierSeam',flute_face,3.13)
    # The two dark hollows drain into the stone. Keep the centre rib legible.
    p.tide((-8,-20,.5),(-5,-16,5),(-4,-10,8),(-3.6,-4,10),
           (-5,4,6),(-4.5,13,4),(-6,24,.4))
    p.tide((-3.6,-4,3),(-1,-7,8),(3,-9,7),(4.7,-5,5),(4.3,6,.3))
    p.hair((-9,-14,.4),(-7,-10,1.6),(-7.4,-3,1.2),(-6,2,.4))
    p.hair((4,-4,.4),(6,3,1.6),(5,7,.8),(7,14,.3))

    p.rind((-7.9,-16,.5),(-5.8,-11,3.4),(-6,-7,4),(-5,-1,2.1),(-6,5,.4))
    p.rind((3,-9,.4),(5,-6,3.3),(5.8,-2,2.7),(5,1,.4))
    p.split((-4.6,-18,.5),(-3.2,-11,2.7),(-4.5,-5,4),(-3.6,3,2),
            (-5,11,1.8),(-4,18,.4))
    p.split((-4.5,-5,2),(-1,-6,2.5),(2,-10,1.7),(5,-13,.4))
    p.scales((-5.8,-11.4,21,9,5.4,53),(-4.7,-8,22,11,6.3,72),
             (-6.4,-6.8,13,6,3.6,53),(-3.8,-4,24,8,6,108),
             (-5,-.2,20,8,4.9,75),(-4.6,2.7,10,4,3,88),
             (-1,-7.8,19,8,4.3,-38),(3.9,-8,21,8,6.1,59),
             (5,-5.6,12,6,4,74))

    p.vein((-5,-20,.4),(-2.7,-15,3),(-3,-10,4.4),(-4.4,-5,5),
           (-3.6,1,4.2),(-4.5,8,4),(-3.7,14,2),(-5,23,.74))
    p.vein((-4.4,-5,4.2),(-.4,-4,3.6),(2.8,-5.9,3.6),(4.2,-4.9,3.6),(4.8,-2,3.6),
           (3.8,6,3),(5.2,13,.4))
    p.vein((-3,-10,3),(-7,-8,4),(-9,-4,2),(-10,2,.4))
    p.capillary((-3.6,1,2.3),(-7,5,1.8),(-7.5,11,1),(-9.5,14,.4))
    p.capillary((-4.5,8,2),(-2,11,1.6),(-1,16,.35))
    p.capillary((2.8,-5.9,2.8),(7,-10,1.7),(9,-9,.4))
    p.capillary((4.8,-2,2),(1,.6,1.7),(-1,5,.5))
    p.cord((-4,-16,.4),(-1.5,-12,1.8),(1,-10,2),(4,-11,.4))
    p.cord((-7,-10,.4),(-6.5,-4,2.2),(-8,1,.4))
    p.cord((-3,1,.5),(-2.7,5,1.7),(-4,9,.4))
    p.nacre((-4.7,-9.9,25,13.5,13,61),(-6.5,-8.2,12,6.5,6,34),
            (-4.1,-5.6,33,16,17.5,85),(-5.9,-4,18,7,9,103),
            (-3,-2.4,19,10,11.4,52),(-4.1,.3,20,8.5,11.6,98),
            (-4.9,3.3,11,6,6,70),(-4.6,4.9,4,2.6,3,53),
            (-.3,-5.6,22,9,9.6,-32),(2.5,-7,18,11,12,15),
            (4.8,-5.3,19,9,10,61),(5.8,-3,7.4,4.4,5.3,64),
            (4.1,-1.2,9,5,5,110),(-6.8,-12.4,6.7,4,4.6,41))

    # A broken bed joint wraps around the ashlar. No growth over the gilt studs.
    p.project = seat
    p.tide((-19,.1,.4),(-11,.6,4),(-5,.4,6),(1,1.2,5),(8,.7,4),(16,1.4,.4))
    p.hair((-16,-1.2,.5),(-8,-.6,1.6),(-1,-.8,1.2),(7,-.1,.4))
    p.split((-13,.1,.5),(-6,-.1,2.6),(1,.9,2),(7,.6,.4))
    p.scales((-10,.1,12,6,4.3,11),(-7,.4,14,10,6,8),
             (-3,.1,20,9,5.6,-14),(.6,1,18,6,5.1,15),(4,.6,14,5,3.9,4))
    p.vein((-16,1,.4),(-9,1.3,2),(-4,.9,4.3),(0,.6,4.6),(5,1.2,2),(14,1.6,.4))
    p.capillary((-5,.9,2),(-1,-.6,1.9),(6,-1,.4))
    p.nacre((-9,.6,10,4.6,7,-5),(-6.1,.9,16.5,5.8,8.6,6),(-2.9,.6,11,5.4,9,-10),
            (-.4,1.3,10,6.6,7.5,16),(2.6,.7,12,6,5.4,-10),
            (4.8,.6,6,4,4.8,12))
    return p.finish()


def flute(p):
    """Climb a single shaft, with an anastomosis just above the candle flare."""
    p.stain((-10,2,.9),(-5,24,12),(-6,43,19),(3,68,21),(0,91,8),(-9,110,1))
    p.stain((1,73,1),(6,94,10),(3,115,14),(13,145,1))
    p.silk((-10,1,1),(-4,15,3),(-4,32,4),(-8,49,5),(-3,64,4),
           (-4,78,3),(-9,85,2),(-15,88,.9))
    p.silk((-7,48,2),(-11,55,4),(-15,59,2),(-17,66,1))
    p.silk((-2,64,3),(4,81,4),(3,97,3),(-4,108,3),(-7,124,1))
    p.silk((2,97,1),(9,115,3),(9,135,4),(15,150,1))
    p.silk((10,138,2),(5,149,3),(6,160,1))
    p.vein((-8,0,1),(-9,14,6),(-6,27,12),(-7,39,15),(-4,54,21),
           (2,66,23),(4,80,18),(3,92,21),(-3,105,16),(-4,116,13),
           (0,124,14),(6,135,10),(5,151,8),(1,164,4),(3,180,.9))
    p.vein((-7,37,8),(-1,47,11),(7,56,9),(11,69,7),(16,74,4),(17,84,1))
    p.vein((1,65,8),(0,74,10),(-8,88,9),(-8,102,6),(-13,114,3),(-16,128,1))
    p.vein((-8,87,5),(-16,91,6),(-19,101,1))
    p.vein((-4,53,6),(-8,66,8),(-14,72,4),(-17,80,1))
    p.vein((3,91,9),(8,102,11),(7,116,7),(3,126,5),(6,136,3))
    p.vein((8,103,5),(14,112,5),(15,126,2),(19,132,1))
    p.vein((-4,113,6),(-9,126,8),(-8,137,4),(-13,151,.9))
    p.vein((6,137,4),(13,146,5),(14,156,3),(11,169,1))
    p.vein((-5,27,7),(2,34,6),(9,35,4),(16,43,1))
    p.vein((5,33,3),(10,26,3),(10,16,.9))
    # Pulled transversely between the outer returns, below the main vessel.
    p.sheet((16,-4,-3.5),(27,-4.2,-1.8),(35,-5.2,3.6),(40,-4.8,5.4),
            (46,-5,3),(55,-6.2,4.4),(67,-4.5,5.1),(74,-3,3.6),(78,0,1))
    p.sheet((55,-4.4,-3.4),(65,-4.1,3.6),(73,-6.6,6.8),(80,-5.7,4.5),
            (88,-4.8,5.3),(93,-7.1,4.4),(100,-5.7,5.4),(108,-5.8,7.4),
            (115,-3.8,5.8),(120,-5.7,3.8),(127,-4.7,1.4),(133,-4.7,-4))
    p.sheet((107,4.2,4.8),(116,1,6.7),(126,-2,5.4),(135,-3.1,5.3),
            (141,-1.4,6),(149,.4,5.8),(158,-.3,3.3),(168,1,1.5))
    p.cord((-6,26,1),(-2,37,3.2),(6,47,2.4),(7,55,1))
    p.cord((4,81,2),(9,73,2.7),(11,68,1))
    p.cord((-7,87,2),(-9,76,2.6),(-8,64,1))
    p.cord((-4,106,2),(1,115,2.8),(7,118,1))
    p.cord((4,129,1),(10,141,2.1),(13,144,.9))
    p.cord((-8,136,1),(-4,153,2.8),(1,162,1))
    p.cord((3,95,1),(2,103,2.9),(-3,113,1))
    p.capillary((-4,52,2),(-10,48,3),(-16,35,1.8),(-14,25,.9))
    p.capillary((-11,74,1),(-9,83,3),(-2,92,2),(1,100,.9))
    p.capillary((7,57,2),(13,54,3),(17,47,1.5),(16,43,1))
    p.capillary((3,90,1),(11,88,3),(16,82,1.3),(18,76,.9))
    p.capillary((-3,115,2),(-13,106,3),(-16,95,1.8),(-15,92,1))
    p.capillary((7,116,2),(13,130,3),(12,140,1.2),(16,156,.8))
    p.capillary((1,125,2),(-3,135,3),(-2,148,1.7),(-6,155,.9))
    return p.finish()


def upper_pier(p):
    """A short return on the opposite arcade, trailing down from the high collar."""
    p.silk((-5,171,.8),(-1,144,3.6),(3,129,2.8),(3,111,1),(6,102,.8))
    p.silk((2,135,1),(-2,127,2.7),(-5,114,1.8),(-4,97,.8))
    p.trace('Vein', [(-4,172,1),(-5,152,5),(-1,139,11),(0,123,14),
                     (4,104,12),(3,93,9),(-2,80,7),(-4,60,5),(1,35,3),
                     (0,17,.9)], .022, 12, 4)
    p.vein((1,120,7),(-4,103,8),(-4,88,5),(-8,67,1))
    p.vein((3,96,6),(6,77,5),(4,64,3),(7,48,1))
    p.capillary((-2,79,2),(1,72,3),(3,60,1.6),(2,52,.8))
    p.sheet((73,-4,-3),(95,-5,5),(113,-3.8,5.6),(129,-4.4,3.6),(139,-1.5,1),(149,-4,-3))
    return p.finish()


def return_wall(p):
    """Short, oblique fan under the southern glazing, clear of the exit."""
    p.stain((-96,8,1),(-62,32,16),(-36,37,13),(-7,60,22),(18,79,11),(39,85,1))
    p.stain((-13,57,1),(0,81,15),(-3,105,11),(3,124,1))
    p.silk((-73,21,1),(-62,32,3),(-48,36,5),(-40,43,4),(-25,46,4),
           (-13,58,5),(0,84,3),(-4,106,2),(4,122,.9))
    p.silk((-24,46,2),(-23,58,3),(-31,75,2),(-38,81,1))
    p.silk((-6,72,2),(4,76,4),(32,79,3),(47,86,2),(57,84,1))
    p.silk((-41,43,1),(-48,56,3),(-63,66,2),(-76,65,1))
    p.vein((-101,4,1),(-88,13,6),(-68,20,11),(-55,31,13),(-37,36,19),
           (-18,51,24),(-10,57,23),(5,65,22),(16,76,17),(27,81,13),
           (46,82,11),(57,88,10),(69,90,7),(88,87,4),(105,94,1))
    p.vein((-21,48,11),(-12,60,14),(-5,82,18),(-6,98,14),(-2,112,12),
           (-4,132,9),(-14,148,7),(-15,165,4),(-24,183,1))
    p.vein((-7,88,8),(-18,102,9),(-29,108,7),(-42,122,4),(-58,131,1))
    p.vein((-2,118,5),(4,138,6),(18,153,4),(24,168,1))
    p.vein((-38,36,7),(-40,50,14),(-51,64,10),(-65,70,7),(-84,88,4),(-98,90,1))
    p.vein((-41,53,6),(-44,67,6),(-36,88,4),(-38,103,1))
    p.vein((-8,59,9),(5,57,13),(19,51,11),(36,51,9),(48,47,6),(69,49,4),(80,45,1))
    p.vein((21,51,5),(28,41,8),(29,28,4),(39,16,1))
    p.vein((21,79,6),(33,91,10),(43,111,8),(60,124,5),(65,142,1))
    p.vein((40,104,4),(40,119,6),(32,137,1))
    p.vein((-55,30,8),(-42,29,7),(-25,22,5),(-11,6,1))
    p.sheet((27,-48,-47),(34,-56,-28),(43,-41,-24),(52,-44,-15),
            (61,-50,-7),(73,-43,-16),(82,-34,-30))
    p.sheet((42,-28,-27),(54,-26,1),(60,-31,13),(68,-23,7),(75,-16,13),
            (83,-16,4),(95,-13,-2),(103,-19,1),(113,-25,-3),(120,-10,-6),(127,-4,-3))
    p.sheet((50,25,27),(57,6,34),(63,1,29),(71,11,38),(79,15,43),
            (86,23,43),(94,33,43),(107,40,42))
    p.cord((-57,30,1),(-41,35,3.4),(-25,33,2.6),(-10,42,1))
    p.cord((-37,38,2),(-35,55,3.7),(-41,64,2),(-43,76,1))
    p.cord((-5,95,1),(2,88,3.5),(14,80,2.5),(21,79,1))
    p.cord((-8,85,2),(-13,93,3),(-26,96,2),(-42,93,1))
    p.cord((3,61,1),(20,63,3.6),(34,71,3),(45,82,1))
    p.cord((20,79,1),(23,93,3),(39,118,1))
    p.cord((47,83,2),(60,78,2.4),(76,80,1))
    p.capillary((-65,70,1.5),(-64,78,3),(-68,84,1.5),(-64,91,.6))
    p.capillary((-44,67,1),(-53,74,3),(-55,89,2),(-51,96,.7))
    p.capillary((-55,88,1),(-63,96,2.2),(-64,108,.6))
    p.capillary((-30,108,1.5),(-25,115,3),(-26,124,2.2),(-21,130,1),(-21,140,.65))
    p.capillary((-25,120,1.5),(-32,123,2),(-45,123,.8))
    p.capillary((-3,130,1.9),(-8,137,3),(-18,143,1.8),(-26,141,.7))
    p.capillary((-5,97,1),(5,99,3.2),(10,106,2.8),(11,118,1.2),(15,127,.6))
    p.capillary((10,106,1.8),(20,110,2.6),(28,119,.75))
    p.capillary((33,90,1.5),(46,94,3.2),(55,103,2.5),(65,105,1),(71,111,.7))
    p.capillary((56,102,1.6),(59,112,2.1),(57,122,1))
    p.capillary((35,51,2),(41,54,3.5),(46,65,2.6),(57,72,1.5),(61,81,.7))
    p.capillary((46,65,2),(54,62,2),(64,53,.6))
    p.capillary((4,57,1.3),(10,47,2.7),(19,39,2),(26,39,1.2),(34,34,.6))
    p.capillary((-28,22,2),(-19,26,3.3),(-8,25,2),(1,29,.7))
    p.capillary((-51,31,2),(-57,37,3),(-68,39,2.6),(-81,35,1),(-89,39,.65))
    return p.finish()


def verify(objects):
    costs = defaultdict(int)
    for o in objects:
        room, group, _ = o.name.split('_')
        assert re.fullmatch(r'R0[16]_D[234]_[a-zA-Z]+', o.name) and len(o.name) <= 55
        assert o.type == 'MESH' and not o.parent and tuple(o.scale) == (1., 1., 1.)
        m = o.data
        assert len(m.materials) == 1 and m.materials[0].name in SWATCH
        assert [uv.name for uv in m.uv_layers] == ['UVMap', 'Adhesion']
        m.calc_loop_triangles()
        costs[room, group] += len(m.loop_triangles)
        assert len(m.loop_triangles) > 0
        assert min(t.area for t in m.loop_triangles) > 1e-11, o.name
        assert all(v.normal.length_squared > .99 for v in m.vertices), o.name
        assert all(f.normal.length_squared > .99 for f in m.polygons), o.name
        bm = bmesh.new()
        bm.from_mesh(m)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), o.name
        assert bm.calc_volume(signed=True) > 0, o.name
        bm.free()
        x, y, z = (np.array(o.bound_box)+np.array(o.location)).T
        if room == 'R01':
            assert 13.34 < min(z) < max(z) < 14.25, o.name
            uv = np.empty(2*len(m.loops),np.float32)
            m.uv_layers[0].data.foreach_get('uv',uv)
            assert np.isfinite(uv).all()
            assert uv[::2].max()<0 if group=='D2' else uv[::2].min()>=0
            m.uv_layers[1].data.foreach_get('uv',uv)
            assert np.isfinite(uv).all() and 0<=uv[::2].min()<=uv[::2].max()<=1
            assert uv[::2].max()==0 if group=='D2' else uv[::2].max()>0
            assert not np.any(uv[::2][uv[1::2]<0])
            if 'DoorGrain' in o.name:
                assert 1.33 < min(x) and max(x)<1.95 and -15.9 < min(y) <= max(y)<-15.5
            else:
                assert 'PierSeam' in o.name
                assert 2.38 < min(x) and max(x)<3.1 and -2.15 < min(y) <= max(y)<-1.53
        else:
            assert min(abs(x)) > 1.85 and -118.1 < min(y) <= max(y) < -90 and 8.74 < min(z) < max(z) < 13.03
    assert len(costs) == 6
    assert {o.name for o in objects if o.name.startswith('R01_')} == {
        f'R01_D{stage}_{site}{kind}' for site in ('DoorGrain','PierSeam')
        for stage, kinds in ((2,('Membrane',)),(3,('Fibre','Vein')),(4,tuple(SWATCH)))
        for kind in kinds}
    print('TISSUE', len(objects), 'meshes', dict(costs), 'total', sum(costs.values()))
    assert sum(costs.values()) < 85000, costs


def build():
    pieces = door_joint() + bed_joint()
    pieces += flute(Patch('R06', 'ChoirPier', shaft(5.6, -92., pi, -1.17, 9.09), 5.07, sx=.415, radial=.61))
    pieces += upper_pier(Patch('R06', 'WestPier', shaft(-5.6, -98.5, 0., 1.18, 11.22), 4.11))
    pieces += return_wall(Patch('R06', 'SouthJoint', south, 1.74))
    bpy.context.view_layer.update()
    verify(pieces)
