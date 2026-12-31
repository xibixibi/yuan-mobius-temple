"""Same-scale 2D wall and tabletop studies for the catalogue. No placement is saved to the game."""
from functools import lru_cache
from PIL import Image
import numpy as np
from draft import catalog,rotmat
from plates import paint,data
@lru_cache(None)
def elem(k,sub):
 q=catalog[k].copy()
 if sub:q['parts']=[q['parts'][i-1] for i in sub]
 if len(q['parts'])<3:
  v=np.concatenate([pts[fs] for g in q['parts'] for pts,fs,m in g['pieces']])
  from plates import rgb
  colors=np.concatenate([np.tile((*rgb[m],1),(len(fs),1)) for g in q['parts'] for pts,fs,m in g['pieces']]).astype('uint8')
  return v,colors
 v,colors,*_=data(q)
 return v,colors
def combined(items):
 points=[];colors=[]
 for k,xyz,*other in items:
  r=other[0] if other else (0,0,0)
  v,c=elem(k,other[1] if len(other)>1 else ())
  points.append((v@rotmat(r).T+xyz) if any(r) else v+xyz)
  colors.append(c)
 return np.concatenate(points),np.concatenate(colors)
def candle(x,y,z):
 return [('L01',(x,y,z)),('L02',(x,y,z+188))]
def fruit(z=0):
 return [('S12',(0,0,z)),('B06',(-74,21,z+34)),('B07',(49,44,z+32)),('B08',(3,-49,z+38),(-9,0,7))]
def boards():
 bed=[('F01',(0,0,0)),('D01',(0,1590,2975)),('F02',(0,-1860,0))]
 fire=[('L12',(0,0,0)),('L15',(0,590,220)),('L10',(0,285,220)),('L11',(0,-210,220)),('L14',(0,305,374))]
 for a in (-1,1):
  bed += [('F03',(a*1590,0,0))]+candle(a*1590,0,711)
  fire += [('F08',(a*1900,496,0))]
  for row in range(6):
   for j in range((4,6,5,3,5,6)[(row+(a+1))%6]):
    fire += [('P13',(a*1900+a*(268-108*j),464,826 if row==0 else 839+row*384))]
 wash=[('F05',(0,0,0)),('S02',(0,-89,964)),('S01',(-580,65,964)),('S03',(593,80,964)),('B04',(593,80,1064)),('D11',(943,-511,603),(0,0,-8.5))]
 seat=[('F13',(0,0,0)),('D02',(0,641,1212)),('F10',(0,-1380,0))]+[('D08',(xx,10,482)) for xx in (-942,0,942)]
 for key,pt,*r in fruit(560):seat.append((key,(pt[0],pt[1]-1380,pt[2]),*r))
 wash2=[('S01',(-424,25,0)),('S02',(0,-48,0)),('S03',(347,144,0)),('B04',(347,144,100))]
 desk=[('P05',(0,0,0)),('P02',(0,-3.3,121.25),(24,0,0)),('P04',(367,-145,0),(0,0,0),(1,2,3,4)),('P03',(367,-145,23),(-5,9,3)),('P04',(449,-122,-66),(0,0,0),(5,)),('P01',(-427,-50,0),(0,0,-10))]+candle(350,145,0)
 return [bed,fire,wash,seat,wash2,desk,fruit()]
walls=[
 ('寝床与双侧矮柜','F01  ·  F02  ·  F03  ·  D01  ·  L01  ·  L02','床柱高 3250，横帷挂在床头墙上。左右各留一盏夜烛。','F01'),
 ('炉身与成对书柜','L12  ·  L15  ·  L10  ·  L11  ·  L14  ·  F08  ·  P13','石炉高 4900，书柜高 3250。书格净高约 358，厚册高 330。','L12'),
 ('盥洗台与银器','F05  ·  S01  ·  S02  ·  S03  ·  B04  ·  D11','石台高 964。巾端在手边垂下，器物沿台面分开。','F05'),
 ('弧座与整幅挂毯','F13  ·  D02  ·  D08  ·  F10  ·  S12  ·  B06–08','坐垫高 482。三只靠枕低于靠背，壁毯底边留出墙色。','F13')]
hand=[
 ('银瓶与百合','S01    S02    S03    B04','细颈高壶与短颈花瓶分出水和花的用途。','银盆外径 529，腹浅，保留完整的内膛。','银瓶最窄内径 65，束茎控制在 55 以内。','B04 的根部在瓶底以上 100 处。','S03'),
 ('摊开的经书','P01    P02    P03    P04    P05    L01    L02','左边的褐皮书已合起，右边的墨盂揭开了盖。','展开页宽 477，压在宽 520 的读书架上。','书架倾角 24°，低唇承托书脚。','蜡烛底部入筒，落座在烛台底面以上 188。','P05'),
 ('果盘的宽沿','S12    B06    B07    B08','短足将果子托起，盘心前缘仍能看见暗银。','外径约 381。苹果与梨错开，以低葡萄串收前景。','盘沿用疏密相间的扇区，果皮留自然色差。','放在八角几上，盘沿内收，让出整圈异色木镶。','S12')]
def draw(b):
 import bed,living,light,flora,wood,vessels,study,decor
 lists=boards()
 b.start('四组陈设立面','四组共用比例，尺寸单位为毫米。各组沿各自墙段正投影，横向间距只为观察尺寸关系。','立面     /     01',2630)
 scale=.238
 for i,(h,keys,txt,tg) in enumerate(walls):
  x=70+i%2*1222
  y=239 if i<2 else 1563
  height=1194 if i<2 else 745
  b.d.rectangle((x,y,x+1197,y+height),fill='#fffef9')
  v,c=combined(lists[i])
  w1=int(np.ptp(v[:,:,0])*scale+10);h1=int(np.ptp(v[:,:,2])*scale+10)
  obj,*_=paint(v,c,(w1,h1),0,scale)
  b.im.paste(obj,(x+(1198-w1)//2,y+height-h1))
  b.d.line((x,y+height,x+1197,y+height),fill=b.hair,width=3)
  b.t(x+8,y+height+43,h,36,b.ink,True)
  b.t(x+1184,y+height+44,keys,24,b.rus,True,715,'rm')
  b.t(x+8,y+height+94,txt,28,b.mut,False,1180)
 m=2459
 for i in range(4):
  b.d.rectangle((72+119*i,m,72+119*(i+1),m+18),b.ink if i%2==0 else b.hair)
 for j in range(3):b.t(72+238*j,m+51,str(j*1000),23,b.ink,1)
 b.t(2480,m+20,'各组按单品设计尺寸组合    /    挂高与横向留量为构图建议，最终位置沿用地编。',29,b.mut,0,1720,'rm')
 b.save('06_陈设等比例立面')
 b.start('手边的器物','每组内部沿用单品尺寸，三组独立放大。读书架与书页共用倾角，执壶与银瓶同底线。','近看     /     02',2235)
 for i,(h,keys,a,d,e,f,tg) in enumerate(hand):
  y=251+653*i
  v,c=combined(lists[i+4])
  obj,*_=paint(v,c,(1245,567))
  b.d.rectangle((70,y,1351,y+596),fill='#fffef9')
  b.im.paste(obj,(89,y+13))
  b.t(1434,y+73,h,51,b.ink,1)
  b.t(1434,y+158,keys,28,b.rus,1)
  for j,txt in enumerate([a,d,e,f]):
   b.t(1434,y+266+75*j,txt,33,b.mut if j else b.ink,j==0,1030)
  if i!=2:b.bar(y+624)
 b.save('07_近景组合')
def entries():
 yield 'wall','06_陈设等比例立面','四组陈设立面',[((70+i%2*1222,239 if i<2 else 1563,1198,1299 if i<2 else 863),row[-1]) for i,row in enumerate(walls)]
 yield 'hand','07_近景组合','手边的器物',[((70,251+i*653,2410,597),row[-1]) for i,row in enumerate(hand)]
