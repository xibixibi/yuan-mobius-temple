"""Fourth plan. Local origin is the centre of the chamber. Local north faces the headboard."""
from models import *
from math import *
plan={'items':[],'boxes':[],'finishes':[],'retire':[]}
used=set()
missing=set()
def axis(yaw=0,pitch=0,roll=0):return Rotation.from_euler('YXZ',[yaw,pitch,roll],degrees=True)
def apply(p,q):
 return (np.asarray(p)+np.array([0,13,-8.5])).round(6).tolist(),q.as_quat().round(7).tolist()
def inspect(k):
 with (out/(k+'.bytes')).open('rb') as f:
  _,n,m=struct.unpack('<iii',f.read(12));f.seek(32*n,1)
  for i in range(m):
   name=f.read(struct.unpack('<i',f.read(4))[0]).decode()
   used.add(name)
   f.seek(struct.unpack('<i',f.read(4))[0]*4,1)
seen=set()
def place(k,p=(0,0,0),yaw=0,pitch=0,roll=0,fix=False,no=False,tag=''):
 if not (out/(k+'.bytes')).exists():
  missing.add(k);return
 if k not in seen:inspect(k);seen.add(k)
 loc,q=apply(p,axis(yaw,pitch,roll))
 plan['items'].append(dict(key=k,p=loc,q=q,label=tag or (k+'_'+str(len(plan['items']))),fixedShell=fix,unlit=no))
def solid(k,p,yaw,d,fix=False):
 x,y,z=p;w,h,b=d
 plan['boxes'].append(dict(name=k,p=np.round([x,13+y+h*.5,z-8.5],6).tolist(),yaw=yaw,size=d,fixedShell=fix))
def local(p,yaw,x=0,y=0,z=0):
 return np.array(p)+axis(yaw).apply([x,y,z])
def at(k,p,yaw,x=0,y=0,z=0,turn=0,tilt=0,roll=0,**kw):
 place(k,local(p,yaw,x,y,z),yaw+turn,tilt,roll,**kw)
def polar(a,r,h=.024):return np.array([r*sin(radians(a)),h,r*cos(radians(a))])
def furnish(k,p,yaw,d=None):
 if not (out/(k+'.bytes')).exists():missing.add(k);return
 place(k,p,yaw)
 if d:solid(k,p,yaw,d)
def candle(p):
 if (out/'L01.bytes').exists():
  place('L01',p)
  from scriptorium import BURN
  taper=2 if p[2]<0 else int(p[0]>0)
  place('ShortTaper'+str(taper),p+[0,.188,0],yaw=(-57,137,28)[taper])
  place('Wick',p+[0,.366-BURN[taper],0],no=True)
def arcsolid(k,yaw,angle,r1,r2,height,n):
 for j in range(n):
  t=yaw+angle*((j+.5)/n-.5)
  solid(k,polar(t,(r1+r2)/2),t,[2*r1*tan(radians(angle/2/n)),height,r2-r1])
def build():
 # The centre remains physically supported by the old concealed grille.
 plan['retire']=['寝殿_立烛台','R01_S_Dais','R01_S_VineLedge','R01_S_CoursedStone','R01_S_Grille','R01_C_FineCandle','R01_C_Foliate','R01_C_SanctuaryCloth']
 for f in ['Env04','Env09','Env21','Env43']:
  db=json.loads((base/'寝殿制作_v0.2/U/Assets/Environment/Models'/(f+'.json')).read_text('utf-8-sig'))
  plan['retire'] += [o['name'] for o in db['objects'] if o['room']=='R01' and o['lod']==0]
 plan['retire']+=['寝殿_门套_', '寝殿_门扇_', '寝殿_门铁件_', '寝殿_灯龛线脚_', '寝殿_灯龛石壳_', '寝殿_灯龛徽记_', '寝殿_灯龛蜡烛_', '寝殿_灯龛烛火_', 'R01_S_ClusteredPiersAndLeafCapitals', 'R01_S_OpenPlinthAndBases']
 import stonecut
 stonecut.install(place,polar,solid)
 import panelling,sys
 panelling.place_all(plan,place,"--sample" in sys.argv)
 place('Apron',fix=True,no=True)
 place('Steps',(0,0,4.35),fix=True)
 place('Stories',(0,-13,0),no=True)
 # The two closed service doors stay on the shell across reversals.
 for a in (-134.55,134.55):
  place('Service',polar(a,7.04),a,fix=True)
  solid('Service',polar(a,7.055),a,[1.619,2.47,.454],fix=True)
 # The pilasters project beyond the circular wall collider.
 for a in np.arange(22.5,360,45):
  solid('Pier',polar(a,7.242),float(a),[.58,3.5,.70],fix=True)
 # The stone shelf, socket and brass vessel share one radial axis.
 plan['retire']+=['寝殿_灯龛铜灯_', '寝殿_灯龛火焰_', 'R01_C_LanternFerrules','R01_C_Rubric','R01_S_HoursShoulder','寝殿_仪轨牌','寝殿_灯芯']
 place('Votive',(6.106,.359,-2.467),112)
 place('VotiveGlass',(6.106,.359,-2.467),112,no=True)
 place('LivingWick',(6.106,1.169,-2.467),112,no=True)
 console=(1.95,0,-5.6)
 turn=180-degrees(.45)
 place('Rubric',console,turn,tag='Rubric')
 for j,h in enumerate((113,164,120)):
  place('Wick',local(console,turn,(j-1)*.211,1.851+h*.001,.079),turn,no=True,tag='RuleCandle'+str(j))
 place('LampFoot',(6.106,.024,-2.467),112)
 solid('LampBase',polar(112,6.89),112,[1.84,2.48,.96])
 solid('LampFoot',(6.106,.024,-2.467),112,[.556,1.89,.556])
 plan['boxes'][-1]['round']=True

 # Recessed wall brackets are children of the same mirrored group as their loads.
 for a in (-164,164):place('SconceCleat',polar(a,7.29,1.98),a)
 place('Ledger',polar(149,6.91,1.37),149)
 place('TextileCleats',polar(45,7.005,1.229),45)
 place('PanelCleats',polar(-148.6,7.066,1.591),-148.6)
 # North platform.
 y=.338;z=4.35
 place('F01',(0,y,z))
 place('F02',(0,y,2.59))
 import tester,loggia
 tester.place_items(place)
 loggia.place_items(place)
 place('D06',(.477,1.206,4.46),-12)
 for sign in (-1,1):
  place('D05',(sign*1.102,1.454,2.866),0)
  place('D07',(sign*.907,y+.055,4.56),90*sign)
  stand=np.array([sign*1.686,y,4.93])
  furnish('F03',stand,0,[.57,.707,.535])
  # Baked occlusion + penumbra in the floor atlas replace the point-light hard outline.
  plan['items'][-1]['unlit']=True
  candle(stand+[0,.711,0])
  for r in [-1,1]:solid('Post',(sign*1.064,y,z+r*1.38),0,[.14,3.02,.14])
 # Preserve the original crouch clearance (the upholstered surfaces yield).
 solid('Box',(0,y,2.59),0,[1.10,.323,.512])
 solid('Bed',(0,y,z),0,[2.102,.59,2.80])
 solid('Tester',(0,y+.74,z+1.355),0,[1.95,1.95,.19])
 # Wardrobe travels with the content group, physical contacts use the stable parent.
 a=-112.6;p=polar(a,6.245)
 place('Cabinet',p,a)
 for j,s in enumerate([-1,1]):
  at('Leaf'+str(j),p,a,s*.613,0,-.453,0,tag='Hinge'+str(j))
  solid('Wing',local(p,a,s*.994,0,-.068),a,[.738,2.59,.97])
 solid('Board',local(p,a,0,0,.499),a,[1.38,2.61,.085])
 solid('Sill',local(p,a,0,0,-.01),a,[1.3,.175,1.025])
 at('D04',p,a,0,.817,.299)
 # Mirrored dressing desk. A single mirror is built into F06.
 a=-90;p=polar(a,6.51)
 furnish('F06',p,a,[1.712,.844,.92])
 furnish('F12',polar(a,5.52),a,[.46,.45,.389])
 for key,x,z in [('B05',-.525,.066),('S09',.272,.077),('S08',.566,-.15),('S10',.593,.12),('P12',.22,-.177)]:at(key,p,a,x,.844,z,12)
 # Living and ablution bays.
 a=-45.7;p=polar(a,6.4)
 place('F05',p,a);arcsolid('Wash',a,29,6.024,6.98,.96,5)
 for key,x,z in [('S01',-.59,.02),('S02',0,-.062),('S03',.64,.035),('B04',.64,.035),('S05',-1.016,.10),('L03',-1.237,-.103)]:
  at(key,p,a,x,.964+(.1 if key=='B04' else 0),z)
 at('D11',p,a,1.026,.608,-.427,8.7)
 a=45;p=polar(a,6.485)
 place('F13',p,a);arcsolid('Bench',a,28,6.1,6.93,.47,5)
 for dx in [-.955,0,.955]:at('D08' if not dx else 'Cushion',p,a,dx,.482,.22-dx*dx*.074,dx*8,-6)
 place('D02',polar(a,7.005,1.229),a)
 tea=polar(a,4.765)
 furnish('F10',tea,22.5,[.84,.55,.84])
 at('S12',tea,a,0,.56)
 for key,x,z,t,h in [('B06',-.074,.021,0,.594),('B07',.049,.044,0,.592),('B08',.003,-.049,0,.598)]:
  at(key,tea,a,x,h,z,t)
 furnish('F14',polar(62,5.67),71,[.71,1.01,.65])
 furnish('F15',polar(65,4.87),71,[.572,.306,.36])
 # Fireplace elevation. Respect the existing lamp alcove at the south-east end.
 a=90;p=np.array([6.37,.024,.535])
 if (out/'L12.bytes').exists():
  place('L12',p,90)
  place('Flue',p,90)
  place('BayCarving',p,90)
  place('HearthRelief',p,90)
  solid('Fireplace',local(p,a,0,0,.268),a,[2.36,4.27,1.074])
  solid('Plinth',p,a,[2.665,.214,1.556])
  for key,x,h,depth in [('L10',0,.22,.285),('L11',0,.22,-.21),('L15',0,.22,.59),
                       ('L14',-.028,.374,.21),('L14',.043,.374,.361),('L14',0,.506,.287)]:
   at(key,p,a,x,h,depth)
  at('L13',p,a,-.981,1.031,-.181)
  at('L08',p,a,-.889,.435,-.239,0,2)
  at('L09',p,a,-1.073,.4,-.241,0,2)
  at('Embers',p,a,0,.244,.285,no=True)
 from volumes import shelved
 for i,t in enumerate([69.4,101.5]):
  shelf=polar(t,6.768)
  furnish('F08',shelf,t,[.864,3.24,.47])
  for row in range(6):
   h=.826 if not row else .842+row*.384
   count=[2,3,6,3,4,5][(row+i*3)%6]
   if row==0 and i==0:
    at('P06',shelf,t,.118,h,-.085,-8)
   if row==1 or (i and row==0):
    for j in range(2+row):
     at('P01',shelf,t,.168,h+.049*j,-.036,5*sin(2*j+row))
    at('P07',shelf,t,.157,h+.049*(2+row),-.06,-4)
   if row==3 and not i:at('L03',shelf,t,-.155,h,-.07,12)
   for volume,x,z in shelved(i,row,count):
    at(volume,shelf,t,x,h,z)
 # Desk: the pupil and the priest both face the fire, the book rests against a 24 degree support.
 desk=np.array([4.516,.024,-1.257])
 a=90
 furnish('F09',desk,a,[1.575,.768,.778])
 for k,x,z,yaw in [('F16',-.36,-.789,-83),('Fold',.34,-.838,-100)]:
  furnish(k,local(desk,a,x,0,z),yaw,[.451 if k=='F16' else .606,.697,.44])
 at('P05',desk,a,0,.77,.12)
 at('P02',desk,a,0,.89125,.1167,0,-24)
 at('P04',desk,a,.439,.77,-.18)
 at('P08',desk,a,.206,.77,-.263,-8)
 at('P03',desk,a,.114,.79,-.276,-8,0,-85)
 at('P15',desk,a,-.412,.77,-.226,4)
 at('P16',desk,a,-.412,.776,-.236,-3)
 at('P10',desk,a,.568,.77,-.123,21)
 at('P14',desk,a,.43,.77,.112,-6)
 at('P01',desk,a,-.543,.77,.08,12)
 at('P09',desk,a,-.541,.821,.079,2)
 candle(local(desk,a,.64,.77,.209))
 # Service cabinet on the west side of the entrance. No side passage is cut.
 a=-148.6;p=polar(a,6.652)
 furnish('F07',p,a,[1.51,.96,.567])
 at('S07',p,a,-.149,.934,-.035)
 at('S14',p,a,.434,.934,.018)
 at('S06',p,a,-.275,.952,-.04)
 at('S13',p,a,-.06,.952,-.07)
 at('S15',p,a,-.148,.952,.088)
 at('D03',p,a,0,1.567,.414)
 at('TriptychFrame',p,a,0,1.567,.414)
 at('P11',p,a,-.565,.934,-.08)
 at('L06',p,a,.231,.934,-.163,0)
 # Twin shelf in the empty south-east bay, outside the main entrance sight line.
 a=149;p=polar(a,6.91,1.37)
 place('F11',p,a)
 solid('Shelf',polar(a,6.999),a,[1.59,2.40,.673])
 for key,x,z,h,t in [('S04',-.5,-.023,.256,10),('S05',-.244,-.063,.256,0),('S05',-.131,-.033,.256,0),('S11',.386,-.017,.256,0),('L07',-.467,-.07,.748,0),('L05',-.115,-.048,.748,0),('P07',.439,-.027,.748,-2),('S15',.159,-.036,.748,0)]:
  at(key,p,a,x,h,z,t)
 for a in (-164,164):
  place('L04',polar(a,7.29,1.98),a)
  place('OilWick',polar(a,7.20,2.122),a,no=True)
 import studiolo
 studiolo.place_items(plan,place)
 import goldsmith
 goldsmith.install(plan,place)
 from atelier import lights
 lights(place)
 import vaultcraft
 vaultcraft.install(plan,place)
def materials():
 wood='walnut umber pear maple ebony amber lime oak'.split()
 metal='silver chased bronze iron gold brass pewter mirror'.split()
 fabric='camel piping flax velvet wine blue indigo sage silk T01 T02 T03 T04'.split()
 hues=dict(PortalCourse='89786a',cream='f8ebd8',ochre='c19556',glass='9cbabd',water='83a4b0',mirror='d1d7df',ruby='901f36',plum='533755',ink='29263c',green='526a40',flame='ffbc60',limestone='e5d3b9',plaster='f2dfbd',woodpanel='945738')
 hues.update(VLTGlass='ffffff',LivingLight='ffffff',Windshield='ffffff',VotiveBronze='b07a47',Burnished='ebbf75',MidnightGlaze='223953',Cloisonne='17324c',RiteWax='eed9b6')
 for k in sorted(used):
  tex=k if (out/(k+'.png')).exists() else ''
  if k=='woodpanel':tex='walnut'
  if k=='bedrug':tex='wine'
  relief='';tint='ffffff';m=0;gloss=.34;nap=0;amount=0;mode=0;bright=1
  if k in wood or k=='woodpanel':
   relief='CutWalnut';amount=.62;gloss=.38;bright=1.09;mode=5
  elif k in metal:
   relief='hammerN';amount=.18;gloss=.69;m=.78
   if k in ('silver','chased','pewter'):m=.84;gloss=.824 if k=='silver' else .706;amount=.108
   if k in ('silver','chased'):
    mode=9 if k=='silver' else 10
    gloss=.763 if k=='silver' else .642
    amount=.145 if k=='silver' else .218
   if k in ('bronze','brass','gold','iron'):
    mode=13 if k=='bronze' else 14 if k!='iron' else 15
    gloss=.43 if k=='iron' else .68 if k=='gold' else .592
    m=.68 if k=='iron' else .81
    amount=.19 if k=='iron' else .127
   if k=='mirror':amount=.01;gloss=.958;m=.94
  elif k in ('VotiveBronze','Burnished'):
   relief='hammerN';mode=17 if k=='VotiveBronze' else 18
   amount=.042 if mode==17 else .11;gloss=.366 if mode==17 else .64;m=.81 if mode==17 else .86
  elif k=='Cloisonne':gloss=.58;m=.55;mode=20
  elif k=='MidnightGlaze':gloss=.72;m=.32
  elif k=='RiteField':relief='RiteCut';amount=.73;gloss=.43;m=.42;mode=19
  elif k=='BenchVeneer':relief='BenchGrain';mode=0;gloss=.37;amount=.37;bright=1.04
  elif k=='SilkFloss':relief='SilkTwist';mode=0;gloss=.36;nap=.84;amount=.68;bright=1.
  elif k=='CourtIntarsia':relief='CutWalnut';mode=0;gloss=.32;amount=.22;tint='E2DFDD'
  elif k=='GardenTriptych':relief='CutStone';mode=11;gloss=.19;amount=.14;bright=.96
  elif k=='oil':hues[k]='5c350f';gloss=.88;m=.16
  elif k=='OilLight':hues[k]='ffc674';mode=16
  elif k=='MaiolicaBlu':
   hues[k]='274978';gloss=.45;relief='CutStone';amount=.103;mode=3
  elif k=='BedArt':
   mode=2;relief='weftN';nap=.76;gloss=.27;amount=.35;bright=1.10
  elif k in ('ArtBayVerde','ArtBayRosso','ArtBayAlabaster'):
   mode=3;gloss=.46;relief='CutStone';amount=.23
  elif k=='PortalInlay':
   mode=0;relief='PortalRelief';amount=.34;gloss=.39;bright=1.08
  elif k=='ArtWoodInlay':
   mode=0;relief='ArtWoodRelief';amount=.36;gloss=.39;bright=1.07
  elif k=='ArtWoodWalnut':
   mode=5;relief='CutWalnut';amount=.41;gloss=.34;bright=1.03
  elif k=='Dais':
   mode=2;relief='weftN';nap=.51;gloss=.23;amount=.42;bright=.93
  elif k in fabric or k in ('Field','bedrug'):
   relief='weftN';gloss=.17;nap=.84;amount=.49
   if k=='Field':mode=1;nap=.31;amount=.41;bright=.913
   if k.startswith('T') or k=='bedrug':mode=2
  elif k.startswith('Paint'):mode=11;gloss=.09;bright=.957;relief='CutStone';amount=.265
  elif k in ('stone','limestone','plaster','cream'):mode=3;gloss=.26;relief='CutStone';amount=.51;tex='' if k=='stone' else tex;hues['stone']='D9CEBA'
  elif k=='HearthCarve':relief='HearthCarveN';gloss=.24;amount=.72;hues[k]='D9CEBA'
  elif k=='HearthCast':tex='iron';tint='736558';m=.51;gloss=.25;relief='hammerN';amount=.43
  elif k=='HearthBark':gloss=.14;relief='HearthBarkN';amount=.68;mode=12
  elif k=='kiln':
   mode=6;relief='KilnN';amount=.71;gloss=.14;hues['kiln']='845541'
  elif k=='flame':mode=7
  elif k=='FolioRecto':relief='CutStone';amount=.14;gloss=.22
  elif k=='leather':mode=4;relief='skinN';amount=.45;gloss=.36
  elif k in ('water','glass'):m=.42;gloss=.92
  if not tex and k not in hues and k!='fire':print('No texture',k)
  if not tex:tint=hues.get(k,'c9a784')
  plan['finishes'].append(dict(name=k,tex=tex,normal=relief,color=tint,spec=[m,gloss,nap,amount],kind=mode,brightness=bright))
if __name__=='__main__':
 from seat import settle
 from woodcut import finish_room
 build();finish_room(plan);settle(plan);materials()
 from contact import bake
 bake(plan)
 print(len(plan['items']),'placements',len(seen),'files',len(plan['boxes']),'contacts',len(used),'materials','missing',sorted(missing))
 (out/'layout.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1),'utf8')
