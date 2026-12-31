"""Rebind P13 on its existing curved spine. Rebuild with python -B volumes.py.
The original boards, page signatures, corner pieces and clasps remain intact.
Shelf coordinates are relative to F08, in metres. The module is safe to import.
"""
from math import ceil, cos, hypot, pi, sin
import numpy as np
from models import norm, read, write_mesh


# Board covering, stamp ground, external width / height / depth in mm,
# number of raised bands (including the two end bands), panel, numeral.
# Adjacent members of one set keep matching bindings. Other sets vary in
# format and in their sewing and tooling, not merely their colour.
EDITIONS = (
    ('wine',    'umber',      94, 318, 250, 6, 3, 'I'),
    ('wine',    'umber',      89, 315, 248, 6, 3, 'II'),
    ('indigo',  None,         82, 296, 239, 5, 2, 'III'),
    ('sage',    'leather',    76, 267, 220, 5, 1, 'IV'),
    ('leather', None,        101, 332, 261, 7, 4, 'V'),
    ('umber',   'parchment',  71, 258, 211, 4, 2, 'VI'),
    ('ebony',   'leather',    88, 311, 252, 6, 1, 'VII'),
    ('indigo',  'umber',      95, 324, 257, 5, 2, 'VIII'),
    ('leather', 'wine',       69, 232, 208, 4, 1, 'IX'),
    ('sage',    None,        102, 305, 245, 5, 2, 'X'),
    ('umber',   None,         90, 275, 226, 6, 3, 'XI'),
    ('wine',    'parchment',  78, 283, 236, 5, 1, 'XII'),
)

# Rows run from the floor up. Zero is the original P13. The third row
# on the right is deliberately grouped by binding set, with no twins.
ROWS = (
    ((5, 7), (1, 2, 6), (8, 5, 10, 11, 3, 4), (6, 9, 7),
     (10, 8, 1, 2), (7, 11, 9, 4, 3)),
    ((4, 0, 8), (3, 12, 6, 10), (7, 1, 2, 5, 9), (11, 4),
     (12, 8, 10), (5, 3, 11, 9, 7, 6)),
)


def shelved(case, row, count):
    """Place books in close groups. Leave room for the rolls and lamp."""
    ids = ROWS[case][row]
    assert len(ids) == count
    widths = [EDITIONS[k-1][2]/1000 if k else .105 for k in ids]
    span = sum(widths)+.004*(count-1)
    edge = -.347 if row != 3 else .347-span
    if row in (0, 1):
        # A sloped stand or stacked books takes the right end.
        assert edge+span < (0 if not case and row == 0 else .052)
    if not case and row == 3:
        assert edge > -.05  # L03
    assert edge >= -.35 and edge+span <= .35
    for j, (k, width) in enumerate(zip(ids, widths)):
        # The narrower books sit a little further back than the large ones.
        depth = EDITIONS[k-1][4]/1000 if k else .255
        front = -.185 + .009*sin(1.76*row + 2.13*j + case) + .28*(.26-depth)
        yield ('Folio%02d' % k if k else 'P13'), edge+width/2, front+depth/2
        edge += width+.004


def rebind(index, original, spine):
    cover, ground, width, height, depth, bands, panel, number = EDITIONS[index]
    parts = [(cover if m == 'leather' else m, p, n, uv, f)
             for m, p, n, uv, f in original]
    # Take the front half of the actual P13 spine section. Interpolation
    # follows the GLB facets instead of bridging them with flat nameplates.
    # Collapse sub-micron GLB seam duplicates before saving float32 vertices.
    xz = np.unique(spine[spine[:, 2] < -.11272][:, [0, 2]].round(6), axis=0)

    def relief(mat, xy, faces):
        x, y, d = np.array(xy).T
        z = np.interp(x, xz[:, 0], xz[:, 1])-d
        v = np.column_stack([x, y, z])
        t = np.asarray(faces)
        normals = np.zeros_like(v)
        a, b, c = v[t].transpose(1, 0, 2)
        tri = np.cross(b-a, c-a)
        if tri[:, 2].sum() > 0:
            tri = -tri
            t = t[:, ::-1]
        assert (tri[:, 2] < 0).all()
        for k in range(3):
            np.add.at(normals, t[:, k], tri)
        parts.append((mat, v, norm(normals), v[:, :2]*2.7, t))

    def band(mat, y, w, steps):
        # Draw each profile through the pre-existing vertices of the book.
        xs = [-w] + [x for x in xz[:, 0] if -w < x < w] + [w]
        v = [(x, y+dy, d) for dy, d in steps for x in xs]
        tris = []
        n = len(xs)
        for row in range(len(steps)-1):
            for k in range(n-1):
                a = k+row*n
                tris.extend([(a, a+1, a+n), (a+1, a+n+1, a+n)])
        relief(mat, v, tris)

    def stroke(mat, p, q, weight, depth):
        # Short chords ensure that a fine stamp stays above curved leather.
        x, y = p
        dx, dy = q[0]-x, q[1]-y
        half = weight/(2*hypot(dx, dy))
        n = max(1, ceil(abs(dx)/.005))
        v = [(x+dx*k/n-s*half*dy, y+dy*k/n+s*half*dx, depth)
             for k in range(n+1) for s in (-1, 1)]
        t = [(k, k+1, k+2) for k in range(0, 2*n, 2)]
        t.extend([(k+1, k+3, k+2) for k in range(0, 2*n, 2)])
        relief(mat, v, t)

    pitch = .294/(bands-1)
    for j in range(bands):
        y = .018 + j*pitch
        lift = (.0032, .0044, .0038)[index % 3]
        band(cover, y, .049, [(-.007, -.0004), (-.003, lift*.76),
                               (0, lift), (.003, lift*.76), (.007, -.0004)])
        for side in (-1, 1):
            if side == 1 or index % 3 != 1:
                band('bronze' if j in (0, bands-1) else 'ebony',
                     y+side*.0084, .048, [(-.00085, .00045), (.00085, .00045)])
    centre = .018+(panel+.5)*pitch
    h = min(.025, pitch*.5-.009)
    if ground:
        band(ground, centre, .037, [(-h, -.0003), (-h+.002, .0015),
                                   (h-.002, .0015), (h, -.0003)])
    d = .0021 if ground else .00065
    foil = 'umber' if ground == 'parchment' else 'gold'
    for sign in (-1, 1):
        yy = centre+sign*(h-.004)
        stroke(foil, (-.033, yy), (.033, yy), .0013, d)
        if index % 3 != 2:
            xx = sign*.033
            stroke(foil, (xx, centre-h+.004), (xx, centre+h-.004), .0013, d)
    # Incised Roman volume marks with fine slab serifs.
    lengths = [.008 if c == 'I' else .015 for c in number]
    pen = -(sum(lengths)+.002*(len(number)-1))*.5
    for c, step in zip(number, lengths):
        x = pen+step*.5
        a, b = centre-min(.010, h-.006), centre+min(.010, h-.006)
        if c == 'I':
            stroke(foil, (x, a), (x, b), .0028, d)
            for y in (a, b):
                stroke(foil, (x-.0036, y), (x+.0036, y), .0019, d)
        else:
            for side in (-1, 1):
                xp = x+.0065*side
                stroke(foil, (xp, b), (x if c == 'V' else 2*x-xp, a), .0027, d)
        pen += step+.002
    # A blind lozenge, quatrefoil or six-lobed stamp on the opposing panel.
    y = .018+(.5 if panel >= (bands-1)/2 else bands-1.5)*pitch
    lobes = (4, 6, 0)[index % 3]
    n = 36 if lobes else 4
    def stamp(i):
        t = 2*pi*i/n
        r = .014+.0035*cos(lobes*t)
        return (.97*r*cos(t), y+1.24*r*sin(t))
    for i in range(n):
        stroke('bronze', stamp(i), stamp(i+1), .002, .00072)
    scale = np.array([width/104.9, height/330, depth/255])
    return [(m, v*scale, norm(n/scale), uv, t) for m, v, n, uv, t in parts]


def build():
    original = list(read('P13', lambda path: not path[-1].startswith('脊肋')))
    spine, = [v for m, v, *_ in original if m == 'leather' and v[:, 2].min() < -.124]
    for i in range(len(EDITIONS)):
        parts = rebind(i, original, spine)
        v = np.vstack([p for _, p, *_ in parts])
        size = np.ptp(v, axis=0)
        assert abs(v[:, 1].min()) < .0001 and size[1] < .345
        assert size[0] <= EDITIONS[i][2]/1000+.0002
        write_mesh('Folio%02d' % (i+1), parts)
    for case in range(2):
        for row in range(6):
            count = [2, 3, 6, 3, 4, 5][(row+3*case) % 6]
            assert len(list(shelved(case, row, count))) == count


if __name__ == '__main__':
    build()
