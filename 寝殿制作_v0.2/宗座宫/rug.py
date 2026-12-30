"""Vector carpet plan, wool borders and inlaid marble. SVG in metres x 100."""
from models import *
from math import *
import subprocess
s=[]
def el(k,params):s.append('<'+k+' '+params+'/>')
def path(d,color='none',line='none',width=1):el('path',f'd="{d}" fill="{color}" stroke="{line}" stroke-width="{width}" stroke-linejoin="round"')
def circle(r,f='none',st='none',w=1,x=0,y=0):el('circle',f'cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{st}" stroke-width="{w}"')
def ro(a,x=0,y=0,k=1):s.append(f'<g transform="rotate({a}) translate({x} {y}) scale({k})">')
def close():s.append('</g>')
def border(r,*colors):
 for c,w in colors:circle(r-w/2,'none',c,w);r-=w
red='#8a2531';ink='#441b25';leaf='#c98b60';iv='#eed5a6';dark='#25413b';rose='#aa4850';gold='#c79959'
def bloom(c,b):
 for j in range(8):
  ro(j*45);path('M0 0 Q-12 -17 0 -34 Q12 -17 0 0Z',c,b,.75);path('M0 -6L-2 -17L0 -30L2 -17Z',b);close()
 circle(6,b,c,1.3);circle(2,c)
def vine(b,c):
 for i in (-1,1):
  s.append(f'<g transform="scale({i} 1)">')
  path('M0 4C-2 -18 35 -41 31 -10C30 3 9 9 12 -9C12 -17 22 -17 21 -10C22 -5 18 -6 18 -6','none',b,1.35)
  path('M1 -6Q-1 -21 8 -27L7 -22Q16 -32 23 -28Q15 -22 14 -18Q5 -17 1 -6 M3 1Q18 11 32 0L30 6Q25 18 13 11L17 15Z',b,c,.55)
  path('M22 -6 Q21 -14 13 -22Q29 -20 22 -6',b)
  circle(2.4,b,x=23,y=-7)
  close()
def draw():
 s.append('<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="4096" viewBox="-800 -800 1600 1600">')
 s.append('''<defs><pattern id="rose" x="0" y="0" width="54" height="54" patternUnits="userSpaceOnUse"><rect width="54" height="54" fill="#d3b88e"/>''')
 for x,y in [(0,0),(54,0),(27,27),(54,54),(0,54)]:
  ro(0,x,y,.44);bloom('#c29d73','#e5cda2');close()
  for a in range(4):
   ro(a*90,x-27 if a==0 else 0,0,.5);close()
 path('M0 27Q28 28 27 0Q26 27 54 27Q26 26 27 54Q28 27 0 27','#c8a576','#ead1a9',1)
 s.append('</pattern></defs>')
 circle(1200,'url(#rose)')
 border(742,(dark,8),(iv,2),(gold,4),(ink,2),(dark,36),(gold,3),(iv,2),(red,5),(gold,2))
 for j in range(112):
  ro(j*360/112,0,-708,.53);path('M-32 0L0 -25L32 0L0 25Z','#9a6037',iv,2);bloom('#8a5839',iv);close()
 # The peripheral strip of marble has individually set diamonds.
 border(362,(ink,2),(iv,3),(gold,2),(dark,6),(iv,36),(red,3),(gold,2),(iv,3),(ink,2))
 for j in range(60):
  ro(j*6,0,-330,.97)
  path('M-17 0L0 -17L17 0L0 17Z',dark if j%2 else '#733434','#a87953',.72)
  circle(3.3,'#d4bd90');close()
 for a in [0,180]:
  ro(a)
  for k,w in enumerate([96,93,90,86,79,77,73]):
   path(f'M{-w} 0V800H{w}V0Z',[ink,gold,iv,ink,rose,leaf,red][k])
  for x in [-62,62]:
   path(f'M{x} 150V800','none','#b24c4e',1.5)
   for j in range(22):
    ro(0,x,235+j*27,.32);bloom('#b95d50',red);close()
  for j in range(6):
   ro(0,0,341+j*83,1.1);bloom('#d99e69','#722634');close()
  for j in range(7):
   ro(0,0,301+j*83,.64);vine('#b85d4e',red);close()
  close()
 border(304,(ink,3),(gold,2),(rose,4),(iv,1.5),(red,10),(gold,2),(ink,5),(leaf,1.5))
 circle(275,'#852534')
 border(274,(rose,2),(ink,14),(leaf,1.4),(red,5),(gold,1.1),(red,57),(rose,3),(ink,20),(leaf,1.4),(red,4),(iv,1),(ink,5))
 for j in range(96):
  ro(j*3.75,0,-265,.191);bloom('#d49462','#773133');close()
 for j in range(24):
  ro(j*15,0,-218,.93);vine('#ce7961','#63282c');close()
  ro(j*15+7.5,0,-220,.39);bloom('#d79c6c',ink);close()
  ro(j*15,0,-186,.61);path('M-40 0 Q-22 -25 0 0Q22 25 40 0M-40 0 Q-22 25 0 0 Q22 -25 40 0','none',leaf,2);close()
 for j in range(20):
  ro(18*j,0,-151,.72);bloom('#ab4651','#682433');close()
  ro(18*j+9,0,-146,.47);vine('#ca795e','#7a2634');close()
 border(130,(ink,3),(iv,2),(gold,4),(red,2),(gold,1))
 circle(118,'#e9d4b5')
 circle(111,'none','#b38a57',.85);circle(108,'none','#c4a374',.45)
 for j in range(8):
  ro(45*j,0,0,1 if j%2==0 else .83)
  path('M0 -24C-6 -43 -30 -49 -13 -69Q-2 -80 0 -103Q4 -84 15 -67Q25 -52 0 -24Z','#f5e8ce','#ac733c',1.26)
  path('M0 -24Q-14 -50 -5 -65L0 -102L2 -66L0 -24','#d3b080')
  path('M0 -28Q20 -54 7 -67','none','#b3885a',.8);close()
 circle(23,'#f1dec4','#996335',1.7);circle(19,'#efe0be',gold,.85)
 s.append('</svg>')
 Path('圣毯与晨祷石.svg').write_text(''.join(s),'utf8')
 node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
 subprocess.run([str(node/'bin/node.exe'),'-e',"require(process.argv[1]+'/node_modules/sharp')('圣毯与晨祷石.svg').png().toFile(process.argv[2])",str(node),str(out/'Field.png')],check=True)
if __name__=='__main__':draw()
