"""R01, Y-up in metres. Read Env03 to register the vault, wet plaster,
astronomical artwork and bed anchor. Run before layout.py. No Blender runtime.
"""
from collections import Counter
from math import pi
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import CubicSpline
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from models import norm, out, write_mesh
from stonecut import data

PARTS = ("CompoundRibs", "QuatrefoilTiercerons", "RebatedFrames", "StellarCartography",
         "OculusGlass", "OculusDrum", "RoseLeadwork")
KEY = "VLTAstrarium"


def install(plan, place):
    if not all((out / (name + ".bytes")).exists() for name in (KEY, "VLTCrown", "VLTGlass")):
        raise FileNotFoundError("Run vaultcraft.py before layout.py")
    plan["retire"].extend("R01_S_" + name for name in PARTS)
    place(KEY, fix=True)
    place("VLTCrown", fix=True, tag="VLTCrown")
    place("VLTGlass", fix=True, no=True, tag="VLTGlass")


def source():
    names = ("MuralsNorthEast", "MuralsSouthWest", "StellarCartography",
             "OctopartiteVault", "OculusDrum", "OculusGlass", "RoseLeadwork")
    path = out.parents[1] / "Environment/Models/Env03.fbx"
    return {k[6:]: v for k, v in data(path, names) if k[6:] in names}


def positions(layer):
    return layer["Vertices"].reshape(-1, 3)*[-1., 1., 1.] - [0., 13., -8.5]


def parts(layer):
    xyz = positions(layer)
    indices = layer["PolygonVertexIndex"]
    end = np.flatnonzero(indices < 0)
    v = np.where(indices < 0, ~indices, indices)
    w = np.roll(v, -1)
    w[end] = v[np.r_[0, end[:-1]+1]]
    graph = coo_matrix((np.ones(len(v)), (v, w)), shape=(len(xyz),)*2)
    _, labels = connected_components(graph, directed=False)
    assert np.all(np.diff(labels) >= 0)
    return np.split(xyz, np.flatnonzero(np.diff(labels))+1)


# The Env03 section is elliptical, shifted one metre towards the axis.
_T = np.linspace(0., 1.35, 4001)
_S = cumulative_trapezoid(np.hypot(8.5*np.sin(_T), 5.75*np.cos(_T)), _T, initial=0.)


def section(s):
    t = np.interp(s, _S, _T)
    c, b = np.cos(t), np.sin(t)
    length = np.hypot(5.75*c, 8.5*b)
    return 8.5*c-1., 6.+5.75*b, 5.75*c/length, 8.5*b/length


def surface(p):
    """Orthogonal projection onto the common intrados, including off-axis points."""
    y = p[..., 1]-6.
    rho = np.hypot(p[..., 0], p[..., 2])
    a = rho+1.
    t = np.arctan2(y/5.75, a/8.5)
    e = 8.5**2-5.75**2
    for _ in range(3):
        b, c = np.sin(t), np.cos(t)
        t -= (8.5*a*b-5.75*y*c-e*b*c)/(8.5*a*c+5.75*y*b-e*(c*c-b*b))
    radial = p*[1., 0., 1.]/rho[..., None]
    q = radial*(8.5*np.cos(t)-1.)[..., None]+(6.+5.75*np.sin(t))[..., None]*[0., 1., 0.]
    n = -norm(radial*(5.75*np.cos(t))[..., None]+(8.5*np.sin(t))[..., None]*[0., 1., 0.])
    return q, n


def frame(points, normal, loop=False):
    forward = norm(np.roll(points, -1, axis=0)-points)
    tangent = norm(forward+np.roll(forward, 1, axis=0))
    if not loop:
        tangent[[0, -1]] = forward[[0, -2]]
    side = norm(np.cross(normal, tangent))
    return side, norm(np.cross(tangent, side))


def cap_faces(p):
    """Triangulate the return in its own plane, retaining the re-entrant hollows."""
    d = p-p.mean(0)
    area = np.cross(d, np.roll(d, -1, axis=0)).sum(0)
    x = norm(d[0])
    y = norm(np.cross(area, x))
    xy = d @ np.stack([x, y]).T
    def cross(a, b):
        return a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]
    left = list(range(len(p)))
    faces = []
    while len(left) > 3:
        for j, k in enumerate(left):
            i, l = left[j-1], left[(j+1) % len(left)]
            a, b, c = xy[[i, k, l]]
            if cross(b-a, c-a) <= 1.e-12:
                continue
            test = xy[[u for u in left if u not in (i, k, l)]]
            if np.any((cross(b-a, test-a) >= -1.e-12) & (cross(c-b, test-b) >= -1.e-12)
                      & (cross(a-c, test-c) >= -1.e-12)):
                continue
            faces.append((i, k, l))
            left.pop(j)
            break
        else:
            raise ValueError("folded section")
    return np.vstack((faces, left)), xy


def add(bank, m, v, n, uv, f):
    # Palace.shader recognises developed stone coordinates at U >= 30.
    if m in ("stone", "limestone", "plaster"):
        uv = uv+[32., 0.]
    bank.append((m, v, n, uv, f))


def loft(bank, p, mats, loop=False, bevel=52., bed=None, shift=0):
    """Closed variable sweep. Preserve hard returns, smooth shared shoulders
    through both material boundaries and UV seams. Distances remain in metres.
    """
    rows, cols = p.shape[:2]
    if isinstance(mats, str):
        mats = [mats]*cols
    assert len(mats) == cols
    if loop:
        p = np.concatenate([p, np.roll(p[:1], shift, axis=1)])
    path = p.mean(axis=1)
    v = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    # For flattened outlines the centroid can be constant across rings.
    if np.min(np.diff(v)) < 1.e-6:
        v = np.r_[0., np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=2).mean(1))]
    a = p[:-1]
    b = np.roll(a, -1, axis=1)
    c = p[1:]
    d = np.roll(c, -1, axis=1)
    panel = np.cross(d-a, c-b)
    sign = np.sign(np.sum(panel*(a+b+c+d-2*(path[:-1]+path[1:])[:, None, :])))
    assert sign != 0.
    face = sign*norm(panel)
    threshold = np.cos(np.deg2rad(bevel))
    sf = np.concatenate([face[:1], norm(face[:-1]+face[1:]), face[-1:]])
    if loop:
        sf[0] = norm(face[0]+np.roll(face[-1], -shift, axis=0))
        sf[-1] = np.roll(sf[0], shift, axis=0)
    pre = np.roll(sf, 1, axis=1)
    smooth = (pre*sf).sum(2) > threshold
    edge = norm(pre+sf)
    left = np.where(smooth[..., None], edge, sf)
    right = np.roll(np.where(smooth[..., None], edge, pre), -1, axis=1)
    lengths = np.linalg.norm(np.roll(p, -1, axis=1)-p, axis=2)
    u = np.c_[np.zeros(len(p)), np.cumsum(lengths, axis=1)]
    start = 2*np.arange(len(p)-1)[:, None]
    triangles = np.vstack((start+[0,1,3], start+[0,3,2]))
    if sign < 0:
        triangles = triangles[:, ::-1]
    for j, mat in enumerate(mats):
        k = (j+1) % cols
        vs = p[:, [j, k]].reshape(-1, 3)
        ns = np.stack([left[:, j], right[:, j]], axis=1).reshape(-1, 3)
        uv = np.c_[u[:, j:j+2].ravel(), np.repeat(v, 2)]
        add(bank, mat, vs, ns, uv, triangles)
    if not loop:
        for i, orient in ((0, -sign), (-1, sign)):
            f, uv = cap_faces(p[i])
            if orient < 0:
                f = f[:, ::-1]
            x, y, z = p[i][f].transpose(1, 0, 2)
            ns = norm(np.cross(y-x, z-x).sum(0))
            add(bank, bed or mats[0], p[i], np.tile(ns, (cols, 1)), uv, f)


def ribbon(bank, path, n, profile, mats, loop=False, bevel=52.):
    side, up = frame(path, n, loop)
    x, depth = np.asarray(profile).T
    p = path[:, None]+side[:, None]*x[:, None]+up[:, None]*depth[:, None]
    loft(bank, p, mats, loop, bevel)

def ribs(bank, src):
    # One continuous section. Two quirks, an ovolo and a gilded arris. The
    # joints set the stone back by 2.2 mm and leave both gold fillets intact.
    half = [(.241,-.056),(.241,.018),(.236,.034),(.222,.048),
            (.174,.063),(.162,.083),(.158,.111),(.15,.136),(.136,.15),
            (.118,.152),(.099,.144),(.087,.152),(.071,.215),
            (.055,.238),(.036,.249),(.016,.253)]
    stone, light = "stone", "limestone"
    mat = [stone,stone,light,light,"brass",stone,stone,light,light,
           stone,stone,stone,light,light,light]
    u, d = np.array([(-x, y) for x, y in half]+half[::-1]).T
    mats = mat+["gold"]+mat[::-1]+[stone]
    joints = [.925,1.87,2.83,3.78,4.73,5.68,6.60,7.51]
    # Sample more densely on the tight springing curve than at the crown.
    s = [.154,.28,.39,.47,.60,.74]
    for i,joint in enumerate(joints):
        s.extend((joint-.008,joint,joint+.008))
        end = joints[i+1] if i+1<len(joints) else 8.32
        s.extend(np.linspace(joint,end,7 if i<2 else 6 if i<5 else 5)[1:-1])
    s = np.asarray(s+[8.32,8.39,8.49,8.56,8.66,8.83])
    r, h, nr, ny = section(s)
    def step(t):
        q = np.clip(t, 0., 1.)
        return q*q*(3.-2.*q)
    head = step((s-8.26)/.30)
    foot = 1.-step((s-.26)/.49)
    width = (.50+.50*r/7.5)*(1.+.135*foot+.21*head)
    height = (.72+.28*r/7.5)*(1.+.036*foot-.19*head)
    score = np.maximum(0., 1.-np.min(abs(s[:, None]-joints), axis=1)/.008)
    groove = score[:, None]*.0022*(abs(u)>.018)*(abs(abs(u)-.168)>.009)
    depth = height[:, None]*d-groove
    x = width[:, None]*u
    y = h[:, None]-ny[:, None]*depth
    z = r[:, None]-nr[:, None]*depth
    # Whole starting bed is contained by the AtticBase impost (r=.364);
    # at the eye its entire front returns into the masonry above the ring.
    foot_dist = np.hypot(x[0], z[0]-7.376)
    end_r = np.hypot(x[-1], z[-1])
    assert max(foot_dist) < .36 and min(y[0]) > 6.13
    drum = positions(src["OculusDrum"])[:29]
    floor = np.interp(end_r,drum[9:17,0],drum[9:17,1])
    ceiling = np.interp(end_r,drum[20:15:-1,0],drum[20:15:-1,1])
    assert min(end_r)>1.31 and max(end_r)<1.49
    assert np.all(y[-1] > floor+.01) and np.all(y[-1] < ceiling-.01)
    print("Rib seats, impost radius used and eye return R/Y", np.round(
          [max(foot_dist),min(end_r),max(end_r),min(y[-1]),max(y[-1])],4))
    for angle in (np.arange(8)+.5)*pi/4:
        c, b = np.cos(angle), np.sin(angle)
        grid = np.stack([x*c+z*b, y, z*c-x*b], axis=-1)
        loft(bank, grid, mats, bevel=43.)


def paintings(bank, src):
    # Follow the exact front vertices of every approved mural in the FBX.
    # Surface and UVs stay in place. A 2 mm overlap at the lip traps the
    # fresco edge while the rear return is seated in the original substrate.
    profile = [(-.002,-.012),(-.002,.012),(.005,.016),(.016,.014),
               (.024,.016),(.030,.023),(.037,.024),(.052,.010),(.057,-.011)]
    mat = ["plaster"]*3+["stone","brass","gold","brass","stone","stone"]
    for key in ["MuralsNorthEast","MuralsSouthWest"]:
        for mural in positions(src[key]).reshape(4,29,62,3):
            rim = np.vstack([mural[0,:30],mural[:-1,30],mural[-1,30:0:-1],mural[:0:-1,0]])
            q, n = surface(rim)
            assert np.max(abs(np.linalg.norm(rim-q, axis=1)-.009)) < .00001
            side, up = frame(q,n,True)
            lip = q+profile[1][0]*side+profile[1][1]*up-rim
            assert np.allclose((lip*side).sum(1),-.002,atol=1.e-5)
            assert np.allclose((lip*up).sum(1),.003,atol=1.e-5)
            ribbon(bank, q, n, profile, mat, loop=True, bevel=39.)


def secondary(bank):
    # Tangent-matched springing and elliptical upper arch.
    s = np.linspace(.312, 3.94, 19)[:-1]
    x = 1.66+1.01*((3.94-s)/(3.94-.312))**2
    t = np.linspace(0., pi/2, 19)[:-1]
    x = np.r_[x,1.66*np.cos(t)]
    s = np.r_[s,3.94+1.435*np.sin(t)]
    x = np.r_[-x,0.,x[::-1]]
    s = np.r_[s,5.375,s[::-1]]
    r, h, nr, ny = section(s)
    profile = [(-.074,-.034),(-.074,.011),(-.068,.023),
               (-.043,.028),(-.034,.041),(-.026,.057),(-.011,.065),
               (.003,.065),(.018,.057),(.031,.031),
               (.041,.026),(.054,.024),(.063,.013),(.064,-.032)]
    mat = ["stone","stone","brass","stone","limestone","limestone",
           "limestone","limestone","stone","brass","gold","stone","stone","stone"]
    for a in np.arange(8)*pi/4:
        b, c = np.sin(a+x/r), np.cos(a+x/r)
        q = np.c_[r*b,h,r*c]
        n = -np.c_[nr*b,ny,nr*c]
        ribbon(bank,q,n,profile,mat,bevel=43.)
        u, d = np.array([(-1,-.031),(-1,.025),(-.88,.048),(-.58,.066),
                         (-.35,.071),(-.10,.086),(.10,.086),(.35,.071),
                         (.58,.066),(.88,.048),(1,.025),(1,-.031)]).T
        rows = []
        for sk, w in [(5.288,.066),(5.305,.089),(5.356,.103),
                      (5.399,.117),(5.448,.107),(5.494,.119),(5.568,.141),(5.65,.12)]:
            rk, y, nk, hk = section(sk)
            theta = a+u*w/rk
            z = d*(.45+.55*np.clip((sk-5.277)/.069,0.,1.))
            rows.append(np.c_[(rk-nk*z)*np.sin(theta),y-hk*z,(rk-nk*z)*np.cos(theta)])
        loft(bank,np.asarray(rows),["stone"]+["limestone"]*4+["brass"]+["limestone"]*4+["stone"]*2)

def star(bank, original):
    """Recover each star's centre, aspect ratio and rays from its FBX loft.
    A shallow size coat returns into the web. Gilt bevels and burnished
    facets follow the intrados even at the wide points of the great stars.
    """
    outline = original[:len(original)//2]
    centre = outline.mean(0)
    axis, up = surface(centre)
    ray = outline-centre
    k = len(ray)
    major = k == 16
    large = np.max(np.linalg.norm(ray, axis=1)) > .076
    # A star carved in gesso shows a ridge down each ray. Keep the return
    # shallow, so the constellation remains part of the painted surface.
    idx = np.arange(k)
    valley = idx%2 == 1
    inner = np.where(valley, .58, .32)[:, None]
    outer = axis+ray
    s, n = surface(outer)
    under = s-n*.006
    s, n = surface(axis+.962*ray)
    lip = s+n*(.006 if large else .005)
    s, n = surface(axis+inner*ray)
    crest = s+n*np.where(valley, .009, .015 if large else .0105)[:,None]
    centre_height = .0185 if large else .012
    front = axis+up*centre_height
    back = axis-up*.006
    v = np.vstack([under, lip, crest, front, back])
    tangent = norm(ray[0])
    uv = (v-axis)@np.stack([tangent,np.cross(tangent,up)]).T
    j = (idx+1)%k
    faces = [np.c_[idx,j,j+k], np.c_[idx,j+k,idx+k],
             np.c_[idx+k,j+k,j+2*k], np.c_[idx+k,j+2*k,idx+2*k],
             np.c_[idx+2*k,j+2*k,idx*0+3*k], np.c_[j,idx,idx*0+3*k+1]]
    if np.dot(np.cross(ray[0],ray[1]),up) < 0:
        faces = [f[:, ::-1] for f in faces]
    # Keep the polished stars distinct from the quieter brass stippling.
    if large or major:
        groups = [("brass", faces[:2]), ("gold", faces[2:5]), ("brass", faces[5:])]
    else:
        # The smaller flecks have folded points but no intermediate crest.
        point = np.where(faces[4] == 3*k,3*k,faces[4]-k)
        groups = [("brass", faces[:2]), ("gold", [point]), ("brass", faces[5:])]
    for i,(mat, fs) in enumerate(groups):
        tri = np.vstack(fs)
        corners = v[tri]
        a, b, c = corners.transpose(1,0,2)
        n = norm(np.cross(b-a,c-a))
        if i==0:
            # Split the acute notches. Averaging the normals across a point
            # would make one of its two gilt sidewalls appear inside out.
            quad = np.c_[idx,j,j+k,idx+k]
            df = np.vstack([np.arange(k)[:,None]*4+off for off in ([0,1,2],[0,2,3])])
            if tri[0,0] != 0:
                df = df[:,::-1]
            side = norm(n[:k]+n[k:])
            add(bank,mat,v[quad].reshape(-1,3),np.repeat(side,4,axis=0),uv[quad].reshape(-1,2),df)
            continue
        # Ease the gold surface. The buried back shares a common normal.
        ns = np.zeros_like(v)
        for col in range(3):
            np.add.at(ns,tri[:,col],n)
        used, remap = np.unique(tri.ravel(),return_inverse=True)
        add(bank,mat,v[used],norm(ns[used]),uv[used],remap.reshape(-1,3))


def chart(bank, src):
    elements = parts(src["StellarCartography"])
    assert Counter(map(len,elements)) == {560:4,15:48,16:219,32:72,64:8,160:8,56:1,192:1}
    begin = len(bank)
    # A pair of sloped edges round each parallel down into the blue
    # plaster. These are shallow gilded bands, with no floating cords.
    for s,w in [(6.105,.015),(7.362,.023),(7.75,.014),(8.12,.026)]:
        theta = np.arange(160)*2*pi/160.
        prof = np.array([[-1.,-.009],[-1.,.004],[-.70,.008],[.45,.009],[.88,.007],[1.,-.009]])
        r,h,nr,ny = section(s+w*prof[:,0])
        rho = r-nr*prof[:,1]
        y = h-ny*prof[:,1]
        rings = np.stack([np.outer(np.sin(theta),rho),np.outer(np.ones_like(theta),y),
                          np.outer(np.cos(theta),rho)],axis=-1)
        loft(bank,rings,["brass","brass","gold","gold","brass","brass"],loop=True)
    for item in elements[4:-26]:
        if len(item) == 15:
            # The original bottom corners of each stroke determine the
            # hand-drawn path. Register intermediates on the actual curve.
            line = item.reshape(3,5,3)[:,:2].mean(axis=1)
            path = CubicSpline([0,.5,1],line)(np.linspace(0.,1.,6))
            q,n = surface(path)
            ribbon(bank,q,n,[(-.010,-.005),(-.010,.004),(-.005,.0065),
                              (.006,.006),(.010,.004),(.010,-.005)],"gold")
        else:
            star(bank,item)
    # The visible leaves sit above the shell chord. Their size coat
    # extends behind it, so grazing views cannot reveal a suspended edge.
    painted = np.vstack([p[f] for _,p,_,_,f in bank[begin:]])
    normals = np.vstack([n[f] for _,_,n,_,f in bank[begin:]])
    q, up = surface(painted)
    front = (up*normals).sum(2).mean(1) > .52
    depth = ((painted-q)*up).sum(2)
    assert np.min(depth[front]) > .0039 and np.max(depth[front]) < .019


def verify(bank):
    """Validate the joined solid after the same float32 rounding as Unity."""
    vertices, triangles, offset = [], [], 0
    for material,p,n,uv,tri in bank:
        assert np.allclose(np.linalg.norm(n,axis=1),1.,atol=1e-4),material
        vertices.append(p)
        triangles.append(tri+offset)
        offset += len(p)
    p = np.vstack(vertices).astype(np.float32)
    tri = np.vstack(triangles)
    _,weld = np.unique(p,axis=0,return_inverse=True)
    weld = weld.reshape(-1)
    t = weld[tri]
    edges = np.stack([t,np.roll(t,-1,axis=1)],axis=-1).reshape(-1,2)
    _,counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert np.all(counts==2) and len(np.unique(edges,axis=0))==len(edges),Counter(counts)
    a,b,c = p[tri].transpose(1,0,2)
    area = np.cross(b-a,c-a)
    assert np.min(np.linalg.norm(area,axis=1))>1.e-9
    graph = coo_matrix((np.ones(len(edges)), (edges[:,0],edges[:,1])))
    count, ids = connected_components(graph, directed=False)
    v0,v1,v2 = p[tri].astype(np.float64).transpose(1,0,2)
    volume = np.bincount(ids[t[:,0]], weights=(v0*np.cross(v1,v2)).sum(1)/6.)
    assert np.all(volume>0.), volume.min()
    n = np.vstack([piece[2] for piece in bank])
    scores = (norm(area)[:,None]*n[tri]).sum(2)
    assert scores.min()>0, (scores.min(),np.flatnonzero(scores<=0)[:20])
    print(count,"closed solids, minimum normal alignment",round(float(scores.min()),4))


def packed(bank):
    # Weld only vertices with identical position, UV and normal in each
    # material slot. Intentional creases and UV islands remain split.
    for mat in sorted(set(g[0] for g in bank)):
        blocks, faces, count = [], [], 0
        for m,p,n,uv,f in bank:
            if mat != m:
                continue
            blocks.append(np.c_[p,n,uv].astype("<f4"))
            faces.append(f+count)
            count += len(p)
        v, remap = np.unique(np.vstack(blocks),axis=0,return_inverse=True)
        tri = remap.reshape(-1)[np.vstack(faces)]
        yield mat,v[:,:3],v[:,3:6],v[:,6:],tri


def build():
    import oculus
    src = source()
    # Guard the ellipse parameters against an unnoticed edit to Env03.
    vault = positions(src["OctopartiteVault"]).reshape(192,63,3)[:,:45]
    q,n = surface(vault)
    assert np.max(abs(q-vault)) < 1.e-5
    # Check both possible diagonals of the imported quads. The gilding
    # must project beyond the faceted web even at the widest chord.
    for offset in (-1,1):
        mid = (np.roll(vault,offset,axis=0)[:,1:]+vault[:,:-1])*.5
        assert np.max(np.linalg.norm(surface(mid)[0]-mid,axis=2)) < .002
    bank = []
    for fn,args in [(ribs,(src,)),(paintings,(src,)),(secondary,()),(chart,(src,))]:
        group = []
        fn(group,*args)
        print(fn.__name__,sum(len(i[4]) for i in group))
        verify(group)
        bank.extend(group)
    oculus.build(bank,src)
    write_mesh(KEY,packed(bank))


if __name__ == "__main__":
    build()

