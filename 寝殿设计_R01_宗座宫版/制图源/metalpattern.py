"""寝殿金工与玻璃局部彩样。各段均使用独立渐变名，可同版排印。"""
from math import cos, sin, radians
from random import Random


def paint(c):
    if c == 'none':return c
    return f'url(#{c[1:]})' if c.startswith('@') else '#'+c


def path(d,fill='none',stroke='none',w=1,op=1):
    return f'<path d="{d}" fill="{paint(fill)}" stroke="{paint(stroke)}" stroke-width="{w}" opacity="{op}" stroke-linejoin="round" stroke-linecap="round"/>'


def oval(x,y,a,b,c,op=1,stroke='none',w=1):
    if c.startswith('@') or stroke.startswith('@'):
        return path(f'M{x-a:.2f} {y:.2f}a{a} {b} 0 1 1 {2*a} 0a{a} {b} 0 1 1 {-2*a} 0Z',c,stroke,w,op)
    return f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{a:.2f}" ry="{b:.2f}" fill="{paint(c)}" opacity="{op}" stroke="{paint(stroke)}" stroke-width="{w}"/>'


def group(transform,inner):
    return '<g transform="'+transform+'">'+inner+'</g>'


def gradient(name,stops,kind='x'):
    if kind=='r':
        tag='linearGradient';attrs='x2="39%" y2="90%"'
    else:
        tag='linearGradient';attrs={'x':'x2="100%" y2="0%"','y':'x2="0%" y2="100%"',
            'd':'x2="92%" y2="39%"','s':'x2="27%" y2="100%"'}[kind]
    s=''.join(f'<stop offset="{k}%" stop-color="#{c}"/>' for k,c in stops)
    return f'<{tag} id="{name}" {attrs}>{s}</{tag}>'


def board(name):
    return f'<rect width="600" height="300" fill="url(#{name})"/>'


def grain(seed,n,dark,light):
    r=Random(seed)
    marks=[]
    for j in range(n):
        x,y=r.randrange(600),r.randrange(300)
        a,b=r.choice([(.75,.5),(1.25,.84),(2.4,.94),(1.1,1.4)])
        marks.append(oval(x,y,a,b,dark,.14)+oval(x,y+.92,a,.4,light,.22))
    return ''.join(marks)


def metals(p):
    return ''.join((
        gradient(p+'plate',[(0,'343634'),(10,'999da1'),(14,'cbcace'),(21,'929899'),(34,'e9e8e5'),
          (45,'b1b4b8'),(56,'687478'),(65,'979b9e'),(80,'e5e8ed'),(91,'ced1d2'),(100,'7b8085')],'d'),
        gradient(p+'silver',[(0,'404950'),(13,'626f7a'),(27,'c6c8c4'),(43,'e9e9e7'),(53,'fafaf9'),
          (66,'afb4af'),(72,'717c80'),(84,'464f53'),(100,'b7b5b1')],'d'),
        gradient(p+'ridge',[(0,'363537'),(12,'565f68'),(35,'c7cbd0'),(43,'f6f6f6'),(52,'949da7'),
          (63,'656d76'),(73,'393f4a'),(85,'777b7e'),(100,'cac8c1')],'s'),
        gradient(p+'bead',[(0,'fffdf6'),(12,'efeff0'),(30,'d4d7d9'),(56,'929791'),
          (74,'526063'),(88,'42463e'),(100,'b8bdbf')],'r'),
        gradient(p+'boss',[(0,'ffffff'),(19,'e3e4e7'),(47,'9da5ac'),(83,'474c52'),(100,'acb0b6')],'r')
        ))


def _silver_bruises(seed):
    # 小锤头按短行错开，局部收光，避免重复亮点覆盖整幅。
    rand=Random(seed);marks=[]
    for y in (29,46,232,254):
        for i in range(39):
            if rand.random()>.67:continue
            x=i*16+rand.randrange(-7,7);yy=y+rand.randrange(-5,5)
            marks.append(path(f'M{x} {yy} q8 -3 13 -1','none','353635',.86,.25))
            marks.append(path(f'M{x} {yy+1} q8 -3 13 -1','none','fcffff',.72,.37))
    return ''.join(marks)

def repoussee():
    """M01 从中心向外看，先见斜旋的低棱，再见内腹壁上的果串。"""
    a=['<defs>',metals('m1'),gradient('m1rib',[(0,'555956'),(14,'808a8c'),(31,'c1c7c3'),
       (45,'e4ebf2'),(52,'ecf3fb'),(62,'d0d7dd'),(77,'9ba09e'),(90,'575d5d'),(100,'999ea3')],'d'),
       '</defs>',board('m1plate'),grain(84,154,'3d413e','f4f8fd'),_silver_bruises(20)]
    # 九组葡萄沿器腹环转。此处只截正面和相邻两段。
    vine=''
    d='M-123 -315 C-90 -364 -19 -349 3 -313 C17 -291 49 -283 76 -306 C93 -320 61 -340 52 -315 C48 -305 60 -301 64 -312 M69 -301 Q94 -307 123 -315 M-44 -341 Q-4 -340 2 -292'
    for w,c in [(8,'5b5e61'),(6,'@m1ridge'),(1.25,'d0d7dd')]:
        vine+=path(d,'none',c,w)
    for x,y,angle,sc in [(-42,-332,68,1),(-31,-330,6,.95),(46,-303,8,.79),(85,-302,-42,.95)]:
        leaf=path('M0 0 Q18 -7 29 8 L26 11 Q38 13 37 28 L32 25 Q31 35 39 46 Q17 41 12 30 L9 32 Q4 24 5 17 L1 20 Q-6 14 0 0Z','@m1silver','5b5e61',1.6)
        leaf+=path('M1 1 Q21 16 37 44 M13 13 L22 6 M19 22 L11 20 M24 27 L31 18','none','e9f0f8',1.55)
        vine+=group(f'translate({x} {y}) rotate({angle}) scale({sc})',leaf)
    for j in range(4):
        for k in range(4-j):
            x=20*(k-(3-j)/2)+1.15*j*j;y=-303+j*17.8
            vine+=oval(x+1,y+3,11.8,11.8,'45474a',.54)
            vine+=oval(x,y,11.1,11.1,'@m1bead',1,'616467',.9)
            vine+=oval(x-.68,y+.7,9.3,9.4,'@m1bead',.58)
            vine+=oval(x-4,y-3.7,4.9,4.3,'edf4fc',.38)
            vine+=oval(x-4.2,y-5,2.6,1.55,'ffffff',.93)
            vine+=path(f'M{x+3} {y+8} q6 -2 6 -9','none','d2d9df',.93,.88)
    ring=''
    for r,w,c in [(415,12,'@m1ridge'),(406,4,'@m1silver'),(348,11,'@m1ridge'),(355,2,'ffffff')]:
        ring+=oval(0,0,r,r,'none',1,c,w)
    for i in range(-12,13):
        hh=path('M0 -350 Q4 -387 23 -411','none','36404b',5,.77)
        hh+=path('M1 -350 Q5 -387 24 -411','none','f9fafb',2.1)
        ring+=group(f'rotate({i*11.25})',hh)
    for j in range(-2,3):ring+=group(f'rotate({40*j})',vine)
    for r,w,c in [(225,7,'5a5d60'),(224,5,'@m1ridge'),(222,1,'e3ebf2'),
                  (216,2,'ebf2fa'),(208,5,'515356'),(207,4,'@m1silver'),(205,1,'edf5fc')]:
        ring+=oval(0,0,r,r,'none',1,c,w)
    for j in range(96):
        t=radians(j*3.75)
        ring+=oval(215*cos(t),215*sin(t),2.61,2.61,'@m1boss')
    # 变曲率凸筋肩宽根窄，深色反射带跟随弧度，避免像平面螺旋线。
    rib=path('M-17 -67 C-5 -92 34 -109 38 -158 C41 -191 8 -206 -6 -184 C-20 -165 -4 -140 -23 -106 C-32 -91 -38 -73 -17 -67Z','383a3c','65686b',2,.49)
    rib+=path('M-18 -72 C-3 -96 28 -109 34 -158 C38 -190 7 -207 -7 -184 C-19 -164 -6 -140 -24 -108 C-32 -92 -38 -77 -18 -72Z','@m1rib','5b5f58',1.4)
    rib+=path('M-27 -78 C-11 -118 2 -105 8 -166 C9 -176 15 -187 21 -183 C-2 -210 0 -142 -13 -123 Q-27 -103 -27 -78Z','e7eef5','none',1,.68)
    rib+=path('M-15 -82 C9 -110 23 -126 24 -159 C24 -174 22 -179 19 -182 Q38 -156 16 -124 Q5 -104 -15 -82Z','33454a','none',1,.63)
    rib+=path('M-28 -85 C-17 -114 -4 -121 -2 -157 M4 -178 Q7 -190 16 -188','none','ffffff',2.2,.84)
    rib+=path('M31 -162 C35 -144 20 -114 -7 -93','none','cdd3da',1.35)
    for j in range(18):ring+=group(f'rotate({20*j-2})',rib)
    for r,w,c in [(67,5,'45474a'),(65,4,'@m1ridge'),(61,1,'e6edf5'),(57,2,'808488')]:
        ring+=oval(0,0,r,r,'none',1,c,w)
    a.append(group('translate(300 407) scale(1.03 1)',ring))
    return ''.join(a)


def feather():
    """M02 展开一整节壶肩。大叶和羽片相接处用短斜錾线压暗。"""
    a=['<defs>',metals('m2'),gradient('m2quill',[(0,'252931'),(13,'57616d'),(33,'8d949a'),
       (46,'bec3c6'),(54,'e7edf4'),(65,'898f91'),(89,'353a42'),(100,'aaaeb2')],'d'),

'</defs>',
       board('m2plate'),grain(5,220,'45463d','ecf3fb'),_silver_bruises(21)]
    for s in (1,-1):
        edge=path('M0 0 H600 V14 H0Z','@m2ridge')+path('M0 14H600M0 24H600','none','505356',1.6)
        edge+=path('M0 16H600M0 26H600','none','edf4fc',1.65)
        for x in range(4,600,10):edge+=oval(x,19,1.1,1.75,'56595c')
        a.append(group('' if s==1 else 'translate(600 300) rotate(180)',edge))
    stem='M-21 186 C110 233 219 226 294 167 C362 115 345 42 285 55 C237 65 237 122 274 126 C309 130 316 86 289 86 C274 84 270 103 283 104 M301 161 C391 80 453 224 625 200'
    a.append(group('translate(3 4)',path(stem,'none','424446',14,.45)))
    for w,c in [(13,'3f4143'),(10,'@m2ridge'),(1.9,'e4ebf2')]:a.append(path(stem,'none',c,w))
    a+= [oval(283,104,6,6,'@m2boss'),oval(368,138,5.7,5.7,'@m2boss')]
    # 一边外翻，一边回钩，分叉端与中脉共享一条弯线。
    def plume(x,y,t,k,ys,metal):
        d=('M0 0 C21 -3 27 -47 63 -59 Q61 -52 61 -48 Q77 -67 103 -63 '
           'Q97 -57 95 -50 Q119 -61 140 -54 Q134 -49 131 -43 Q157 -51 179 -63 '
           'C162 -28 143 -18 128 -19 L132 -14 Q120 -6 103 -11 L109 -5 '
           'Q94 2 69 -6 L76 1 Q57 6 46 0 Q22 -4 0 0Z')
        m=path(d,metal,'4d5052',1.6)
        m+=path('M1 0 Q43 -3 66 -19 Q111 -36 140 -36 L171 -57 Q152 -30 123 -29 Q74 -24 43 -4 Q26 3 1 0Z','444648','none',1,.55)
        m+=path('M10 -2 Q46 -9 67 -26 Q96 -39 128 -39 Q154 -43 177 -62','none','dfe6ee',2)
        m+=path('M45 -15 Q47 -27 58 -48 M66 -26 Q81 -51 99 -61 M96 -34 Q119 -51 132 -52 M127 -35 Q149 -35 164 -50','none','515456',1.8)
        m+=path('M27 -3 Q41 -6 56 -3 M54 -15 Q74 -12 87 -7 M75 -25 Q89 -26 105 -17 M103 -31 Q112 -31 127 -22','none','d5dce3',1.95)
        for u,v in [(37,-7),(47,-15),(69,-24),(87,-31),(104,-35),(119,-35)]:
            m+=path(f'M{u} {v} q4 -5 6 -13 m-2 10 q3 -4 6 -12','none','363739',.83,.88)
        for j in range(23):
            q=19+5.5*j
            sy=-6-.31*(q-19)+2.1*sin(.14*q)
            n=6+(j%4)*.85
            m+=path(f'M{q:.1f} {sy:.1f} l{n:.1f} -5','none','28333a',.71,.82)
            m+=path(f'M{q+1:.1f} {sy+.8:.1f} l{n:.1f} -5','none','f9fcfc',.62,.72)
        return group(f'translate({x} {y}) rotate({t}) scale({k} {ys})',m)
    for spec in [(7,195,-42,.92,.88,'@m2silver'),(94,214,-35,1.16,1.14,'@m2quill'),
                 (158,213,-16,.64,.68,'@m2silver'),(239,197,6,.71,.55,'@m2silver'),
                 (275,185,33,1.1,.81,'@m2quill'),(359,143,-9,1.05,.99,'@m2silver'),
                 (438,172,18,.88,.91,'@m2quill')]:
        a.append(plume(*spec))
    # 交界处的嫩叶回扣，梢尖埋入下一组鳍叶。
    d=('M338 119 C361 74 393 58 417 71 C413 78 410 80 401 81 '
       'Q411 86 422 82 C411 94 394 100 382 94 C386 101 393 100 396 104 '
       'Q361 99 338 119Z')
    a.append(path(d,'@m2quill','4f5255',1.55))
    a.append(path('M339 118 Q368 83 407 74','none','dfe6ed',1.9))
    return ''.join(a)


def prunts():
    """M03 手工吹制玻璃的表面局部，贴滴的扭向、立尖与气泡各不相同。"""
    a=['<defs>',gradient('m3body',[(0,'294143'),(6,'3e595a'),(11,'a4b6ae'),(21,'78918a'),(33,'97a7a3'),
          (52,'bfcbc3'),(69,'a4b4b3'),(83,'6b8584'),(95,'294244'),(100,'14262a')]),
       gradient('m3eye',[(0,'eef2ed'),(11,'cbdbd9'),(24,'93adac'),(41,'6a8a89'),(58,'466767'),
          (76,'1f373e'),(84,'3c6664'),(97,'a3b9b2'),(100,'e9e7d1')],'r'),
       gradient('m3blade',[(0,'395453'),(17,'507375'),(30,'caddd5'),(39,'eef0f0'),(58,'7a9997'),
          (66,'3a4f4d'),(82,'1d3738'),(100,'5e8280')],'d'),
       gradient('m3waist',[(0,'263a3e'),(28,'769591'),(44,'e3ece8'),(50,'8da6a4'),
          (72,'1d373a'),(94,'789490'),(100,'afc3c0')],'y'),'</defs>',board('m3body')]
    a.append(path('M35 -8 Q6 100 41 250 L66 252 Q30 132 58 -7Z M208 3 Q176 200 248 280 L273 274 Q201 196 235 11Z M529 5 Q561 100 514 252 L535 239 Q573 126 536 0Z','e0ebe2','none',1,.23))
    a.append(path('M87 -4 Q68 150 124 277 L162 281 Q114 118 140 -6Z M456 0 Q477 144 426 282 L494 268 Q536 100 493 -3Z','183d3e','none',1,.19))
    seed=Random(833)
    for i in range(87):
        x,y=seed.randrange(598),seed.randrange(268)
        r=seed.uniform(.4,2.5)
        a.append(oval(x,y,r,r*1.4,'none',.35,'2d4341',.71)+oval(x,y-r*.65,r*.57,r*.37,'f5f7ff',.76))
    def prunt(x,y,rot,sx,sy):
        m=oval(6,5,53,49,'1b3837',.48)
        d='M-16 -45 C-35 -44 -54 -22 -52 7 C-50 40 -10 54 16 46 C51 35 56 4 48 -18 C36 -42 8 -54 -16 -45Z'
        m+=path(d,'@m3eye','1f393d',1.4,.94)
        m+=path('M-47 9 Q-34 42 3 43 Q36 43 45 13 Q42 38 10 49 C-22 51 -43 29 -47 9Z','d1dbcd','none',1,.84)
        m+=path('M-48 -8 Q-44 -36 -15 -40 M-33 -10 Q-33 -30 -10 -34','none','eef6f6',2.8,.9)
        m+=path('M-28 9 C-15 13 -16 -15 -9 -42 C-4 -68 10 -73 15 -64 C19 -55 9 -49 15 -32 C23 -10 43 -7 35 14 Q22 37 -5 30 Q-25 29 -28 9Z','@m3blade','none',1,.96)
        m+=path('M-16 -7 C0 -24 -10 -64 13 -65 Q3 -61 12 -30 C19 -5 29 -7 30 10 Q9 -16 5 -31 Q8 1 -16 -7Z','1f3e3e','none',1,.53)
        m+=path('M-13 -6 C-1 -17 -6 -45 4 -60 M16 -44 C17 -24 34 -17 37 -4 M17 26 Q31 20 34 10','none','f0f6f5',2.15,.93)
        m+=oval(7,-63,5.5,3.6,'@m3eye')+oval(4.5,-63,2,1.5,'f5f7ff')
        m+=oval(-37,5,3.1,5.7,'f5f7ff',.69)+oval(-30,12,1.8,1.3,'f2f3dc',.74)
        m+=oval(-16,19,2.7,3.7,'none',.67,'afcec5',1.24)
        return group(f'translate({x} {y}) rotate({rot}) scale({sx} {sy})',m)
    for x,y,t,w,h in [(18,67,-18,.62,1),(154,84,-6,.96,1.03),(325,79,-17,.92,1.07),
                      (496,71,15,.87,1.1),(79,184,-14,.88,.93),(239,191,14,1.05,1.04),
                      (419,185,-13,1.08,1.11),(561,174,15,.66,.95)]:
        a.append(prunt(x,y,t,w,h))
    a.append(path('M-4 235 Q298 280 604 235 L604 316 H-4Z','1e3c40'))
    for i in range(21):
        x=30*i-2;y=267-24*((x-300)/300)**2
        a.append(group(f'translate({x} {y:.2f})',path('M-25 0Q-12 37 0 30 Q15 26 24 1 L25 -4 L-23 -6Z','@m3blade','213939',1.4)+path('M-16 8 Q-5 31 7 22','none','d2e3dc',2)))
    a.append(path('M-4 229 Q298 269 604 229 L604 249 Q300 294 -4 249Z','@m3waist','2e4344',1.32))
    a.append(path('M-4 233 Q298 275 604 233','none','e3f1e8',2.1,.83))
    return ''.join(a)


def palm():
    """M04 一对铸铁棕榈叶从盾下伸出，带弧叶缘收拢成心。"""
    a=['<defs>',gradient('m4iron',[(0,'1e2024'),(16,'47494c'),(36,'303438'),(58,'222428'),(72,'2f3236'),
          (94,'444546'),(100,'232528')],'d'),
       gradient('m4raised',[(0,'1c1c1d'),(9,'424448'),(21,'88898a'),(28,'9e9fa0'),(39,'6a6d72'),
          (56,'45474b'),(74,'25272a'),(83,'151719'),(100,'434242')],'s'),
       gradient('m4leaf',[(0,'272829'),(19,'56585c'),(29,'84827f'),(37,'797a7d'),(55,'494c50'),
           (69,'303337'),(78,'1b1e21'),(91,'525151'),(100,'8f8b83')],'d'),
       gradient('m4stud',[(0,'9d9e9f'),(39,'696b6d'),(75,'2b2c2d'),(92,'141518'),(100,'5c5a57')],'r'),
       '</defs>',board('m4iron'),grain(101,475,'151517','b2b6b9')]
    def cast(d,w):
        return (group('translate(2 4)',path(d,'none','0d0e0e',w+6,.71))+
          path(d,'none','1c1d1f',w+4)+path(d,'none','@m4raised',w)+
          group('translate(-1 -3)',path(d,'none','a4a6a7',1.51,.72)))
    def blade(x,y,angle,size,height):
        d=('M0 0 C6 -22 31 -37 43 -31 L36 -24 Q57 -34 74 -27 '
           'L64 -21 Q80 -29 98 -20 Q89 -18 87 -14 Q101 -16 119 -27 '
           'C113 -7 106 6 89 11 L95 14 Q78 22 66 15 L69 21 Q50 25 36 13 '
           'L38 20 Q24 18 17 10 Q7 2 0 0Z')
        m=group('translate(1 4)',path(d,'121316','151618',3,.7))
        m+=path(d,'@m4leaf','202224',1.8)
        m+=path('M2 0 Q34 -18 67 0 Q94 9 115 -24 C96 6 74 11 54 6 Q37 -5 2 0Z','1a1d20','none',1,.83)
        m+=path('M2 0 Q32 -19 67 -3 Q90 6 115 -23 M8 -6 Q22 -26 39 -29 M36 -22 Q58 -32 71 -27 M59 -17 Q75 -25 91 -21','none','a1a09e',2,.89)
        m+=path('M16 -4 Q22 -15 34 -21 M32 -7 Q44 -18 58 -20 M47 -6 Q60 -16 72 -17 M65 0 Q80 -11 90 -11 M73 4 Q81 10 90 10 M49 3 Q57 13 68 14 M26 1 Q35 10 47 14','none','202225',2.24)
        m+=path('M17 2 Q25 8 33 12 M38 5 Q46 15 57 16 M68 7 L77 12 M86 1 Q100 0 105 -6','none','86827c',1.54,.86)
        return group(f'translate({x} {y}) rotate({angle}) scale({size} {height})',m)
    for sx in (1,-1):
        wing=cast('M0 239 C64 215 108 277 194 238 C253 208 229 151 194 168 C178 175 184 194 201 187',12)
        wing+=cast('M128 248 C74 162 187 164 221 106 C253 53 162 31 148 80 C141 104 178 121 181 93',12)
        wing+=cast('M104 187 Q62 108 110 81 Q129 71 132 90',7)
        for spec in [(55,227,-21,.53,.58),(89,236,-62,.57,.54),(115,234,17,.8,.62),
                     (200,230,-32,.64,.78),(113,170,-6,.83,.82),(166,148,0,.8,.63),
                     (199,124,-32,.78,.9),(219,91,-77,.58,.66),(214,61,-156,.81,.78),
                     (171,53,-194,.78,.68),(85,139,-81,.74,.5)]:
            wing+=blade(*spec)
        for x,y,r in [(201,186,8),(181,93,7),(132,90,5)]:wing+=oval(x,y,r,r,'@m4stud',1,'1a1a1b',1.7)
        a.append(group(f'translate(300 58) scale({sx*.91} .79)',wing))
    shield='M0 69 Q39 70 73 58 C76 142 68 186 0 222 C-68 186 -76 142 -73 58 Q-39 70 0 69Z'
    mid=path(shield,'@m4iron')+cast(shield,9)
    mid+=path('M0 79 Q29 81 63 71 C64 139 58 176 0 209 C-58 176 -64 139 -63 71 Q-29 81 0 79Z','none','7d7e7d',2)
    for sx in (1,-1):
        mid+=group(f'scale({sx} 1)',blade(0,190,-56,.83,.50)+blade(4,167,-80,.64,.39))
        mid+=group(f'scale({sx} 1)',blade(0,263,-79,.3,.42))
    mid+=path('M-13 183 L0 159 L13 183 L0 201Z','@m4raised','222224',1.9)
    a.append(group('translate(300 58) scale(.91 .79)',mid))
    # 背板改圆肩，双侧细藤压在内拱中。火光只打亮向下的窄边。
    a.append(cast('M16 277 V120 C18 -11 582 -11 584 120 V277',6.8))
    a.append(cast('M30 277 V126 C38 6 562 6 570 126 V277',3.2))
    for s in (-1,1):
        a.append(group(f'translate(300 0) scale({s} 1)',blade(0,67,-15,.79,.45)+blade(3,64,-34,.43,.34)))
    a.append(cast('M12 280 H588',8))

    return ''.join(a)


def _clip(code,content):
    return (f'<defs><clipPath id="clipmetal{code}"><rect width="600" height="300"/></clipPath></defs>'
            f'<g clip-path="url(#clipmetal{code})">{content}</g>')


def patterns():
    return {
        'M01':('银盆回藤旋筋','463560','取黄铜盆起伏的葡萄纹，内圈另排十八道旋筋。',
               '从盆背分次锤起果粒与旋筋，再从正面追錾叶脉。',_clip(1,repoussee())),
        'M02':('银錾披羽卷叶','470604','沿银壶足颈的垂叶取势，舒展为横向肩带。',
               '在肩头錾出卷茎与羽片，留暗槽，叶脊磨亮。',_clip(2,feather())),
        'M03':('灰青玻璃立滴','466669','取玻璃杯错落的上挑贴滴和波齿足缘。',
               '将小团热玻璃贴入杯腹，趁软上提，留偏心尖梢。',_clip(3,prunts())),
        'M04':('拱背双卷棕叶','471249','沿铁背板卷叶的走势，以折叶小盾替代王徽。',
               '叶片和边框随铁板同铸，压低叶根，叶脊磨出亮边。',_clip(4,palm()))
    }

