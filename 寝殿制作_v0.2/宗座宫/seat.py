"""R01 assembly contacts, in metres. Work in the parent mesh frame before mirroring.
Run rebuild_hook() after a fresh D04 export. Call settle(plan) before contact.bake().
"""
from functools import lru_cache
import json
import struct
import numpy as np
from scipy.spatial.transform import Rotation
from models import out, read, write_mesh


def rebuild_hook():
    """Turn only the curved wire through 90 degrees about the shoulder socket.
    The cabinet pole runs along X. The robe itself must still face the door.
    """
    parts = list(read('D04'))
    # Locate by dimensions rather than an exported node number.
    wire = [(p, n) for _, p, n, _, _ in parts if p[:, 1].min() > 1.33
            and p[:, 1].max() > 1.45 and np.ptp(p[:, 0]) < .066]
    assert len(wire) == 1, 'D04 hanger has changed'
    p, n = wire[0]
    rot = Rotation.from_euler('Y', 90, degrees=True)
    pivot = np.array([.0015, 1.34, .091])
    p[:] = rot.apply(p-pivot)+pivot
    n[:] = rot.apply(n)
    write_mesh('D04', parts)
    mesh.cache_clear()


@lru_cache(None)
def mesh(k):
    with (out/(k+'.bytes')).open('rb') as f:
        magic, n, count = struct.unpack('<iii', f.read(12))
        assert magic == 0x524D3034
        v = np.fromfile(f, '<f4', 8*n).reshape(-1, 8)[:, :3]
        tri = []
        for _ in range(count):
            f.seek(struct.unpack('<i', f.read(4))[0], 1)
            tri.append(np.fromfile(f, '<i4', struct.unpack('<i', f.read(4))[0]).reshape(-1, 3))
        return v, np.vstack(tri)


def item(plan, key, occurrence=0):
    return [i for i in plan['items'] if i['key'] == key][occurrence]


def place(a, parent, x, y, z, angles=None):
    r = Rotation.from_quat(parent['q'])
    a['p'] = np.round(r.apply([x, y, z])+parent['p'], 6).tolist()
    if angles is not None:
        a['q'] = (r*Rotation.from_euler('YXZ', angles, degrees=True)).as_quat().round(7).tolist()


def settle(plan):
    """Idempotent. Absolute local sockets keep fixes independent of world offsets."""
    def get(k, i=0):
        return item(plan, k, i)

    # Fasten both valances to the side rails, outside the mattress.
    for i, sign in enumerate((-1, 1)):
        place(get('D07', i), get('F01'), sign*1.05, .568, .64)
        place(get('D05', i), get('F01'), sign*1.061+.015, 1.116, -1.493)
    place(get('D04'), get('Cabinet'), 0, .817, .389-.091)

    # Hang both eyelets over the 18 mm forged prongs, seat logs on the grate.
    hearth = get('L12')
    place(get('L13'), hearth, -.981, 1.031, -.175)
    place(get('L08'), hearth, -.882, .449, -.238)
    place(get('L09'), hearth, -1.076, .407, -.235)
    place(get('L14', 2), hearth, 0, .471, .287)

    # The opened codex rests behind the lip, on a board inclined at 24 degrees.
    place(get('P02'), get('P05'), 0, .1242, .012)
    place(get('P03'), get('P08'), -.094, .00715, -.001, [0, 0, -85.56])
    desk = get('F09')
    place(get('P09'), desk, -.541, .8182, .079)
    # Keep the folio and the roll on the right shelf clear of the upright books.
    shelf = get('F08', 1)
    for level in range(3):
        place(get('P01', 5+level), shelf, .229, 1.226+.04835*level, -.036)
    place(get('P07', 2), shelf, .228, 1.3715, -.018, [-90, 0, 0])

    # Silver tray and fruit dish are dished, not supported at their rim heights.
    tray = get('S07')
    place(get('S06'), tray, -.080, .008, -.012)
    place(get('S13'), tray, .089, .00794, -.035)
    place(get('S15'), tray, .001, .00815, .116)
    dish = get('S12')
    place(get('B06'), dish, -.074, .0395, .021)
    place(get('B07'), dish, .049, .0355, .044)
    place(get('B08'), dish, .003, .0369, -.049)
    place(get('D11'), get('F05'), 1.026, .607, -.427)
    # Authoring uses the untouched GLB on every run. A checkout that has
    # only the already seated runtime asset does not need the source library.
    from models import source
    if (source/'D06'/'D06.glb').exists():
        drape_cord(plan)
    return plan

def local(child, parent):
    a, b = (Rotation.from_quat(i['q']) for i in (child, parent))
    r = b.inv()
    return (r*a).apply(mesh(child['key'])[0])+r.apply(np.subtract(child['p'], parent['p']))


def envelopes(child, support, low=-np.inf, high=np.inf, density=160, load=None):
    """Opposing vertical surface envelopes on a common grid, in the support's frame.
    A shelf, a canopy and a firebox can have other storeys over a valid contact.
    Limit the supporting faces to the nominated storey, not the entire cabinet.
    """
    a, fa = (local(child, support), mesh(child['key'])[1]) if load is None else load
    b, fb = mesh(support['key'])
    origin = np.maximum(a.min(0), b.min(0))[::2]
    size = np.minimum(a.max(0), b.max(0))[::2]-origin
    assert np.all(size > 0), (child['label'], 'outside support')
    step = max(.00035, size.max()/density)
    shape = np.ceil(size/step).astype(int)+1

    def sample(points, triangles, sign):
        # Rasterise downward faces of the load and upward faces of the support.
        grid = np.full(shape, -np.inf)
        p = points[triangles]
        lo, hi = p.min(1), p.max(1)
        keep = np.all((hi[:, ::2] >= origin) & (lo[:, ::2] <= origin+size), axis=1)
        if sign > 0:
            keep &= (lo[:, 1] < high) & (hi[:, 1] > low)
        else:
            # Only faces that can approach the support in this storey are needed.
            cap = min(b[:, 1].max(), high)
            keep &= lo[:, 1] < max(cap, a[:, 1].min())+.005
        vec = p[:, 1:]-p[:, :1]
        det = vec[:, 0, 0]*vec[:, 1, 2]-vec[:, 0, 2]*vec[:, 1, 0]
        keep &= det*sign < -1e-11
        start = np.maximum(0, np.ceil((lo[keep, ::2]-origin)/step)).astype(int)
        stop = np.minimum(shape, np.floor((hi[keep, ::2]-origin)/step)+1).astype(int)
        dx, dz = np.maximum(stop-start, 0).T
        counts = dx*dz
        index = np.repeat(np.arange(len(counts)), counts)
        point = np.arange(counts.sum())-(counts.cumsum()-counts)[index]
        ix = start[index, 0]+point % dx[index]
        iz = start[index, 1]+point // dx[index]
        first = p[keep][index, 0]
        x = origin[0]+step*ix-first[:, 0]
        z = origin[1]+step*iz-first[:, 2]
        ab, ac = vec[keep][index].transpose(1, 0, 2)
        d = det[keep][index]
        u = (x*ac[:, 2]-z*ac[:, 0])/d
        w = (z*ab[:, 0]-x*ab[:, 2])/d
        mask = (u >= -1e-7) & (w >= -1e-7) & (u+w <= 1+1e-7)
        height = first[:, 1]+u*ab[:, 1]+w*ac[:, 1]
        np.maximum.at(grid, (ix[mask], iz[mask]), height[mask]*sign)
        return grid

    bottom = sample(a, fa, -1)
    top = sample(b, fb, 1)
    return origin, step, -bottom-top


def gap(child, support, low=-np.inf, high=np.inf):
    return float(np.min(envelopes(child, support, low, high)[2]))*1000


def drape_cord(plan):
    """Lower the braid, nine knots and fringe onto the actual F01 triangle surface.

    Use a single smooth displacement for all strands, so the twist and the
    joins at the knots remain intact. A knot bears on the linen first. The
    loose spans between knots are allowed to bend down under their own weight.
    """
    from scipy.spatial import cKDTree
    from scipy.ndimage import gaussian_filter, map_coordinates
    cord, bed = item(plan, 'D06'), item(plan, 'F01')
    bed_inv = Rotation.from_quat(bed['q']).inv()
    rot = bed_inv*Rotation.from_quat(cord['q'])
    offset = bed_inv.apply(np.subtract(cord['p'], bed['p']))
    parts = list(read('D06'))
    vertices = np.vstack([p for _, p, *_ in parts])
    start = np.cumsum([0]+[len(p) for _, p, *_ in parts])
    faces = np.vstack([t.astype(int)+k for k, (*_, t) in zip(start, parts)])
    p = rot.apply(vertices)+offset
    origin, step, gap_grid = envelopes(cord, bed, .82, 1., 640, (p, faces))
    # Minimum over contacts of gap + horizontal distance squared / (2R).
    # R controls bending stiffness. This keeps the thick knots nearly round.
    xz = np.argwhere(np.isfinite(gap_grid))
    gaps = gap_grid[tuple(xz.T)]
    base = gaps.min()
    r = .026
    bearings = cKDTree(np.c_[xz*step, np.sqrt(2*r*(gaps-base))])
    pad = int(np.ceil(.012/step))
    grid = np.indices(np.array(gap_grid.shape)+2*pad)
    xy = (grid.reshape(2, -1).T-pad)*step
    distance, _ = bearings.query(np.c_[xy, np.zeros(len(xy))], distance_upper_bound=.062)
    fall = np.minimum(distance, .062)**2/(2*r)+base
    fall = gaussian_filter(fall.reshape(grid.shape[1:]), .002/step)
    def sample(a):
        return map_coordinates(a, (p[:, ::2]-origin).T/step+pad, order=1)
    h = sample(fall)
    slopes = np.stack([sample(d) for d in np.gradient(fall, step)], axis=1)
    # Transform normals by the inverse transpose of y' = y - h(x,z).
    for k, (_, v, n, _, _) in enumerate(parts):
        region = slice(start[k], start[k+1])
        v[:] -= rot.inv().apply(np.outer(h[region], [0., 1., 0.]))
        m = rot.apply(n)
        m[:, ::2] += slopes[region]*m[:, 1:2]
        n[:] = rot.inv().apply(m/np.linalg.norm(m, axis=1, keepdims=True))
    write_mesh('D06', parts)
    mesh.cache_clear()


def cord_contacts(plan):
    _, _, grid = envelopes(item(plan, 'D06'), item(plan, 'F01'), .82, 1., 640)
    return np.array([p.min()*1000 for p in np.array_split(grid, 9, axis=1)])


def checks(plan):
    """Yield vertical load-bearing pairs by asset code, independent of added architecture."""
    def obj(k, i=0):
        return item(plan, k, i)

    for parent, keys in (
        ('F06', 'B05 S09 S08 S10 P12'), ('F05', 'S01 S02 S03 S05 L03 D11'),
        ('F10', 'S12'), ('S12', 'B06 B07 B08'), ('F09', 'P05 P04 P08 P15 P10 P14'),
        ('P05', 'P02'), ('P08', 'P03'), ('P15', 'P16'), ('F07', 'S07 S14 P11 L06'),
        ('S07', 'S06 S13 S15')
    ):
        for key in keys.split():
            yield obj(key), obj(parent)
    yield obj('P01', 8), obj('F09')
    yield obj('P09'), obj('P01', 8)
    yield obj('L01', 2), obj('F09')
    for i in range(2):
        yield obj('L01', i), obj('F03', i)
    for cushion in plan['items']:
        if cushion['key'] in ('D08','Cushion'):
            yield cushion, obj('F13'), .41, .49
    yield obj('D06'), obj('F01'), .82, 1.
    for k in ['L10', 'L11', 'L15']:
        yield obj(k), obj('L12'), .20, .23
    for i in range(2):
        yield obj('L14', i), obj('L10'), .10, .19
        yield obj('L14', 2), obj('L14', i)
    for k, i, h in [('S04', 0, .256), ('S05', 1, .256), ('S05', 2, .256), ('S11', 0, .256),
                    ('L07', 0, .748), ('L05', 0, .748), ('P07', 3, .748), ('S15', 1, .748)]:
        yield obj(k, i), obj('F11'), h-.002, h+.002

    # Layout writes each bookcase followed by its own contents, from bottom to top.
    shelf = previous = None
    for a in plan['items']:
        k = a['key']
        if k == 'F08':
            shelf = a
        elif k == 'F09':
            break
        elif shelf and (k in ('P01', 'P06', 'P07', 'P13', 'L03') or k.startswith('Folio')):
            if k in ('P01', 'P07') and previous['key'] == 'P01':
                yield a, previous
            else:
                h = local(a, shelf)[:, 1].min()
                yield a, shelf, h-.025, h+.025
        previous = a


def check(plan):
    records = []
    for a in plan['items']:
        k = a['key']
        if k in {'F01', 'F02', 'F03'}:
            parent, top = 'Steps', .338
        elif k in {'F05', 'F06', 'F07', 'F08', 'F09', 'F10', 'F12', 'F13', 'F14',
                   'F15', 'F16', 'Fold', 'Cabinet', 'L12', 'Service'}:
            parent, top = 'Apron', .024
        else:
            continue
        # Both walking surfaces are horizontal discs. Check the actual lowest vertex.
        m = local(a, item(plan, parent))
        p = m[m[:, 1].argmin()]
        assert np.linalg.norm(p[::2]) <= (2.431 if parent == 'Steps' else 7.515)
        records.append((a['label'], parent, 1000*(p[1]-top)))

    for a, b, *band in checks(plan):
        records.append((a['label'], b['label'], gap(a, b, *band)))
    for child, parent, distance in records:
        tolerance = 2.1 if child.startswith('Service') else 1.5
        if not -tolerance <= distance <= 1.0:
            raise ValueError(f'{child} on {parent}: {distance:+.2f} mm')

    distances = cord_contacts(plan)
    if not np.all((distances >= -1.5) & (distances <= 1.0)):
        raise ValueError(f'D06 floating or embedded on F01, bands in mm: {distances.round(2)}')
    print('D06 on F01, minimum gap per band (mm):', distances.round(2))
    hearth = item(plan, 'L12')
    sides = mesh('L12')[0][:, 0]
    left, right = (local(item(plan, 'F08', i), hearth)[:, 0] for i in range(2))
    clear = (sides.min()-left.max(), right.min()-sides.max())
    if min(clear) < 0:
        raise ValueError('Bookcase overlaps fireplace')

    # The socket and hanging finial used to enter the right case from
    # behind. Require the entire trim, not just the R01 collider, to clear
    # each bookcase even with an empty shelf. Both mirror as one group.
    trim=item(plan,'NicheTrim')
    _,faces=mesh('NicheTrim')
    case,_=mesh('F08')
    margins=[]
    for i in range(2):
        tris=local(trim,item(plan,'F08',i))[faces]
        separation=np.maximum(case.min(0)-tris.max(1),tris.min(1)-case.max(0))
        margins.append(float(separation.max(1).min()))
    if min(margins)<.008:
        raise ValueError(f'F08 / NicheTrim encroachment {margins}')

    # The curtain and the hooks are checked in bed coordinates, so an
    # accidental re-export of the original tall D07 fails immediately.
    hems=[local(item(plan,'D07',i),item(plan,'F01'))[:,1].max() for i in range(2)]
    assert max(hems)<2.835 and min(hems)>2.71,hems
    print(f'F08 trim clearance >= {1000*min(margins):.1f} mm; side fabric below rail {(2.835-max(hems))*1000:.1f} mm')

    robe = local(item(plan, 'D04'), item(plan, 'Cabinet'))
    hook = robe[robe[:, 1] > 2.22]
    if np.ptp(hook[:, 0]) > .015 or abs(hook[:, 2].mean()-.39) > .01:
        raise ValueError('D04 hook misses rod. Run rebuild_hook() after exporting D04.')
    print(f'R01 supports={len(records)} max_gap_mm={max(v for _, _, v in records):.2f}'
          f' shelf_to_hearth_mm={clear[0]*1000:.1f},{clear[1]*1000:.1f} hook=ok')
    return records


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--rebuild-hook', action='store_true', help='regenerate D04 from its GLB')
    parser.add_argument('--check', action='store_true', help='check the exported layout and geometry')
    args = parser.parse_args()
    if args.rebuild_hook:
        rebuild_hook()
    if args.check or not args.rebuild_hook:
        check(json.loads((out/'layout.json').read_text('utf8')))
