"""Original R01 carving, intarsia and pierced metal designs. Design units 600 × 300."""
from math import *
from random import Random
def g(x,body):return f'<g transform="{x}">{body}</g>'
def p(d,f='none',s='none',w=1):return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
def c(x,y,r,f,s='none',w=1):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{s}" stroke-width="{w}"/>'
def r(x,y,w,h,f):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}"/>'
def grad(n,stops,vert=0):
 return f'<linearGradient id="{n}" x2="{1-vert}" y2="{vert}">'+''.join(f'<stop offset="{i/(len(stops.split())-1)}" stop-color="#{a}"/>' for i,a in enumerate(stops.split()))+'</linearGradient>'
defs='<defs>'+grad('wal','341914 633323 854a2c 5b301e 3a1c15')+grad('rib','28160e 653722 c38b51 794324 5a2c18 3a1b13 1e100d')+grad('frame','311814 ac6d3e 754021 442012 301612',1)+grad('metal','282421 76675b 59493c 3a332d 282421 514943 202021',1)+grad('br','533825 9f744b c79862 825936 433126',1)+grad('fold','22100c 542810 95512a c28245 683119 482212 2f170e 150b09 8b4824 ae6c3d 8b4521 623119 331811')+grad('plane','573829 68412e 503426 643e2b 42261c',1)+'</defs>'
wal='url(#wal)';rib='url(#rib)';fr='url(#frame)';br='url(#br)';iron='url(#metal)';honey='#c29569';shade='#271410';gold='#c49760'
def grain(vertical=False):
 rng=Random(347);q=''
 for j in range(230):
  a=rng.randrange(305);x=rng.randrange(-60,575);l=rng.randrange(60,302)
  q+=p(f'M{x} {a}q{l*.4} {rng.randrange(-6,7)} {l} {rng.randrange(-3,3)}','none',rng.choice(['#160808','#fdc98f','#400c03']),rng.choice([.4,.68,.95]))
 return '<g opacity=".14">'+(g('translate(600) rotate(90) scale(.5 2)',q) if vertical else q)+'</g>'
def carve(d,w=12,accent=False):
 return g('translate(1 4)',p(d,'none','#160b09',w+5))+p(d,'none','#492210',w+2)+p(d,'none','#86502f',w-1)+g('translate(-1 -1.5)',p(d,'none','#b57943' if not accent else gold,w*.26))+p(d,'none','#673315',1)
def boards():
 return defs+r(0,0,600,300,'url(#plane)')+grain()+''.join(r(0,a,600,2,'#a3673a')+r(0,a+2,600,3,'#421b10') for a in [17,277])
def cube():
 d=boards()
 d+=r(0,49,600,202,'#321910')
 for j in range(5):
  for i in range(12):
   x=(i-1)*60+30*(j%2);y=59+52*j
   a=p('M0 -34L30 -17L0 0L-30 -17Z','#d1a06a',shade,1)+p('M-30 -17L0 0V34L-30 17Z','#88492a',shade)+p('M30 -17L0 0V34L30 17Z','#422217',shade)
   for b in range(3):
    a+=g(f'rotate({120*b})',p('M-21 -17L0 -5L21 -17L0 -29Z','none',['#966335','#a66b3b','#ce9358'][b],1.1))
   d+=g(f'translate({x} {y})',a)
 for y,s in [(0,1),(300,-1)]:
  band=r(0,0,600,49,'url(#plane)')+r(0,20,600,34,shade)+r(0,23,600,3,gold)+r(0,48,600,3,gold)
  for x in range(-20,601,20):band+=g(f'translate({x} 29)',p('M0 0H10L20 8L10 16H0L10 8Z','#b97d46')+p('M10 0H20L30 8L20 16H10L20 8Z','#efd298'))
  d+=g(f'translate(0 {y}) scale(1 {s})',band)
 return d+grain()
def sprig(m):
 return p('M0 27C-2 14 -26 13 -26 -7 Q-22 -3 -13 -6Q-22 -20 -11 -28L-5 -21 Q-6 -30 0 -40Q7 -31 6 -20L12 -29Q23 -17 14 -6Q23 -4 27 -9C26 12 4 17 0 27Z',m,'#261914',2)+p('M0 25V-26 M0 12Q6 0 16 -1 M0 12 Q-6 0 -16 -1 M0 -1 L10 -15 M0 -1 L-10 -15','none',honey,1.4)
def vine():
 d=boards()+r(0,38,600,224,shade)
 for i in range(-1,3):
  a=carve('M0 150 C64 20 93 20 150 150 S236 280 300 150',13,True)
  for x,y,k in [(0,0,1),(150,300,-1)]:
   q=carve('M148 146 C100 48 26 144 76 173 Q107 190 112 155 Q114 138 99 139',8)
   q+=g('translate(39 192) rotate(213) scale(1.22)',sprig('#996141'))
   q+=p('M59 158Q50 166 35 197M95 107Q92 75 104 68M110 153 Q99 158 96 181','none','#ba7e48',4)
   q+=g('translate(108 88) rotate(64) scale(.71)',sprig('#835132'))
   for j,n in enumerate([4,3,2,1]):
    for t in range(n):
     h=97+(t-(n-1)*.5)*17;v=188+14*j
     q+=c(h,v,9.1,br,shade,1.2)+c(h-2,v-3,2,'#ffe3a0')
   a+=g(f'translate({x} {y}) scale(1 {k})',q)
  d+=g(f'translate({300*i})',a)
 for y in [34,261]:d+=r(0,y,600,6,fr)+r(0,y,600,1.5,honey)
 return d+grain()

def peg(x,y,R=9):return c(x+1,y+2,R+2,'#191916')+c(x,y,R,br,'#2b241b',1.5)+c(x-2,y-3,R*.23,'#fae3aa')
def pad():
 d=boards()+r(22,89,565,130,'#221613')+r(22,83,565,130,iron)+r(44,96,450,104,wal)+r(507,84,80,128,iron)
 d+=r(538,74,47,148,'url(#rib)')+g('translate(586 73) rotate(90)',r(0,0,150,48,iron)+r(10,0,7,48,br)+r(134,0,7,48,br))
 for x in [517,62]:
  for y in [117,179]:d+=peg(x,y,8)
 return d
def ribbon():
 d=pad()
 for i in range(5):
  q=''
  for j in [(-1)**i,-(-1)**i]:
   a='M0 0 Q42 -92 84 0'
   q+=g(f'scale(1 {j})',p(a,'none','#1f1b18',17)+p(a,'none','#676057',12)+g('translate(0 -3)',p(a,'none','#b4a78b',2))+p(a,'none','#353330',1))
  d+=g(f'translate({70+i*84} 148)',q+c(42,0,0,shade))
 for i in range(4):
  a='M-13 -18 Q0 0 13 18'
  d+=g(f'translate({154+i*84} 148) scale(1 {(-1)**i})',p(a,'none','#1d1814',16)+p(a,'none','#68625b',12)+g('translate(2 -1)',p(a,'none','#b4a78b',2)))
 return d
def strap():
 d=pad()
 for i in range(4):
  a='M-24 0L0 0 C35 -51 62 -53 105 0 L116 0 M101 -4 Q63 -35 48 6 Q42 25 16 9 M48 5 Q57 46 80 53 M38 -36L29 -53'
  q=p(a,'none','#181617',13)+p(a,'none','#615d55',9)+g('translate(0 -2)',p(a,'none','#a7a28f',1.5))
  q+=g('translate(35 4) rotate(-122) scale(.83 .73)',sprig(iron))+g('translate(73 17) rotate(42) scale(.53)',sprig(iron))
  d+=g(f'translate({71+105*i} 148) scale(1 {(-1)**i})',q)
 return d
def lock():
 d=boards()
 for x,k in [(300,1),(112,.63),(488,.63)]:
  a='M0 -119 C37 -119 29 -82 9 -70 C55 -45 96 -101 46 -103 C73 -129 98 -108 111 -76 Q70 -44 112 0 Q64 23 106 73 Q89 75 86 86 Q84 116 43 112 Q78 92 55 79 Q22 63 0 85 Q-22 63 -55 79 Q-78 92 -43 112 Q-84 116 -86 86 Q-89 75 -106 73 Q-64 23 -112 0 Q-70 -44 -111 -76 C-98 -108 -73 -129 -46 -103 C-96 -101 -55 -45 -9 -70 C-29 -82 -37 -119 0 -119Z'
  b=g('translate(3 5)',p(a,'#241714'))+p(a,iron,'#211e1c',3)+g('scale(.97)',p(a,'none','#a29175',1.7))
  for i in [-1,1]:
   h='M15 49 C17 16 69 17 69 -22 C69 -60 23 -50 26 -22 C30 3 62 -16 46 -28'
   b+=g(f'scale({i} 1)',p(h,'none','#131315',11)+p(h,'none','#806854',7)+g('translate(0 -2)',p(h,'none','#cab18b',2))+peg(87,-78,6)+peg(74,62,6))
  b+=peg(0,-94,12)+p('M-10 0A20 20 0 1 1 10 0L14 37Q0 49 -14 37Z','#170f0e','#99856e',1.7)
  d+=g(f'translate({x} 152) scale({k})',b)
 return d
def lancetlock():
 d=boards()
 for x in [126,300,474]:
  a='M-71 117V-66L0 -124L71 -66V117Z'
  b=g('translate(4 5)',p(a,shade))+p(a,iron,'#241e1b',3)+g('scale(.94)',p(a,'none','#bea17d',2))
  for j in [-1,1]:
   e='M23 57V-32 Q21 -51 39 -64 Q57 -51 55 -32V57Z'
   b+=g(f'scale({j} 1)',p(e,'#382016','#100e0e',3)+p('M23 -9L31 -15L23 -20M23 11L31 5L23 0M23 31L31 25L23 20M23 51L31 45L23 40',iron)+p('M18 72 Q54 56 56 97Q50 88 42 95 Q33 103 29 86Q35 89 39 83Q37 75 18 80Z','#381d12','#1f1310',2)+peg(55,-64,5)+peg(55,103,5))
  b+=p('M-8 0A14 14 0 1 1 8 0L11 51H-11Z','#190e09','#c1a77b',1.6)
  for j in range(3):b+=g(f'translate(0 -70) rotate({120*j})',p('M0 0 C-32 -23 0 -40 0 -21 C0 -40 32 -23 0 0Z','#382016','#180e0b',1.4))
  d+=g(f'translate({x} 154)',b+peg(0,86,7))
 return d
# Walnut marquetry, derived from the cabinet register in the room view.
pale='#c89e6d';pear='#a56a41';mid='#81502e';ink='#2c1b18';dark='#492c21';black='#211414';wax='#dfbe8b'
def boxline(x,y,w,h,co,stroke=1.2):
 return p(f'M{x} {y}h{w}v{h}h{-w}Z','none',co,stroke)
def frame():
 d=r(0,0,600,300,wal)+r(9,9,582,282,'url(#plane)')
 for i,co,b in [(5,ink,4),(11,pale,2),(15,black,2),(19,pear,3),(25,ink,3),(28,pale,1.3)]:
  d+=boxline(i,i,600-2*i,300-2*i,co,b)
 for x in [19,581]:
  for y in [19,281]:d+=p(f'M{x} {y-7}l7 7-7 7-7-7Z',pale,ink,1.5)
 return d
def tile(n,q):
 return f'<defs><pattern id="{n}" patternUnits="userSpaceOnUse" x="0" y="0" width="68" height="98">{q}</pattern></defs>'
def lattice():
 d=defs+frame()+r(31,31,538,238,black)
 for i in range(-1,9):
  for j in range(-1,4):
   d+=g(f'translate({i*68+32} {j*98+10})',p('M0 49L34 0L68 49L34 98Z',dark,ink,6)+p('M0 49L34 0L68 49L56 49L34 18L12 49Z','#150f0e')+p('M0 49L34 98L68 49L56 49L34 80L12 49Z',mid))
 b=''
 for i in range(-5,10):
  for s in [-1,1]:
   x=i*68+33
   a=f'M{x} 10 l{204*s} 294'
   b+=p(a,'none',black,14)+p(a,'none',pear if s<0 else '#a9764b',11)+g('translate(-2 -2)',p(a,'none',pale,2))
 for i in range(-1,9):
  for j in range(-1,6):
   x=i*68+33+34*(j%2);y=j*49+10
   b+=g(f'translate({x} {y}) rotate({(-1)**j*34})',r(-5,-9,10,18,pear)+r(-4,-9,1.3,18,pale)+c(0,0,2.5,dark)+c(-.5,-.7,1,pale))
 d='<defs><clipPath id="box"><rect x="31" y="31" width="538" height="238"/></clipPath></defs>'+defs+frame()+'<g clip-path="url(#box)">'+d.replace(defs,'')+b+'</g>'
 return d+grain(True)
def books():
 d=defs+frame()+r(30,30,540,240,ink)+p('M30 270L93 218H507L570 270Z',mid)+p('M30 30L93 73V218L30 270Z',dark)+p('M570 30L507 73V218L570 270Z',pear)
 for x in range(33,569,34):d+=p(f'M{x} 268L{300+(x-300)*.76} 218','none',dark,1.1)
 for x,y,w,rot,col in [(73,128,145,-2,'#995d32'),(70,152,136,2,mid),(85,178,143,-2,pear),(63,207,148,0,'#b28454')]:
  a=r(0,0,w,26,dark)+r(4,5,w-4,15,'#d6ad74')+r(1,0,w+5,4,col)+r(1,21,w+4,4,col)+p(f'M{w+6} 0l31 -16v22l-31 19Z',mid,black)+p(f'M0 0l29 -16h{w+8}l-31 16Z',col,ink)
  for z in range(8,19,3):a+=p(f'M10 {z}h{w-20}','none',mid,.65)
  for xx in [26,w-25]:a+=r(xx,-1,8,27,dark)+r(xx+1,6,5,8,pale)
  d+=g(f'translate({x} {y}) rotate({rot})',a)
 d+=p('M287 243L314 230L325 208H340L353 230L377 243L370 248H296Z',pear,black,2)+r(300,237,66,5,pale)
 d+=p('M334 225V190M241 160Q329 270 424 160','none',pear,6)
 a=c(0,0,83,ink,mid,4)+c(0,0,80,'none',pale,2)
 for j in range(0,360,6):
  a+=g(f'rotate({j})',p(f'M0 -78v{6 if j%30==0 else 3}','none',pale,1.3))
 for ang,h,col in [(0,29,pear),(90,32,pale),(30,15,pale),(-67,22,'#a17141')]:
  a+=g(f'rotate({ang})',f'<ellipse rx="73" ry="{h}" fill="none" stroke="{col}" stroke-width="3.3"/>')
 a+=p('M-46 84L46 -84','none',wax,2)+c(0,0,7,pear,pale,1)
 d+=g('translate(333 135)',a)
 for x,y,sc in [(472,215,.9),(518,230,.67)]:
  b=p('M-25 0H25L18 -7Q50 -44 22 -64Q9 -75 9 -111L15 -117H-15L-9 -111Q-9 -74 -22 -64Q-50 -44 -18 -7Z',pear,ink,2)
  b+=p('M-10 -10Q-34 -41 -16 -60Q-5 -71 -5 -107M-28 -45Q0 -37 28 -45M-14 -116H14','none',pale,3)
  b+=p('M7 -84Q49 -93 26 -58','none',pale,4)
  d+=g(f'translate({x} {y}) scale({sc})',b)
 return d+grain()
def portico(cols):
 d=''
 for i in range(cols):
  a=r(0,0,42,64,pear)+p('M6 64V28A15 15 0 0 1 36 28V64Z',black)+p('M4 28A17 17 0 0 1 38 28','none',pale,2)
  a+=r(1,24,5,38,pale)+r(0,22,9,4,wax)+r(2,61,7,3,wax)
  a+=p('M36 62V28Q36 17 27 15L30 22V58Z',mid)
  d+=g(f'translate({i*42} 0)',a)
 return d
def city():
 d=defs+frame()+r(31,31,538,238,dark)
 d+=p('M31 198L133 102L196 138L330 93L420 110L523 72L567 119V240H31Z','#67412e')
 for i in range(16):
  u=36+32*i;h=54+int(48*sin(i*3.56)**2)
  a=r(0,0,33,h,mid)+p('M-2 0L10 -10H28L35 0Z',pear)+r(0,0,22,h,pear)
  for x in [4,14]:
   for y in [9,29]:a+=r(x,y,4,11,ink)
  d+=g(f'translate({u} {190-h})',a)
 d+=r(33,199,534,68,pear)
 for x in range(35,567,26):d+=p(f'M{x} 267L{300+(x-300)*.27} 199','none',dark,1.1)
 for y in [207,214,225,241,261]:d+=r(33,y,533,2,dark)
 for s in [-1,1]:
  wing=p('M60 136L196 78V261L60 201Z',mid,ink,1.6)+p('M60 131L196 72V84L60 140Z',pale,dark)
  for i in range(5):
   v=(i/5)**1.43
   wing+=g(f'translate({60+123*v} {161-36*v}) skewY(14) scale({.37+.54*v} {.56+1.44*v})',portico(1))
  wing+=r(193,65,10,200,pale)+r(198,65,6,200,pear)
  wing+=r(123,66,33,60,pear)+r(144,66,13,49,mid)+r(120,65,40,5,pale)+p('M120 65L138 36L160 65Z',ink)
  for x in [128,137,147]:wing+=r(x,75,4,13,dark)
  d+=g(f'translate(300 0) scale({s} 1)',wing)
 midsection=r(222,110,156,92,pale)+r(215,108,170,6,mid)+p('M224 103L300 75L376 103Z',pear,ink,1.3)+c(300,92,6,dark)
 midsection+=p('M240 96Q246 54 300 49Q354 54 360 96L300 74Z',mid,ink)
 for x in [-46,-21,0,21,46]:midsection+=p(f'M300 50Q{300+x} 63 {300+x} {74+abs(x)*.31}','none',pale,1.6)
 d+=midsection+g('translate(225 124) scale(1.19 1.17)',portico(3))+r(211,199,178,5,dark)+r(205,205,190,4,pale)+r(292,39,16,13,pear)+r(298,33,4,8,pale)
 return d+grain()
def medallion():
 d=defs+frame()+r(30,30,540,240,dark)
 for x,scale in [(122,.62),(300,1),(478,.62)]:
  q=c(0,0,111,ink,pear,3)+c(0,0,105,mid,pale,2)+c(0,0,92,dark,ink,2)
  for i in range(24):
   q+=g(f'rotate({i*15})',p('M-12 -92L0 -98L12 -92L0 -104Z',pale if i%2 else ink))
  for i in range(8):
   q+=g(f'rotate({i*45})',p('M0 -11L-19 -47L0 -89Z',pale)+p('M0 -11L19 -47L0 -89Z',mid)+p('M0 -18L18 -49L28 -67L22 -44Z',pear)+p('M0 -18L22 -44L28 -67Z',ink))
  q+=c(0,0,24,ink,pale,2)+c(0,0,17,mid,pear,3)+c(0,0,8,pale)
  d+=g(f'translate({x} 150) scale({scale})',q)
 return d+grain()
def leafband():
 q=defs+frame()+r(31,31,538,238,dark)
 # One laurel wreath; two branches also specify the embroidery on the D01 hanging.
 q+=c(300,150,111,ink,mid,3)+c(300,150,104,dark,pale,1.6)
 for sign in (-1,1):
  a=p('M0 89 C72 86 121 -25 11 -87','none',pear,3)
  for j in range(8):
   th=j*20+11
   branch=p('M0 75 Q3 60 32 53 Q29 70 0 75Z',pale,ink,.65)+p('M0 75Q15 65 25 60','none',mid,1.3)
   branch+=p('M1 74 Q11 92 44 82 Q22 73 1 74Z',pear,ink,.6)+p('M3 75Q22 81 37 81','none',dark,1)
   a+=g(f'rotate({-th})',branch)
  a+=p('M0 88 Q-7 86 -27 98 Q-10 103 0 88Z',pale)
  a+=p('M111 0C174 -93 249 -87 243 -5C240 54 172 54 174 6C175 -31 215 -28 210 -2Q207 8 197 7','none',pear,4)
  a+=p('M115 -6C171 -56 236 -47 240 -17M123 -17Q160 -40 187 -17 M150 -31Q175 -29 173 3 M138 -21 Q163 20 149 69 M148 37Q157 67 202 76','none',pale,2.4)
  for x,y,ang,f in [(161,5,167,mid),(152,-65,59,pale),(210,74,93,pear),(137,42,209,pear),(223,-47,115,mid),(236,51,205,pale)]:
   a+=g(f'translate({x} {y}) rotate({ang}) scale(.72)',sprig(f))
  q+=g(f'translate(300 150) scale({sign} 1)',a)
 for i in range(6):
  q+=g(f'translate(300 150) rotate({i*60})',p('M0 -4Q-17 -24 0 -49 Q16 -21 0 -4Z',pale if i%2 else pear,ink,1.6)+p('M0 -5V-41','none',mid,1.2))
 return q+c(300,150,11,ink,pear,2)+c(300,150,6,pale)+grain()
def trim():
 q=defs+frame()+r(30,30,540,240,dark)
 for yy in [80,150,220]:
  b=''
  for j in range(12):
   b+=g(f'translate({j*44} 0)',p('M0 0Q22 -31 44 0M0 0Q22 31 44 0','none',pear,5)+p('M-9 -11L7 10','none',ink,7)+p('M-9 -11L7 10','none',pale,4)+p('M15 0L22 -5L29 0L22 5Z',pale))
  q+=g(f'translate(40 {yy})',r(-5,-25,530,50,ink)+r(-5,-21,530,1,pale)+r(-5,21,530,1,pale)+b)
 return q+grain()
def patterns():
 return {
  'W01':('菱格柜扇','198556','从古比奥书斋的柜门取斜交格棂与暗底。','三色木片切出棂条的亮面和投影，实板留住柜内隐私。',lattice()),
  'W02':('书册、星仪与双瓶','198556','取书斋嵌木搁架的空间错觉，换成神子的日用器物。','书口用浅枫，弧环以窄梨木拼接，透视留在门面内。',books()),
  'W03':('城门与柱廊','198556','借书斋木片透视法，重新绘制成对柱廊和圆顶。','地面向中央收束，深木嵌出拱下背光，浅木留给台阶。',city()),
  'W04':('三色木镶与羽边','198556','从不同木色形成的透视中提炼出短斜切片。','案边只取上下羽列，立方格仅用于小幅边板。',cube()),
  'W05':('月桂圆章与折叶','463560','借盆内的回藤走势，改作月桂圆章与两翼折叶。','逐段嵌梨木枝，叶端换色，窄处只取单枝。',leafband()),
  'W06':('双股编带嵌线','471624','将实物铰叶里的双波带展开为窄木镶线。','交错处一深一浅，单件择一行沿横枋平嵌。',trim()),
  'W07':('折叶透铁长铰','471622','取长铰的镂叶结构，削弱原先的亮金边。','铁叶连框锻成，握持处收圆，暗铆钉处略亮。',strap()),
  'W08':('旧铜双卷锁饰','468806','取十五世纪锁面成对的内卷和钩形转折。','仅在匣扣使用一枚，中央为正样，左右为缩小对照。',lock()),
  'W09':('放射木片圆章','198556','取书斋下段的圆形分格，改用扇形木片。','按明暗交替平嵌，圆心用木钉，避开搭铰和拉环。',medallion())}

