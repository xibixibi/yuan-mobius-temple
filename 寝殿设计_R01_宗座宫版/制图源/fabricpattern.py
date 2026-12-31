"""宗座宫寝殿 · 织绒、锦、麻、壁毯与书饰。图幅 600 × 300；坐标单位只表示图案比例。
馆藏只参照材料、布局与工艺。轮廓、茎叶、动物及织纹由此文件独立绘制。
"""
from math import cos, sin, pi
from random import Random


def n(x):
    return "%g" % round(x, 2)


def paint(c):
    if c.startswith("@"):
        return "url(#" + c[1:] + ")"
    if c in ("none", "inherit"):
        return c
    return "#" + c


def p(d, c="none", s="", w=1):
    line = (' stroke="%s" stroke-width="%s"' % (paint(s), n(w))) if s else ''
    return '<path d="%s" fill="%s"%s/>' % (d,paint(c),line)


def e(x,y,a,b,c,s="",w=1,t=0):
    line = (' stroke="%s" stroke-width="%s"' % (paint(s),n(w))) if s else ''
    rot = ' transform="rotate(%s %s %s)"' % (n(t),n(x),n(y)) if t else ''
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s%s/>' % (
        n(x),n(y),n(a),n(b),paint(c),line,rot)


def r(x,y,a,b,c,opacity=1):
    q=' opacity="%s"'%n(opacity) if opacity<1 else ''
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s/>' % (
        n(x),n(y),n(a),n(b),paint(c),q)


def g(content,x=0,y=0,ang=0,k=1,sy=None):
    return '<g transform="translate(%s %s) rotate(%s) scale(%s %s)">%s</g>' % (
        n(x),n(y),n(ang),n(k),n(k if sy is None else sy),content)


def defn(name,content):
    return '<g id="%s">%s</g>'%(name,content)


def use(name,x=0,y=0,ang=0,k=1,sy=None):
    return g('<use xlink:href="#%s"/>'%name,x,y,ang,k,sy)


def pair(name,x=0,y=0,k=1):
    return use(name,x,y,0,k,k)+use(name,x,y,0,-k,k)


def grad(name,colors,angle=0):
    q='<linearGradient id="%s" gradientTransform="rotate(%s .5 .5)">'%(name,n(angle))
    for i,c in enumerate(colors):
        q+='<stop offset="%s" stop-color="#%s"/>'%(n(i/(len(colors)-1)),c)
    return q+'</linearGradient>'


def tile(name,w,h,b):
    return '<pattern id="%s" patternUnits="userSpaceOnUse" width="%s" height="%s">%s</pattern>'%(name,w,h,b)


def wrap(code,defs,picture,power=.19):
    weave=tile(code+'loom',6,6,p('M0 1H6M0 4H6',s='201017',w=.82)+p(
        'M1 0V3M4 3V6M0 4.9H2M3 1.9H5',s='fff4cd',w=.64))
    return ('<g xmlns:xlink="http://www.w3.org/1999/xlink" stroke-linecap="round" stroke-linejoin="round">'
            '<defs><clipPath id="%sedge"><rect width="600" height="300"/></clipPath>%s%s</defs>'
            '<g clip-path="url(#%sedge)">%s%s</g></g>'%(
            code,defs,weave,code,picture,r(0,0,600,300,'@'+code+'loom',power) if power else ''))


def velvet():
    gold='@T01g'
    sh='673736'
    gl='e6cba4'
    defs=grad('T01g',['956846','c89f78','d5b78d','ae805d','e3c59d'],20)
    defs+=grad('T01b',['602829','893b37','753431','8e4540','602b2b'],15)
    # 一枚覆瓦状双叶。叶缘金丝回钩，内填丝绒露底。
    leaf=p('M0 2C-4-5-15-5-15-14Q-9-9-7-11C-17-17-13-25-19-30C-5-27 0-19 1-11C2-19 7-24 13-26Q10-21 13-18C15-10 6-7 5-7Q9-8 12-8C12-3 4-4 0 2Z',gold,sh,1)
    leaf+=p('M0 1Q-1-14-13-24M0-5Q5-9 10-20M-1-4L-11-10',s='7c4b37',w=1.2)
    leaf+=p('M-2-1Q-3-13-12-21M3-6Q7-10 9-15',s=gl,w=.83)
    defs+=defn('T01leaf',leaf)
    # 从一处结带向两侧出枝，尖拱曲线在中腰错位穿插。
    d='M0 2C19 41 103 69 95 155Q89 226 0 298'
    branch=p(d,s=sh,w=12)+p(d,s=gold,w=9)+p(d,s='81523b',w=5.3)+p(d,s='dfc095',w=1.7)
    for a,b,t in [(30,36,-40),(72,74,-34),(96,149,2),(82,200,27),(45,257,39)]:
        branch+=use('T01leaf',a,b,t,.85)
    branch+=p('M94 152C78 130 60 99 77 79Q52 85 59 107Q35 68 61 56Q85 48 87 65Q90 80 77 75Q92 73 83 65Q67 54 65 76Q93 81 94 152Z',gold,sh,1.2)
    for y in [0,300]:
        branch+=g(p('M-9 2Q34 1 51 15C45 25 33 23 26 21Q22 31 9 23L0 8Z',gold,sh,1)
                  +p('M0 4L41 17M17 10L20 20M25 12L33 20',s=sh,w=1),0,y,0,1,-1 if y else 1)
    defs+=defn('T01limb',branch)

    # 果实旁的卷萼、雌蕊与种子分层，外缘卷草与花格连接。
    sep=p('M0 220C7 205 44 201 58 169Q68 154 57 144Q54 164 42 166Q47 149 40 137C55 144 63 127 55 121Q64 123 68 130C73 116 64 100 51 97C66 87 42 66 34 86C39 79 53 85 44 92Q31 100 29 85C25 68 46 61 55 74Q63 80 60 91C78 107 70 131 68 142C86 176 50 200 34 204Q18 208 12 227Z',gold,sh,1)
    sep+=p('M5 213C29 203 52 194 61 168M44 174Q48 161 46 154M62 103Q63 114 58 117',s='714131',w=1.3)
    for x,y,t in [(13,205,32),(32,198,42),(48,187,55),(59,174,64)]:
        sep+=e(x,y,7,2.2,gl,t=-t)
    sep+=p('M0 68Q26 66 25 83T47 109M8 64Q22 47 34 64Q26 59 25 68Q17 61 8 64Z',s=gold,w=2.2)
    defs+=defn('T01calyx',sep)
    fruit=pair('T01calyx')
    fruit+=p('M-10 108Q-15 95-26 89L-9 92L-12 77L0 88L12 77L9 92L26 89Q15 95 10 108C61 122 44 186 0 194C-44 186-61 122-10 108Z',gold,sh,1.5)
    fruit+=p('M0 185C-34 175-49 132-9 113Q0 109 9 113C49 132 34 175 0 185Z','833735','edd1a1',2.2)
    fruit+=p('M0 185Q-9 159 0 113Q9 159 0 185M-7 106Q0 104 7 106',s='c69c7a',w=2)
    for j,nn in enumerate([1,2,3,3,2,1]):
        for s in [-1,1]:
            for k in range(nn):
                x=s*(7.2+k*8.5+(j==1)*2)
                y=120+10.5*j+.78*k
                fruit+=e(x,y,3.2,4.7,gold,sh,.45,s*22)+e(x-.5,y-1.5,.93,1.6,gl)
    fruit+=use('T01leaf',0,248,0,1.21)+use('T01leaf',0,251,180,.84)
    fruit+=e(0,55,4.8,7.3,gold,sh,.7)+e(0,44,2,2.4,gl)
    defs+=defn('T01fruit',fruit)
    sprig=p('M0 0Q-10-51 21-75Q63-90 58-48Q47-27 23-35Q17-46 25-50Q21-35 34-36',s=gold,w=3.7)
    for x,y,t,k in [(2,-15,-72,1.06),(5,-52,-40,1.21),(22,-74,28,.99),(54,-58,93,1.08),(52,-40,136,.75)]:
        sprig+=use('T01leaf',x,y,t,k)
    defs+=defn('T01sprig',sprig)
    bg=r(0,0,600,300,'@T01b')
    for x in [0,200,400,600]:
        bg+=pair('T01sprig',x,111,.93)+g(pair('T01sprig',x,102,.85),0,300,0,1,-1)
        bg+=use('T01leaf',x,38,180,1.06)
    for x in [100,300,500]:
        bg+=pair('T01limb',x,0,1)+use('T01fruit',x,39,0,.87,.80)
        for sign in [-1,1]:
            bg+=use('T01leaf',x+26*sign,255,sign*38,1.07)
        bg+=use('T01leaf',x,272,0,1.11)
    return wrap('T01',defs,bg,.157)

def birds():
    ivory='e7d2ae'
    edge='2f414b'
    gold='bf9869'
    red='ae6252'
    blue='76918b'
    defs=grad('T02b',['344857','536671','384e62','425968'],77)
    # 以拟稿靠枕的浅色长尾鸟为主，羽尖和腹部用少量淡赭补纬。
    bird=p('M-60 16L-62 42L-48 43M-62 42L-74 47M-85 22L-92 45L-79 47M-92 45L-97 50',s=gold,w=2.8)
    bird+=p('M-99-9L-179 77L-146 64L-160 81L-126 63L-130 73L-71 27Z',ivory,edge,1.9)
    bird+=p('M-168 69L-96 7M-148 70L-86 20M-118 60L-93 32',s=gold,w=1.4)
    bird+=p('M-32-52L-7-45L-32-43Z',gold,edge,1)
    bird+=p('M-26-43Q-36-34-30-17C-21 22-65 44-101 23L-133 9Q-115-28-76-18C-47-13-61-33-56-48C-50-71-28-58-26-43Z',ivory,edge,2)
    bird+=p('M-53-40Q-45-37-34-42M-54-36Q-40-33-35-38',s=red,w=1.4)
    bird+=e(-38,-50,4,4,edge)+e(-37,-51,1,1,ivory)
    bird+=p('M-46 1Q-53-25-92-14C-117-8-112 7-138 13C-120 13-108 20-93 11Q-100 22-110 23Q-56 32-46 1Z','d2b68e',edge,1.5)
    for k in range(4):
        bird+=g(p('M-25 9Q-8-4 26-4Q-11 6-25 9Z',ivory),-97+6*k,-10+6*k,8-3*k,.94)
    bird+=p('M-27-7Q-28 15-56 22M-56-21L-47-16M-54-25L-46-21',s=gold,w=1.6)
    defs+=defn('T02bird',bird)

    leaf=p('M0 0C14-30 32-21 41-40Q45-8 0 0Z','708476',edge,1.3)
    leaf+=p('M2-3Q24-12 38-32M19-13L25-24M26-17L35-19',s=ivory,w=.91)
    defs+=defn('T02leaf',leaf)
    tulip=p('M0 4Q-20 0-24-27Q-13-24-10-17L0-40L10-17Q13-24 24-27Q20 0 0 4Z',red,ivory,1.45)
    tulip+=p('M0-1L-13-16L-5-13L0-29L5-13L13-16Z',gold)
    tulip+=p('M-11-2Q-17-8-19-16M11-2Q17-8 19-16',s=ivory,w=1.15)
    defs+=defn('T02bud',tulip)
    limb=p('M0 7C49 3 29 87 135 63Q177 55 218 17M112 68Q155 103 174 74Q219 75 248 27M167 75Q209 49 225 60T248 96',s=gold,w=2.6)
    limb+=p('M67 53Q32 68 42 93Q54 110 65 98Q77 88 57 83M0-91Q54-109 78-76T153-88M169-19Q214-7 211-73T233-101',s=gold,w=2.7)
    for x,y,a,k in [(52,41,-23,.73),(43,78,201,.6),(76,62,110,.75),(147,79,81,.85),(177,75,88,.59),(203,59,64,.76),(223,60,67,.53),(241,48,-9,.81),
                    (33,-97,55,.74),(93,-68,24,.69),(134,-70,101,.85),(209,-44,-61,1.07),(211,-72,77,.64),(180,-18,66,1.1)]:
        limb+=use('T02leaf',x,y,a,k)
    for x,y,t,k in [(55,88,164,.71),(242,87,144,.56),(155,-87,26,.71),(230,-98,71,.85),(213,22,47,.73)]:
        limb+=use('T02bud',x,y,t,k)
    for x,y,ss in [(116,-65,1),(174,77,1.28),(200,-8,.74)]:
        for j in range(5):
            a=j*2*pi/5
            limb+=e(x+ss*7*cos(a),y+ss*7*sin(a),4.1*ss,4.1*ss,red,ivory,.81)
        limb+=e(x,y,3.4*ss,3.4*ss,gold)
    defs+=defn('T02limb',limb)
    tree=p('M0 72V-42M-32 61Q0 74 32 61M-7 62Q-11 40-29 42M7 62Q11 40 29 42',s=gold,w=3.1)
    tree+=pair('T02limb')+pair('T02bird',0,-1,1.32)
    tree+=p('M0-62Q-47-57-7 16Q-20 10-19 32Q-3 24 0 42Q3 24 19 32Q20 10 7 16Q47-57 0-62Z',red,ivory,1.5)
    tree+=use('T02bud',0,-12,0,1)+use('T02bud',0,84,180,.68)
    for i in [-1,1]:
        tree+=use('T02leaf',0,56,0,.84*i,.76)
    pic=r(0,0,600,300,'@T02b')+g(tree,300,150,0,1.06)
    for i in [-1,1]:
        band=r(0,11,600,1.7,gold)+r(0,6,600,.9,ivory)
        for j in range(24):
            band+=g(p('M0 9L12.5 5L25 9L12.5 13Z',red,gold,.78),j*25)
        pic+=g(band,0,0 if i==1 else 300,0,1,i)
    return wrap('T02',defs,pic,.129)

def steps(poly):
    """将轮廓按双综织带的方格化边界编成水平纬线。"""
    y0=min(a[1] for a in poly)
    y1=max(a[1] for a in poly)
    d=''
    for y in range(y0,y1):
        marks=[]
        for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1]):
            if min(y1,y2)<=y<max(y1,y2):
                marks.append(round(x1+(x2-x1)*(y+.5-y1)/(y2-y1)))
        marks.sort()
        for lo,hi in zip(marks[::2],marks[1::2]):
            if hi>lo:
                d+='M%d %dh%dv1.06H%dZ'%(lo,y,hi-lo,lo)
    return d


def linen():
    # 蓝白纬纹按整格推进。水禽衔接，草叶隔出花回。
    paper='e4d8bf'
    blue='304961'
    light='5d7587'
    def stitches(lines):
        d=''
        for seq in lines:
            for (a,b),(x,y) in zip(seq,seq[1:]):
                count=max(abs(x-a),abs(y-b))
                for t in range(count):
                    d+='M%d %dh1.06v1.06h-1.06Z'%(round(a+t*(x-a)/count),round(b+t*(y-b)/count))
            d+='M%d %dh1.06v1.06h-1.06Z'%(x,y)
        return d
    # 织带从鹿群改为排开的长颈水禽，尾部撇开三根错阶纬线。
    animal=steps([(4,6),(8,4),(13,5),(14,8),(11,14),(13,16),(18,14),(24,13),(31,8),(28,14),
                  (34,12),(27,18),(33,17),(25,21),(12,21),(8,18),(8,12),(11,8),(9,7),(3,8)])
    animal+=stitches([[(13,21),(13,25),(10,25)],[(18,21),(19,25),(16,25)],
                      [(1,23),(3,18),(1,12),(0,9)],[(2,21),(5,18),(5,15)],
                      [(1,25),(5,23),(7,23)],[(24,25),(26,23),(31,23),(36,19)],
                      [(21,7),(18,4),(21,1),(24,4),(21,7)]])
    lightline=stitches([[(12,18),(19,17),(26,13)],[(16,19),(21,19),(25,17)]])
    motif=p(animal,paper)+p('M9 5h2v1.5H9Z'+lightline,blue)
    defs=defn('T03waterbird',motif)

    defs+=tile('T03linen',15,12,r(0,0,15,12,paper)+r(0,0,15,1,'cfbb96')+
               r(0,6,15,1,'fbf1d8')+r(4,0,1,12,'dccaac')+r(11,0,1,12,'fff5da')+
               p('M7 11h5M1 3h3M8 8h2',s='c7b48e',w=.65))
    # 主带上下为纯色小条，最外一条用折枝和几何雁列过渡。
    pic=r(0,0,600,300,'@T03linen')+r(0,90,600,120,blue)
    for x in [0,150,300,450]:
        pic+=use('T03waterbird',x,93,0,4.16)
    fringe=stitches([[(0,0),(4,4),(0,8)],[(4,0),(8,4),(4,8)],[(18,0),(14,4),(18,8)],[(14,0),(10,4),(14,8)]])
    fringe+=steps([(9,0),(11,2),(9,4),(7,2)])
    defs+=defn('T03frieze',p(fringe,paper))
    band=''
    for y,h,c in [(7,1,light),(12,2,blue),(18,6,blue),(26,31,blue),(60,4,light),
                  (67,1,blue),(79,2,light),(84,4,blue),(92,1.8,paper),(96,1,light)]:
        band+=r(0,y,600,h,c)
    for i in range(12):
        band+=use('T03frieze',i*50,29,0,2.78)
    pic+=band+g(band,0,300,0,1,-1)
    defs+=tile('T03rib',8,8,p('M1 0V4M3 4V8M5 0V4M7 4V8',s='d9d8bd',w=.64)+
               p('M0 1H8M0 5H8',s='0f2533',w=.92))
    return wrap('T03',defs,pic+r(0,0,600,300,'@T03rib',.27),.12)


def meadow():
    # 从窄叶、齿叶和星状花萼长出五种植株。横向错排，每株均有独立根叶。
    back='252e2b'
    light='bfad71'
    yellow='dcad6c'
    defs=grad('T04b',['29342f','303c33','243735','38483c'],80)
    blade=p('M0 0Q-1-14 11-20Q17-23 18-30C24-14 4-15 0 0Z','727750',back,.76)
    blade+=p('M1-4Q4-14 15-20',s=light,w=1)
    defs+=defn('T04blade',blade)
    leaf=p('M0 0C0-6-10-7-6-11L-4-10C-9-20-2-17-1-16Q0-24 4-21Q8-23 6-16Q12-18 9-10Q12-11 11-7Q11-4 0 0Z','657153',back,.86)
    leaf+=p('M0-1L4-19M2-6L-4-11M2-7L8-12M2-12L0-15',s=light,w=.77)
    defs+=defn('T04leaf',leaf)
    for j,(col,heart) in enumerate([('b7624e',yellow),('d9ceb2','de8d36'),('778994','e5debd'),('c0a06e','89402a')]):
        bloom=''
        for k in range(5):
            bloom+=g(p('M0 1C-10-6-5-10 0-8Q5-11 4-6Q4-3 0 1Z',col,back,.69)+
                     p('M0-3L-1-6',s='fce3ad',w=.66),0,0,k*72+5)
        bloom+=e(0,0,3.4,3.3,heart,back,.63)+e(-.9,-1,1.12,.91,'f8df9e')
        defs+=defn('T04f'+str(j),bloom)
    berry=p('M0-5C12-5 8 9 0 14C-7 10-12-4 0-5Z','a65842',back,.7)
    berry+=p('M0-3L-9-7L-3-6L0-10L2-6L8-7L3-3L7 0L1-1L0 2L-2 0L-6 0Z',light)
    for x,y in [(-4,2),(3,1),(0,5),(-2,8),(4,5),(0,11)]:
        berry+=e(x,y,.7,1,'f1d280')
    defs+=defn('T04berry',berry)
    bell=p('M0 0Q-8 0-8 12L-4 10Q0 15 3 10L8 12Q8-1 0 0Z','eee7ca',back,.9)
    bell+=p('M-1 1L-3 8M1 0Q5 4 4 9',s='acaa78',w=1)
    defs+=defn('T04bell',bell)
    for i in range(5):
        h=[58,64,53,74,67][i]
        stem=p('M0 0Q-5-22 2-%dM0-15Q-5-35-16-39M0-22Q3-38 18-45'%h,s=light,w=1.35)
        for j in range(3):
            for k in [-1,1]:
                stem+=use('T04blade' if i in [1,3,4] else 'T04leaf',k,-2-j*8,k*(29-17*j),k*(1.21-j*.2),1.17-j*.16)
        if i==0:
            stem+=use('T04f1',2,-h,0,.86)+use('T04berry',-16,-34,22,.92)+use('T04berry',18,-41,-11,.72)
        elif i==3:
            stem+=p('M2-74Q10-80 13-73M1-62Q13-69 16-61M0-52Q13-58 18-51',s=light,w=1)
            for x,y,a,k in [(14,-74,-10,.62),(16,-62,-14,.69),(18,-51,-11,.88),(-16,-39,17,.7)]:
                stem+=use('T04bell',x,y,a,k)
        else:
            for x,y,a,k in [(2,-h,22,1),(-16,-39,42,.71),(18,-45,-19,.79)]:
                stem+=use('T04f'+str({1:0,2:3,4:2}[i]),x,y,a,k)
        defs+=defn('T04plant'+str(i),stem)
    # 连续山脊、折返的河道和两侧果树，下缘保留千花地毯的分色小簇。
    defs+=grad('T04sky',['81939a','c5b799','eed4aa','9b957a'],90)
    pic=r(0,0,600,300,'@T04b')+r(24,21,552,236,'@T04sky')
    rng=Random(1481)
    for i in range(22):
        x=rng.randrange(75,490)
        y=rng.randrange(32,100)
        pic+=g(p('M0 0q12-4 23-3q10-6 18 0h12q-5 4-53 3Z','d5c7ae'),x,y,0,rng.uniform(.26,1.13))
    for d,c in [
        ('M24 113L117 94L175 103L210 77L236 81L258 69L307 88L331 82L387 107L430 80L518 99L574 80V189H24Z','727e80'),
        ('M24 154L139 83L217 115L286 100L323 116L374 87L436 94L530 70L574 127V235H24Z','626b61'),
        ('M24 146Q151 95 258 132Q361 81 446 120L574 175V248H24Z','97956c'),
        ('M24 134Q120 111 218 152Q308 171 413 114L576 88V254H24Z','797755'),
        ('M24 180Q133 121 251 174Q356 144 465 152L576 196V276H24Z','505d43'),
        ('M24 150Q131 145 241 193Q405 119 576 178V265H24Z','999061'),
        ('M273 128C434 133 215 137 304 155S407 178 306 203Q267 220 293 227L164 239Q192 216 258 202C395 173 353 171 284 158S388 134 273 128Z','9ca7a0')]:
        pic+=p(d,c,'424f4b',.91)
    pic+=p('M271 200Q338 186 347 179M301 161L338 168M303 148L276 148M244 209L273 209M208 224L239 219M198 233L256 223',s='d9c9a3',w=1.5)
    for x,y,sz in [(231,126,.65),(381,132,.92),(402,126,1.17),(443,109,.96),(355,131,.47),(182,156,.91),(335,150,.38)]:
        for k in [-1,1]:
            pic+=g(p('M0 0Q-5-8 0-35Q6-7 0 0Z','313f35','354735',1)+p('M0-2L-1-17',s='9e8758'),x+9*sz*k,y+2*k,0,sz,sz*(1.15+.34*k))
    for i in range(49):
        x=rng.randrange(32,568)
        if 230<x<351:continue
        y=rng.randrange(117,212)
        a=rng.uniform(.3,.85)
        pic+=g(p('M0 0Q-14-3-4-7Q1-20 7-9Q21-4 0 0Z','414c36')+p('M-5-6L0-9L6-7',s='ae965a',w=1.54),x,y,0,a)
    defs+=defn('T04treeleaf',p('M0 0Q6-10 18-9Q10 0 0 0Z','7d8455','37432f',.85)+p('M1-1L13-7',s='cab06a',w=.84))
    for fx,fy,ss in [(118,219,.92),(449,194,-.83),(518,244,-1.24),(62,247,1.31)]:
        tree=p('M-14 0Q-1-50-9-94Q-13-120-59-143Q-35-142-13-121Q-6-112-13-160L6-178Q-1-115 6-110Q26-125 45-135Q20-113 11-91Q9-65 18-3L32 5Z','5b442d','30362a',2)
        tree+=p('M-10-3Q8-60-8-110M0-2Q11-45 6-90L25-119M-12-113L-2-134M-6-139L-5-157',s='ac8559',w=2.3)
        for k in range(16):
            dx=rng.randrange(-48,50)
            dy=rng.randrange(-174,-113)
            tree+=e(dx,dy,28,20,'374632')
        for k in range(79):
            dx=rng.randrange(-49,50)
            dy=rng.randrange(-172,-113)
            tree+=use('T04treeleaf',dx,dy,rng.randrange(360),rng.uniform(.6,1.2))
            if k%7==1:
                tree+=e(dx,dy,4.7,5,'b36537','4b4029',.8)+e(dx-1,dy-1,1.9,2,'dca35f')
        pic+=g(tree,fx,fy,0,ss,abs(ss))
    pic+=p('M23 191C95 230 193 197 234 221Q307 247 374 215T577 193V296H23Z','@T04b')
    for j in range(2):
        for i in range(18):
            x=32*i+23*(j%2)+19
            y=250+24*j+rng.uniform(-5,5)
            pic+=use('T04plant'+str((i*3+j)%5),x,y,rng.uniform(-12,12),rng.uniform(.45,.92))
    border=r(0,-10,600,23,'2f3831')+r(0,12,600,3,'bd9d67')+r(0,16,600,1,'7c6342')+r(0,-13,600,2,'b9925a')
    for j in range(20):
        border+=p('M%d 6q10-20 30 0'%(30*j),s='c5a677',w=1.5)
        border+=use('T04f'+str(j%2),30*j+12,-3,27,.92)+use('T04treeleaf',30*j+16,5,30,.8)
    for x,y,a in [(15,300,-90),(585,0,90),(0,14,0),(600,286,180)]:
        pic+=g(border,x,y,a,.5 if a%180 else 1,1)
    return wrap('T04',defs,pic,.128)


def illumination():
    # 蓝底茛苕叶。先敷底色，画回卷的正反两面，再以墨线和铅白提叶脉。
    ink='403330'
    lapis='39556b'
    bone='ebd8b1'
    red='8f433a'
    leaf='@T05g'
    defs=grad('T05g',['a06f40','dbc888','bd9256','e6d49b','a57443'],32)
    defs+=grad('T05b',['33445d','3e5970','405573','2b3e58'],78)
    for j,(fill,shadow,lit,lining) in enumerate([
            ('c49a61','8b603d','f2dda3','e2c587'),
            ('ae5c4b','834138','df9e77','e3b390'),
            ('d6be95','9c7b54','f4eadd','ecdfa7'),
            ('749281','385248','9baf8d','e3d8b1')]):
        b=p('M-1 1C2-25-35-20-32-41Q-28-38-24-38Q-36-52-28-62Q-27-55-22-56C-27-76-9-76-15-89Q0-82-5-66Q3-70 4-75Q11-61 0-51Q10-53 15-59C17-40 0-40 2-30Q9-37 17-34C12-24-1-17 2-1Z',fill,ink,1.4)
        b+=p('M0-2Q0-22-17-30Q-8-30-6-25Q-8-39-19-47Q-6-43-6-38Q-9-57-16-65Q-7-63-6-54Q5-64 4-68Q6-58-4-47Q8-50 10-53Q6-44-3-42Q-6-29 1-23Q7-30 13-31Q3-23 0-2Z',shadow)
        b+=p('M-1-1C1-25-27-26-29-39M-6-24Q-6-36-22-50M-8-42Q-20-60-13-76M-1-27Q-6-35 10-48M-3-53Q2-60 2-65',s=lit,w=1.75)
        b+=p('M-13-73Q-20-52-10-41M-1-29Q-1-36 9-41M-14-49Q-23-50-27-58M-3-13L-10-23',s=lining,w=.74)
        b+=p('M-16-88Q-4-83-8-71Q-9-77-14-74Q-11-80-16-88Z',lining,ink,.61)
        defs+=defn('T05a'+str(j),b)
    whorl=''
    for i in range(5):
        b=p('M0-2Q-24-10-14-25Q-10-31-4-29Q0-42 7-28Q21-30 13-11L3 0Z',red,ink,1.5)
        b+=p('M0 0Q-17-15-6-22Q0-27 5-20Q12-20 6-9Z','c6826a','e4ba91',1.5)
        b+=p('M0-7Q-1-21 2-27',s=bone,w=1)
        whorl+=g(b,0,0,i*72)
    whorl+=e(0,0,11,11,leaf,ink,1.21)+e(0,0,6,6,lapis,ink,1)+e(-1,-1,2,2,bone)
    defs+=defn('T05rosette',whorl)
    tiny=p('M0 9Q0-8-16-10M-3-5Q0-17 16-16M0 2Q8-5 18-4',s='e5bb65',w=1.8)
    for x,y,t in [(-15,-10,-61),(14,-15,58),(16,-4,90)]:
        tiny+=g(p('M0 8C-1 3-12 3-5-5Q0-8 0-14Q1-8 6-5Q13 1 0 8Z',leaf,ink,1.2)+p('M-4-3L0-8',s=bone,w=1),x,y,t)
    defs+=defn('T05spray',tiny)
    # 由中央浅口双耳瓶长出两股象牙白蔓。卷叶转折处露出三色小底。
    defs+=defn('T05bud',p('M0 12Q-2-5-16-5Q-2-10-4-19Q4-9 15-11Q0-5 0 12Z',leaf,ink,1.1))
    side=''
    for x,y,sz in [(101,117,62),(216,129,42),(142,207,24),(57,187,15)]:
        side+=e(x,y,sz,sz,'74453a' if x==216 else '445e57',ink,1.3)
    veins=['M8 224C83 242 194 211 166 106C143 15 23 48 34 125C48 225 177 161 127 99C93 67 72 104 94 125',
           'M0 236C56 172 97 265 172 217C204 194 153 90 221 85C283 73 278 168 233 170C191 170 203 118 227 126',
           'M248 245Q291 185 225 193Q174 190 179 116C187 31 77 19 23 68',
           'M50 233Q5 201 39 182Q55 176 74 187M121 187Q154 154 182 183Q226 236 253 220']
    for v in veins:
        side+=p(v,s=ink,w=7.9)+p(v,s=bone,w=5.5)+p(v,s='b79156',w=.85)
    for a,b,t,k,d,j in [(24,65,5,.48,1,2),(35,135,-14,.72,1,0),(70,175,190,.76,1,2),
                         (132,105,-7,.55,-1,0),(174,118,-6,.92,-1,1),(178,121,169,.63,1,2),
                         (201,157,51,.48,1,3),(266,148,13,1,-1,0),(223,191,107,.72,1,3),
                         (73,220,-126,.72,1,1),(167,219,114,.65,-1,2),(121,187,212,.87,-1,0)]:
        side+=use('T05a'+str(j),a,b,t,k*d,k)
    for x,y,t,k in [(98,122,22,.56),(227,128,6,.49),(178,182,-9,.33),(42,183,11,.27)]:
        side+=use('T05rosette',x,y,t,k)
    for x,y,t,k in [(8,195,26,.61),(124,73,21,.62),(174,57,45,.72),(268,183,-18,.53),(137,232,24,.63)]:
        side+=use('T05spray',x,y,t,k)
    for x,y in [(68,93),(119,154),(186,32),(98,86),(244,56),(153,119),(62,59),(59,205),(188,218),(272,242),(277,72)]:
        side+=e(x,y,4,4,leaf,ink,.66)+e(x-1,y-1,1.3,1.25,bone)
    defs+=defn('T05half',side)
    pic=r(0,0,600,300,'dbc7a0')+r(12,11,576,278,'@T05b')+pair('T05half',300,0,.996)
    pic+=p('M272 149L328 149Q307 169 326 192Q347 226 306 242L325 258H275L294 242Q253 225 274 192Q293 169 272 149Z',leaf,ink,2)
    pic+=p('M272 154H328M277 185H323M268 203H332M269 211H331M288 237H312M283 252H317',s='874c3b',w=3)
    pic+=p('M300 147V96Q300 74 265 87M300 131Q299 114 334 111',s=leaf,w=4.5)
    pic+=use('T05rosette',300,68,0,.73)
    for s in [-1,1]:
        pic+=use('T05a3',298,140,46*s,.54*s,.54)
    band=r(4,4,592,4,leaf)+r(6,8,588,5,ink)+r(9,11,582,6,leaf)+r(16,21,568,2,bone)
    for i in range(24):
        band+=e(24+24*i,14,3.1,1.9,red)
    pic+=band+g(band,0,300,0,1,-1)
    for x in [6,580]:
        pic+=r(x,7,14,286,ink)+r(x+3,6,8,288,leaf)+r(x+6,7,2,286,red)
    pic+=r(0,0,6,300,'dbc7a0')+r(594,0,6,300,'dbc7a0')
    return wrap('T05',defs,pic,0)

def patterns():
    return {
        'T01':('旧茜红地石榴折枝绒','219394','取尖拱花格，改为石榴与折枝间隔穿插。','床尾垂被用旧茜红割绒底，浅赭纬丝勾果壳和萼片。',velvet()),
        'T02':('石蓝地长尾对鸟锦','453004','取隔树双鸟，放大浅色尾羽，以折枝围合。','靠枕用石蓝地，象牙白、灰绿与赭色彩纬分织。',birds()),
        'T03':('靛蓝水禽织带','229456','取亚麻织巾阔窄相间的横带和阶梯状轮廓。','在亚麻巾端换靛蓝纬线，留白织出一列水禽。',linen()),
        'T04':('山谷溪流与果林挂毯','467642','取密生花草和丝毛分色，展开为一幅连续河谷。','壁毯用羊毛经线，分段回纬，前景花冠添丝纬。',meadow()),
        'T05':('石蓝地白蔓双卷叶','470306','取彩绘书页的蓝地与金箔，卷叶改由瓶口向两侧生发。','经书 P02 留羊皮纸本色作藤茎，描墨线后局部贴金。',illumination()),
    }
