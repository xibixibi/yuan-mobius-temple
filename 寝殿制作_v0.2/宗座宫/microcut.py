"""R01. Repeatable fine finishes for Yuan/Palace. Requires NumPy and Pillow.

Run directly. RG stores tangent-space normal XY (green points up in UV),
B the relative reflectance and A the smoothness variation, all linear.
In sawn stock A instead carries the cross-cut figure for exposed end grain.
Coarser features and the actual patterns remain in the existing atlases.
"""
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import numpy as np
from PIL import Image


OUT = Path(__file__).resolve().parents[1] / 'U/Assets/StreamingAssets/Palace'
N = 512
Y, X = np.mgrid[:N, :N].astype('f') / N
TAU = 2 * np.pi


def fields(seed):
    rng = np.random.default_rng(seed)

    def sample(nx, ny=None, x=X, y=Y):
        ny = ny or nx
        a = rng.standard_normal((ny, nx), dtype='f')
        u, v = x * nx, y * ny
        i, j = np.floor(u).astype('i'), np.floor(v).astype('i')
        u, v = u - i, v - j
        u, v = u*u*(3-2*u), v*v*(3-2*v)
        p = a[j % ny, i % nx]*(1-u) + a[j % ny, (i+1) % nx]*u
        q = a[(j+1) % ny, i % nx]*(1-u) + a[(j+1) % ny, (i+1) % nx]*u
        return ((1-v)*p + v*q).astype('f')

    return sample


def pack(name, relief, pigment, finish):
    # Centre the colour and gloss components to keep the original albedo at
    # distance. Differentiate with wrapped neighbours, including both seams.
    def slope(axis):
        return (np.roll(relief, -1, axis) - np.roll(relief, 1, axis)) * .5
    dx, dy = slope(1), slope(0)
    size = np.sqrt(1 + dx*dx + dy*dy)
    image = np.stack([-.5*dx/size, .5*dy/size,
                      pigment - pigment.mean(), finish - finish.mean()], -1)
    pixels = np.clip(np.rint(255 * (.5 + image)), 0, 255).astype('uint8')
    path = OUT / (name + '.png')
    Image.fromarray(pixels).save(path, compress_level=5)
    meta = path.with_suffix('.png.meta')
    if not meta.exists():
        guid = uuid5(NAMESPACE_URL, 'yuan/palace/' + name).hex
        meta.write_text('fileFormatVersion: 2\nguid: ' + guid +
                        '\nDefaultImporter:\n  externalObjects: {}\n  userData:\n'
                        '  assetBundleName:\n  assetBundleVariant:\n', encoding='utf-8')


def sawn():
    # ≈20 cm. The vessels are broken, variably filled by wax and aligned
    # with the same slowly wandering latewood lines as the fine fibres.
    g = fields(719)
    y = Y + .005*g(3, 5) + .0015*g(7, 18) + .00045*g(18, 50)
    late = .5 + .5*np.cos(TAU*(y*29 + .17*g(4, 12)))
    fibre = g(16, 410, X, y) + .39*g(6, 147, X, y)
    vessels = np.maximum(0, g(63, 321, X, y) + .19*fibre - .83) * (.57 + .55*late)
    glints = g(11, 108, X, y) * np.maximum(0, g(7, 13) + .28)
    # End grain: curved growth fronts, with fine open pores on earlywood.
    rings = .5 + .5*np.cos(TAU*(27*Y + 2*np.sin(TAU*X) + .31*g(4, 11)))
    cut = .087*rings - .17*rings**8 - (.08+.13*rings)*np.maximum(0, g(388)-.72)
    pack('PoreCut', .102*fibre - .63*vessels + .052*glints,
         .076*fibre + .034*glints - .34*vessels - .035*late, cut)


def marble():
    # Calcite along an irregular vein, interrupted by tiny dark inclusions
    # and isolated open pinholes. Crystals take a finer polish than matrix.
    g = fields(321)
    strata = g(8, 13) + .45*g(21, 42) + .17*g(69, 118) + .056*g(262)
    vein = np.exp(-np.abs(strata)*8) * np.clip(g(8)+.55, 0, 1)
    chip = g(148) + .47*g(378)
    mica = np.maximum(0, chip-.77) * (.54 + vein)
    pinhole = np.maximum(0, g(215) + .41*g(76) - 1.48)
    speck = .55*g(475) + .31*g(27, 164)
    pack('CalciteCut', .086*speck + .132*mica - .88*pinhole - .077*vein,
         .089*speck + .12*vein + .13*mica - .39*pinhole,
         .072*g(27) + .153*mica + .17*vein - .32*pinhole + .047*speck)


def alloy():
    g = fields(591)
    rng = np.random.default_rng(821)
    # Burnisher tracks following the tool's arc, with a fine abraded centre
    # and a slight raised lip. Toroidal offsets let strokes cross map edges.
    track = np.zeros_like(X)
    for _ in range(83):
        x = (X + rng.random()) % 1 - .5
        y = (Y + rng.random()) % 1 - .5
        t = x / rng.uniform(.012, .109)
        dist = (y - rng.normal(0, .16)*x - rng.normal(0, .66)*x*x) * rng.uniform(390, 700)
        profile = np.exp(-dist*dist) * (1 - .68*dist*dist)
        track += profile*np.maximum(0, 1-t*t) * rng.uniform(.37, 1)
    brush = g(17, 386) + .31*g(37, 481)
    cup = np.maximum(0, g(22) - .32)
    peen = g(86)
    pack('PlanishCut', -.38*cup + .058*brush - .46*track + .051*peen,
         .036*brush - .119*track - .044*cup + .024*peen,
         .095*brush - .35*track - .15*cup + .069*peen)


def loom():
    # One over / one under. Width and drift vary independently as threads
    # enter the cloth. Local slubs stretch along the yarn, not across it.
    g = fields(103)
    u = 116*X + .12*g(32, 5) + .052*g(124, 21)
    v = 104*Y + .14*g(5, 41) + .057*g(27, 96)
    a, b = np.cos(TAU*u), np.cos(TAU*v)
    over = .5 + .5*np.cos(np.pi*u)*np.cos(np.pi*v)
    warp, weft = g(228, 19), g(21, 211)
    knot = over*(a + .4*warp) + (1-over)*(b + .42*weft)
    twist = np.cos(TAU*(v*2-u))
    pack('LoomCut', .248*knot + .044*(a+b) + .041*twist,
         .154*knot + .034*twist + .043*(warp + weft),
         .13*knot + .19*(over-.5) + .05*twist)


def pile():
    # Looser staggered wool knots and the clipped fine ends of the pile.
    g = fields(876)
    x = 89*X + .27*g(81, 28)
    y = 74*Y + .25*g(32, 66)
    knot = np.cos(TAU*y) + .79*np.cos(TAU*(x+.24*np.cos(np.pi*y)))
    wool = .42*g(306, 175) + .43*g(497, 380) + .23*g(142, 73)
    lay = g(23, 15)
    pack('PileCut', .142*knot + .355*wool + .088*lay,
         .082*knot + .19*wool + .039*lay,
         .057*knot + .139*wool + .078*lay)


if __name__ == '__main__':
    for generate in (sawn, marble, alloy, loom, pile):
        generate()
