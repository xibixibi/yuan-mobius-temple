"""R01 floor, drawn in cm. Nibs and stems are continuous on the layout, not UV decals.

The ogee seed pods and the two alternating sizes of repeat refer to the structure
of Met 12.49.8 (219394, late 15th-century Italian velvet, see the local archive).
The split pomegranate also occurs on the D10 throw. Here the palette is dyed
wool, with the strongest light/dark divisions reserved for the inlaid stone.
"""
from pathlib import Path
from math import pi, sin, cos, degrees, sqrt, asin
import subprocess
import re

# Loom widths, four-sided stone joint and radial boundaries must agree with Palace.shader.
road, joint, marble, field = 96, 123, 304, 362
crimson = '#842934'
claret = '#64202c'
berry = '#9b3c44'
silk = '#bd7354'
buff = '#d09c71'
umber = '#521d2a'
reed = '#857351'
cream = '#ddc69f'
ochre = '#ae754e'

def fmt(v):
    return f'{v:.3f}'.rstrip('0').rstrip('.')

def draw(directory=None):
    from models import out
    folder = Path(__file__).resolve().parent
    if directory is None:
        svg, png = folder/'圣毯与晨祷石.svg', out/'Field.png'
    else:
        svg, png = Path(directory)/'圣毯与晨祷石.svg', Path(directory)/'Field.png'
    src = []
    append = src.append
    def group(transform):
        append(f'<g transform="{transform}">')
    def turn(angle, x=0, y=0, size=1):
        group(f'rotate({fmt(angle)}) translate({fmt(x)} {fmt(y)}) scale({fmt(size)})')
    def close():
        append('</g>')
    def define(name):
        append(f'<g id="{name}">')
    def use(name,x=0,y=0,scale=1,a=0):
        append(f'<use xlink:href="#{name}" transform="translate({fmt(x)} {fmt(y)}) rotate({fmt(a)}) scale({fmt(scale)})"/>')
    def circle(radius, fill='none', stroke='none', w=1, x=0, y=0):
        append(f'<circle r="{fmt(radius)}" cx="{fmt(x)}" cy="{fmt(y)}" fill="{fill}" stroke="{stroke}" stroke-width="{fmt(w)}"/>')
    def path(d,fill='none',stroke='none',w=1):
        append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{fmt(w)}"/>')
    def stripe(r,*bands):
        for color,width in bands:
            circle(r-width/2,'none',color,width)
            r-=width
        return r
    def reflect():
        for sign in [1,-1]:
            group(f'scale({sign} 1)')
            yield sign
            close()

    append('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="4096" height="4096" viewBox="-800 -800 1600 1600" stroke-linejoin="round" stroke-linecap="round">')
    append('<title>R01  石榴花格、双股绳沿与晨祷石</title>')
    append('<defs>')

    def rib(x,y,dx,dy,count,w,stroke,flip=1):
        """Short weft changes make one rake of leaf veins."""
        for j in range(count):
            px=x+j*dx
            py=y+j*dy
            length=w*(.65+.35*sin(pi*(j+1)/(count+1)))
            path(f'M{fmt(px)} {fmt(py)} l{fmt(length*flip)} {fmt(-length*.73)}','none',stroke,.72)

    # Three grounds share a setting-out line, but use different figured wefts.
    # The second and third scallop on each leaf turn the other way at the tip.
    def sprig(name,base,stem,shade,light,seed):
        define(name)
        path("M0 18 C-3 9 -17 6 -16 -6 Q-15 -15 -6 -18 L-10 -26 L-3 -23 L0 -30 L3 -23 L10 -26 L6 -18 Q15 -15 16 -6 C17 6 3 9 0 18Z",stem,shade,1.15)
        for side in reflect():
            path("M0 14 C3 5 19 3 13 -11 Q8 -18 0 -16 C10 -12 15 -2 0 14Z",light)
            path("M0 13 C11 -2 17 -10 0 -15Z",base)
            path("M0 17 Q17 12 19 1 Q21 -5 18 -10 Q26 -9 23 0 L27 -3 Q27 3 20 8 L24 8 C22 15 8 12 5 20Z",stem,shade,.9)
            path("M6 15 Q19 11 21 2 M0 -16 L5 -20", 'none',light,.95)
        for row,(y,n) in enumerate([(-11,1),(-6,2),(-1,3),(4,2),(9,1)]):
            for j in range(n):
                x=(j-(n-1)/2)*5.2
                path(f'M{x} {y-2.3} q4.4 2.4 0 4.6 q-4.4 -2.2 0 -4.6Z',light if (j+row)%3 else seed)
        circle(1.65,shade,x=0,y=-20)
        close()

    def folio(name,base,stem,shade,light,seed):
        define(name)
        # Stems rejoin the crown of the next repeat. Each scroll reverses at an eye.
        for side in reflect():
            path("M0 72 C2 53 14 52 27 46 C50 36 53 11 41 -10 C32 -27 3 -41 0 -72", 'none',shade,5.2)
            path("M0 72 C2 53 14 52 27 46 C50 36 53 11 41 -10 C32 -27 3 -41 0 -72", 'none',stem,2.9)
            path("M0 66 Q4 51 20 45 Q50 33 41 5", 'none',light,1.05)
            path("M5 -54 Q14 -48 20 -52 L16 -47 Q27 -49 37 -43 L32 -42 C51 -35 53 -19 44 -16 Q34 -13 34 -24 C34 -31 44 -31 43 -24 Q43 -22 40 -22 C44 -19 49 -25 38 -32 L37 -28 C29 -29 25 -33 24 -37 L25 -32 Q11 -38 5 -54Z",stem,shade,1.1)
            path("M12 -47 C23 -41 35 -42 42 -33 M28 -40 L34 -36",'none',light,1.1)
            path("M4 52 Q10 32 28 32 C45 30 41 6 33 9 Q28 10 31 16 C23 15 22 4 31 1 C46 -4 47 20 37 30 Q34 37 24 38 L28 40 Q18 43 13 42Z",stem,shade,1)
            path("M14 39 C24 34 32 38 39 24 M35 4 Q42 7 40 17",'none',light,1.15)
            path("M0 40 Q9 26 27 24 Q25 30 21 31 L23 32 Q8 29 2 50Z",seed,shade,.9)
            path("M0 -50 C8 -28 33 -24 31 -9 Q22 -12 21 -20 L19 -16 L14 -26 L14 -22 Q6 -26 0 -50Z",seed,shade,.85)
            path("M0 33 C6 23 26 23 24 12", 'none',light,1.4)
            path("M0 32 C3 18 39 10 23 -11 C18 -18 6 -16 12 -9 Q4 -9 6 -17 Q9 -24 19 -21 C37 -15 38 11 24 19 C14 25 7 23 0 32Z",stem,shade,.92)
            path("M14 -19 C27 -21 39 7 19 19",'none',light,1)
            rib(18,-43,1.92,.9,6,3.1,light)
            rib(39.8,26,.55,-1.76,6,2.25,light,-1)
            rib(16,37,2.1,-.68,5,2.1,light)
            for i,x in enumerate((32,39,45)):
                circle(1.22,light,x=x,y=-49+i*1.8)
        path("M0 23 Q9 32 0 42 Q-9 32 0 23Z",stem,shade,.9)
        path("M0 15 Q4 50 0 61 Q-4 50 0 15Z",light)
        if name=='oat':
            # A quiet second coverlet behind the red carpet: paired sheaves and a cypress.
            for sign in reflect():
                path('M0 10 Q19 -4 9 -12 Q6 -5 2 -5 L4 -9 L0 -18Z',light,shade,.94)
                path('M0 22 Q3 10 17 6 L12 12 L17 11 Q8 14 0 22Z',light,shade,1.02)
            path('M0 11 Q-8 -2 0 -19 Q8 -2 0 11Z',stem,shade,.88)
            path('M0 -11 L0 8','none',light,1.03)
        else:
            use(name+"pip",y=1,scale=.87)
        # Collar over the junction. Dye, rather than a gilt line, across the stem.
        path("M-6 58 L6 56 L6 61 L-6 63Z",stem,shade,1.15)
        path("M-5 61 L5 59",'none',light,.86)
        close()

    palettes = {
        'oat':('#cbb293','#c2a788','#c0a587','#d7bd9b','#d1b794'),
        'rose':(crimson,'#a84e48',claret,'#c17a59','#b9634b'),
        'deep':(crimson,'#a74645','#621f2c','#b96551','#a8584e')}
    for name,colors in palettes.items():
        if name!='oat':sprig(name+'pip',*colors)
        folio(name,*colors)

    # Offset ogees in the ground. Seamless on the 2 x 2 repeat.
    append('<pattern id="ground" patternUnits="userSpaceOnUse" width="160" height="230.4" x="-80" y="-115.2">')
    path("M0 0 H160 V230.4 H0Z",palettes['oat'][0])
    for row in range(5):
        for x in ([0,160] if row%2==0 else [80]):
            use('oat',x,row*57.6,.8)

    append('</pattern>')

    # Scrolling acanthus with a single split tendril, used only in narrow edgings.
    define('runner')
    path('M-20 0 C-8 -8 8 8 20 0','none',silk,1.35)
    path("M-18 0 Q-11 -9 -2 -6 L-4 -5 Q3 -5 5 -2 Q2 0 -4 -2 L-3 -1 Q-11 -4 -18 0Z",ochre)
    path("M-10 1 Q-6 6 0 3 Q3 5 11 4 Q4 8 -3 6 L-2 7 Q-9 7 -10 1Z",'#ac5545')
    path('M8 1 Q12 -6 16 -4 Q14 0 8 1Z',buff)
    circle(1.35,buff,x=-13,y=4.1)
    close()
    define('tie')
    path("M-3 -.92 H3 V.92 H-3Z",silk,claret,.59)
    close()
    define('knot')
    path('M0 -7 C2 -3 6 -5 8 0 C6 5 2 3 0 7 C-2 3 -6 5 -8 0 C-6 -5 -2 -3 0 -7Z',claret,silk,1.5)
    path("M0 -4 L4 0 L0 4 L-4 0Z",buff)
    close()
    append('</defs>')
    circle(1200,'url(#ground)')

    # Border below the wainscot. Give half the units a dark counter-turn.
    stripe(742,(umber,5),(ochre,2),(cream,2),(claret,5),('#38483d',38),(cream,2),(claret,4),(ochre,1.5))
    for i in range(96):
        turn(i*360/96,0,-709)
        path("M-23 0 C-5 18 5 -18 23 0",'none','#af8a5d',1.8)
        for side in [0,180]:
            turn(side)
            path('M-21 0 Q-10 -16 2 -12 L-2 -9 Q7 -12 14 -6 Q11 -4 3 -6 L8 -5 Q-6 -1 -10 -7Z','#98835f')
            path('M-17 -3 Q-11 -10 0 -9','none','#c1ad80',1.15)
            close()
        use('knot',scale=.85 if i%2 else 1.08)
        close()

    # Opus sectile. The joint locations follow the circular bed, not the bitmap axes.
    stripe(field,('#48332c',1.9),('#d8c2a0',3),('#77604c',1.1),('#28433e',4),('#ad9979',1.3),('#dbc9aa',36),('#a58c69',1.1),('#702d2f',4),('#ddc5a2',3),('#48332c',3))
    for i in range(56):
        turn(i*360/56,0,-332)
        path('M-18.6 .6 L0 -17.9 L18.6 .6 L0 18Z',('#702d2f','#2f4942')[i%2],'#836649',.7)
        path('M-15 .4 L0 -14.7 L15 .4 L0 15Z','none',('#914742','#4a5b51')[i%2],.85)
        close()

    # One carpet outline. Each longitudinal selvedge meets the roundel
    # at a corner held by a woven turn piece.
    def profile(inset):
        x=road-inset
        r=marble-inset
        y=fmt(sqrt(r*r-x*x))
        x,r=fmt(x),fmt(r)
        return f'M-{x} -805 H{x} V-{y} A{r} {r} 0 0 1 {x} {y} V805 H-{x} V{y} A{r} {r} 0 0 1 -{x} -{y}Z'
    for inset,dye in [(0,umber),(2,ochre),(3.5,cream),(4.8,claret),(7,silk),(8.1,umber),(25,silk),(26,berry),(28,claret),(29,crimson)]:
        path(profile(inset),dye)
    for side in [0,180]:
        turn(side)
        x,r=road-16.5,marble-16.5
        angle=degrees(asin(x/r))
        for i in range(18):
            turn(angle+(180-2*angle)*(i+.5)/18,0,-r,1.035)
            use('runner')
            close()
        for sign in [-1,1]:
            for j in range(13):
                use('runner',sign*x,301.5+j*40,1,90*sign)
            use('knot',sign*x,276.3,1.13,45)
        close()

    # Sections finish where the flanking scrolls cross the fruit-bearing stem.
    for angle in (0,180):
        turn(angle)
        for sign in reflect():
            path('M56 278 Q62 282 56 296','none','#ac5143',1.75)
        for i in range(4):
            turn(0,0,368+i*144)
            use('rose' if i%2==0 else 'deep')
            for sign in reflect():
                dye = '#ad5949' if i%2 else '#a84e48'
                path('M56 -72 C47 -57 52 -40 57 -28 C61 -14 52 -5 56 13 C62 38 64 49 56 72','none',claret,3.74)
                path('M56 -72 C47 -57 52 -40 57 -28 C61 -14 52 -5 56 13 C62 38 64 49 56 72','none',dye,1.7)
                path('M57 -29 Q52 -41 38 -39 L46 -35 L42 -35 Q48 -29 57 -29Z',dye,claret,.88)
                path('M55 -29 Q48 -36 45 -36','none',silk,.86)
                path('M55 3 Q48 -6 54 -14 Q56 -12 57 -10 L59 -12 Q62 -1 55 3Z',silk,claret,1)
                path('M55 -2 L56 -9','none',dye,.87)
                path('M58 61 Q54 52 54 47 Q52 38 41 39 L47 42 Q39 42 33 48 L40 47 Q52 49 58 61Z',dye,claret,.88)
                path('M57 59 Q47 38 20 48 Q24 42 35 42 L29 41 Q47 35 57 59Z','#a55544',claret,.86)
                path('M54 52 Q46 43 34 44','none',silk,.97)
                path('M8 55 C33 78 42 72 43 62 Q43 54 35 59 C34 58 34 63 39 62 C36 67 29 62 31 56 Q34 50 44 54 C52 59 46 75 33 72 L38 75 C23 74 19 67 8 55Z',dye,claret,1)
                path('M14 60 C30 75 47 72 45 60','none',silk,.95)
                path('M1 -67 Q16 -67 30 -55 L21 -56 Q28 -51 28 -46 Q18 -53 15 -51 L17 -55 L9 -53 Q9 -61 1 -67Z',dye,claret,.92)
                path('M4 -65 L19 -57','none',silk,1)
                path('M53 -47 Q40 -68 27 -55 L33 -54 L31 -51 Q43 -53 53 -47Z',reed if i%2 else silk,claret,.88)
                path('M36 -55 L45 -53','none',buff,.84)
            close()
        close()

    # An annular loom. Each repeat occupies 30 degrees; its working width
    # contracts from 143 cm to 74 cm towards the prayer stone. Warp the
    # drafting points, including the Bezier handles, into that same sector.
    def warp(d,fill='none',stroke='none',w=1):
        def point(m):
            angle=float(m[1])*pi/600
            radius=208-float(m[2])
            return ' '+fmt(radius*sin(angle))+' '+fmt(-radius*cos(angle))+' '
        path(re.sub(r'(-?[0-9.]+) +(-?[0-9.]+)',point,d),fill,stroke,w)

    def seed_head():
        # Ripe split fruit, on alternating stems.
        use('rosepip',0,-212,.95)
        for sign in reflect():
            warp('M0 20 C15 18 32 13 29 -12 Q39 -3 32 9 L34 8 C33 15 27 20 18 19 Q11 19 0 25Z','#b25d4d',claret,.92)
            warp('M11 18 C21 17 30 12 31 4','none',silk,1.12)
            rib(27,-218,.99,-1.54,5,2.72,silk,-1)
            warp('M0 -36 C7 -31 27 -28 25 -14 C25 -8 15 -7 17 -15 Q16 -11 21 -14 Q24 -18 14 -20 L17 -18 C8 -19 2 -31 0 -36Z','#a24b46',claret,.95)
            warp('M8 -28 L16 -23','none',silk,.92)
            warp('M0 31 Q9 21 23 23 L19 28 L22 27 Q21 32 13 31 Q6 30 0 38Z',berry,claret,.93)
            warp('M0 34 L13 26','none',silk,1)
        warp('M0 8 Q6 24 0 40 Q-6 24 0 8Z',buff,claret,.75)

    def lily_head():
        # Half-open white flame. The pale outline echoes the window and door inlays.
        for sign in reflect():
            warp('M0 29 C13 4 13 -7 24 -12 C38 -15 39 3 27 4 Q22 4 21 -1 Q24 1 26 -3 Q24 -6 19 -1 Q14 3 14 12 L17 8 Q11 20 0 29Z','#b8604c',claret,.94)
            warp('M5 20 C12 6 12 -4 23 -8 Q31 -12 32 -3','none',buff,1)
            warp('M2 30 Q17 25 22 12 Q29 6 34 9 Q27 11 30 16 Q22 23 18 24 L22 25 Q16 28 9 27Z','#9c6652',claret,1)
            warp('M12 25 Q19 20 26 14','none','#c88e61',.93)
            warp('M0 6 C6 -11 18 -16 21 -29 L17 -28 Q23 -32 18 -38 Q19 -34 14 -32 Q13 -26 9 -25 C3 -22 8 -9 0 6Z',reed,claret,.96)
            warp('M8 -14 L16 -29','none',silk,1)
        warp('M0 22 C4 11 2 -5 7 -15 C10 -23 3 -28 0 -42 C-3 -28 -10 -23 -7 -15 C-2 -5 -4 11 0 22Z','#b45f49',claret,1.24)
        warp('M0 10 Q-8 -17 0 -34 Q8 -17 0 10Z',buff)
        for sign in reflect():
            rib(.45,-204,.06,-2.7,9,2.46,silk)
            rib(21,-208,1.03,-1.36,4,1.88,silk)
        warp('M-6 28 L6 26 L6 31 L-6 33Z',silk,claret,1)

    for i in range(12):
        turn(i*30)
        # Plain space between lobes leaves room for the unfurling secondary vine.
        warp("M0 -62 C13 -42 40 -36 40 0 C40 28 15 45 0 60 C-15 45 -40 28 -40 0 C-40 -36 -13 -42 0 -62Z",('#74252f','#7d2631')[i%2])
        for sign in reflect():
            stem='M0 -62 C9 -42 40 -37 40 0 C40 28 15 45 0 60'
            warp(stem,'none',claret,4.1)
            warp(stem,'none','#ae5749',2.25)
            # Sleeved binders stop before the tip of each returning stalk.
            for x,y in [(38.8,-7.3),(39.3,-4.5),(35.7,16.2),(34.6,19.0)]:
                a=pi*x/600
                use('tie',(208-y)*sin(a),-(208-y)*cos(a),1,35 if y>0 else 3)
            warp('M0 -60 C8 -44 21 -43 32 -26 Q27 -36 13 -39 L18 -37 Q6 -39 0 -60Z',silk,claret,.95)
            warp('M14 -34 Q30 -30 32 -16 Q27 -19 26 -17 L23 -23 L22 -20 Q16 -24 14 -34Z','#b45e4d',claret,1)
            warp('M30 25 Q23 38 10 41 L18 36 L15 36 Q19 31 30 25Z',silk,claret,.85)
            warp('M0 39 Q4 43 16 42 L10 48 L9 45 Q5 50 0 55Z','#ab514a',claret,1)
            for x,y in [(6,-37),(11,-34),(27,-11)]:
                a=x*pi/600
                circle(1.17,silk,x=(208-y)*sin(a),y=-(208-y)*cos(a))
        if i%2: lily_head()
        else: seed_head()
        turn(15)
        for sign in reflect():
            # Tip of the tendril folds towards the second cut, never across the pod.
            warp('M0 -6 C0 -27 2 -34 10 -45 C20 -60 29 -53 26 -47 Q23 -43 20 -48 Q21 -43 25 -44 C20 -38 14 -45 17 -49 C10 -43 7 -37 5 -32 L10 -37 Q9 -30 4 -28 L7 -29 Q2 -24 0 -6Z','#ad5749',claret,.83)
            warp('M0 -27 Q10 -51 16 -51','none',silk,.96)
            warp('M0 -37 Q4 -52 16 -58 Q8 -58 0 -53Z','#936452',claret,.83)
            warp('M0 8 Q1 31 18 37 L14 37 Q15 41 18 42 C29 44 30 57 20 57 C16 57 14 51 19 50 Q19 54 23 52 Q24 48 18 46 C6 43 2 32 0 8Z','#ad5749',claret,.89)
            warp('M0 38 Q5 45 14 49 Q9 54 6 52 L9 56 Q5 57 0 52Z','#a8664e',claret,.79)
            warp('M0 -47 L8 -55 M2 42 L12 49','none',silk,.82)
        warp('M0 -22 Q8 -16 0 -9 Q-8 -16 0 -22Z',silk,claret,.91)
        warp('M0 18 Q9 29 0 42 Q-9 29 0 18Z',silk,claret,.94)
        warp('M0 24 Q4 29 0 36 Q-4 29 0 24Z',umber)
        warp('M0 -18 Q4 -14 0 -12 Q-4 -14 0 -18Z',reed)
        use('knot',0,-208,.93)
        use('knot',0,-148,.62)
        use('knot',0,-268,.63)
        close()
        close()

    # Finish the hand-sewn junction. The two furrows come in from the runner
    # and branch opposite the outermost pair of small counter-turns.
    for angle in (0,180):
        turn(angle)
        for sign in reflect():
            path("M0 -296 Q4 -277 24 -283 C35 -285 29 -293 25 -289 C28 -289 25 -283 18 -285 Q22 -287 19 -289 Q13 -285 8 -291 Q5 -294 0 -296Z",'#b4604c',claret,1.05)
            path("M30 -281 C39 -288 50 -287 59 -279 L55 -279 Q58 -275 61 -275 Q58 -266 50 -276 L50 -271 Q43 -281 30 -281Z",'#ad5648',claret,.91)
            path("M16 -279 Q32 -285 46 -279",'none',silk,.98)
            path("M0 -271 Q7 -282 21 -280 Q13 -279 11 -275 L6 -275 L6 -271Z",silk,claret,.95)
        use('knot',0,-282,.89)
        close()

    # The outline of the morning stone and its restrained intarsia survive low mip levels.
    stripe(139,(claret,2),(ochre,1.2),(umber,10),(silk,1),(claret,2.1))
    for i in range(44):
        turn(360*i/44,0,-132.8)
        path('M-9.55 0 Q-4.775 -6 0 0 Q4.775 6 9.55 0','none',silk,1.32)
        path('M-9.55 0 Q-4.775 6 0 0 Q4.775 -6 9.55 0','none',ochre,1.32)
        path('M-3 -2.57 L3 2.57','none',umber,2.42)
        path('M-3 -2.57 L3 2.57','none',buff,1.14)
        close()
    circle(joint,'#e5d2b6','#9b7959',1.25)
    circle(118,'none','#ba9c79',.92)
    circle(116,'none','#cab290',.6)
    for i in range(4):
        turn(i*90)
        # Each lance is inlaid in two pieces, alternating the cut of the pale stone.
        for side in reflect():
            path("M0 -7 C2 -23 25 -35 18 -57 C15 -67 3 -78 0 -111Z",'#f2e5cd' if side==1 else '#debf94','#b28b60',1.04)
            path("M0 -21 C7 -35 15 -44 12 -57 C11 -62 5 -69 0 -79Z",'#d6b88b' if side==1 else '#efdfc4','#b99869',.82)
        turn(45)
        for side in reflect():
            path('M0 -9 Q3 -26 22 -33 Q39 -39 38 -55 C37 -67 24 -67 27 -58 C20 -65 30 -76 39 -66 Q54 -48 29 -33 L35 -33 Q8 -25 0 -9Z','#ead6b6','#b7946b',1)
            path('M0 -23 C2 -45 19 -41 13 -66 L10 -63 Q14 -72 0 -89Z','#f1e0c3' if side==1 else '#ddc190','#b79264',.96)
        close()
        close()
    circle(9,'#e2cba9','#ad8960',1.1)
    circle(5.5,'#f1e5cc','#bb9e77',.79)
    append('</svg>')
    svg.write_text('\n'.join(src)+'\n',encoding='utf8')
    node = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    task = "require(process.argv[1]+'/node_modules/sharp')(process.argv[2]).removeAlpha().png().toFile(process.argv[3])"
    subprocess.run([str(node/'bin/node.exe'),'-e',task,str(node),str(svg),str(png)],check=True)

if __name__=='__main__':
    draw()
