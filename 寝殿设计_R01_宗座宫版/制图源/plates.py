"""Technical plate generator for R01. Run build_raster.cmd then python plates.py."""
import ctypes,json,os,sys,importlib,math,functools
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from draft import catalog
from placement import plans
from samples import read
patterns=read()
base=Path(__file__).resolve().parent.parent
out=base/'图册';out.mkdir(exist_ok=True)
palette='''wood 754932 胡桃木
maple d6b181 浅枫木
pear ac7448 梨木
ebony 352625 乌木
sage 728575 灰绿
slate 4e6580 石蓝
gesso e1d9c9 灰白石
patina 856748 旧铜
madder 86323d 茜红
plum 5c425c 葡萄紫
pome a54a39 果红
bud b7be88 芽绿
lining ab7268 衬绸
fawn c19878 驼色
linenlight f1e9d8 细麻
feather f2e6cc 羽片
horn d9ba84 角质
parch ecd6a5 羊皮纸
bone e7d6ad 仿骨
oak 936339 橡木
wool a5493f 羊毛
silk bd9257 丝绸
cloud bc9066 锦缎
flax e3cea5 亚麻
dark 492c22 深色木
gold b2915c 鎏金
bronze 956343 青铜
brass ac8054 黄铜
silver bfc6cc 银
iron 485258 锻铁
red 9c3942 绯红织物
velvet 721f30 丝绒
ivory f5e8d6 象牙白
linen e6d8c2 亚麻
paper f4deb2 羊皮纸
blue 304767 群青
green 30604d 深绿
glass 96c6c8 玻璃
stone d2bea1 石材
white fff5df 暖白
black 302825 墨黑
ink 1e2e43 靛墨
brown 765039 棕色
wax f2d490 蜂蜡
sealwax 932c31 红封蜡
redhide a53839 绯红鞣革
petal fff9ed 花瓣
leaf 4f674c 叶绿
leaf2 899461 嫩绿
amber d5782e 琥珀
water 809fbe 水
clay b46446 陶
leather 7f422f 鞣革
ochre bc874c 赭黄
rose aa6061 玫瑰红'''
rgb={};cn={}
for ln in palette.splitlines():
 k,col,desc=ln.split();rgb[k]=tuple(bytes.fromhex(col));cn[k]=desc
ink='#21334a';grey='#53657a';rust='#853443';line='#cabba4';cream='#f7f4ee';white='#fffef9';light='#ebe2d9'
raster=ctypes.CDLL(str(Path(os.environ['TEMP'])/'r01vatican.dll')).paint
raster.argtypes=[ctypes.c_int]*3+[ctypes.c_void_p]*4+[ctypes.c_float];raster.restype=None
@functools.lru_cache(None)
def font(sz,b):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',sz)
def text(x,y,s,size=30,co=ink,b=False,anchor='lm',mx=2400):
 while draw.textlength(s,font=font(size,b))>mx:size-=1
 draw.text((x,y),s,font=font(size,b),fill=co,anchor=anchor)
def seg(x,y,X,Y,col=line,w=2):draw.line((x,y,X,Y),col,width=w)
def fmt(q):
 return ('%.1f'%q).rstrip('0').rstrip('.')
def dims(q):return ' × '.join(fmt(t) for t in q)
def data(o):
 V=[];K=[];T=[];P=[]
 for i,g in enumerate(o['parts']):
  assert g['pieces'] and len(g['offset'])==3
  raw=[]
  for v,fs,mat in g['pieces']:
   assert np.isfinite(v).all() and fs.size
   raw.append(v);V.append(v[fs]);K.append(np.tile((*rgb[mat],i+1),(len(fs),1)))
  pts=np.concatenate(raw);M=pts.min(0);L=pts.max(0);T.extend([M,L])
  P.append(dict(id=i+1,name=g['name'],mat=g['mat'],materials=sorted(set(k[2] for k in g['pieces'])),offset=list(g['offset']),minimum=M.round(3).tolist(),maximum=L.round(3).tolist(),size=(L-M).round(2).tolist()))
 T=np.array(T);lo=T.min(0);hi=T.max(0)
 assert 3<=len(P)<=8 and min(hi-lo)>.001
 return np.concatenate(V),np.concatenate(K).astype('uint8'),lo,hi,P
def project(v,view):
 if view==0:return v[:,:,[0,2,1]]*(1,-1,-1)
 if view==1:return v[:,:,[1,2,0]]*(1,-1,1)
 if view==2:return v*(1,-1,1)
 ang,tilt=np.radians([33,31])
 return v@np.array([[np.cos(ang),np.sin(ang),0],[np.sin(ang)*np.sin(tilt),-np.cos(ang)*np.sin(tilt),-np.cos(tilt)],[np.sin(ang)*np.cos(tilt),-np.cos(ang)*np.cos(tilt),np.sin(tilt)]]).T
def paint(v,k,size,view=3,sc=None):
 aa=2;w,h=size
 t=project(v,view);flat=t.reshape(-1,3);lo=flat.min(0);hi=flat.max(0);dx,dy,dz=hi-lo
 sc=sc or min((w-8)/dx,(h-8)/dy)
 t=np.ascontiguousarray(((t-(lo+hi)/2)*sc+[w/2,h/2,0])*aa,dtype='float32')
 im=np.empty((aa*h,aa*w,3),'uint8');im[:]=(255,254,249)
 ids=np.zeros(im.shape[:2],dtype='uint8')
 raster(aa*w,aa*h,len(k),t.ctypes.data,k.ctypes.data,im.ctypes.data,ids.ctypes.data,dz*sc*aa)
 return Image.fromarray(im).resize(size,Image.Resampling.LANCZOS),ids[::2,::2],dx*sc,dy*sc
def marker(x,y,i):
 draw.ellipse((x-18,y-18,x+18,y+18),fill=ink,outline=white,width=2)
 text(x,y-1,str(i),21,white,True,'mm')
def refpanel(code,page,item):
 refs={}
 for fn in Path(__file__).parent.glob('*refs.json'):
  refs.update(json.loads(fn.read_text('utf-8-sig')))
 ids,learn,change=refs[code]
 item.update(ref=ids.split(),learn=learn,change=change)
 draw.rectangle((0,1800,2560,2260),fill='#f0ebdf')
 text(61,1841,'实物与图像依据     /     纽约大都会艺术博物馆     ·     The Met Open Access',29,ink,True)
 text(2494,1840,'藏品号及年代据馆方记录     /     点击图册条目可查看原件',23,grey,anchor='rm')
 for i,num in enumerate(ids.split()[:2]):
  root=base/'馆藏'
  q=json.loads((root/(num+'.json')).read_text('utf8'))
  assert q['isPublicDomain']
  pic=Image.open(root/(num+'.jpg')).convert('RGB')
  pic.thumbnail((300,322),Image.Resampling.LANCZOS)
  x=60+788*i
  page.paste(pic,(int(x+(300-pic.width)/2),int(2054-pic.height/2)))
  t=x+319
  text(t,1917,'MET   /   '+q['accessionNumber'],24,rust,True,mx=440)
  title=q['title'].split('(')[0].strip()
  import textwrap
  for j,row in enumerate(textwrap.wrap(title,29)[:2]):text(t,1960+j*34,row,25,ink,True,mx=428)
  text(t,2049,q['objectDate'],22,ink,True,mx=433)
  for j,row in enumerate(textwrap.wrap(q['medium'],35)[:3]):text(t,2091+j*30,row,21,grey,mx=431)
  text(t,2206,'metmuseum.org/art/collection/search/'+num,18,grey,mx=443)
 seg(1632,1890,1632,2216)
 text(1670,1920,'取法',28,rust,True);text(1670,1973,learn,29,ink,mx=819)
 text(1670,2054,'寝殿改编',28,rust,True);text(1670,2108,change,29,ink,mx=820)
 text(1670,2200,'完整证据链    '+'   /   '.join(ids.split()),22,grey,mx=812)
def render(o):
 global draw
 v,k,lo,hi,parts=data(o);span=hi-lo;code=o['code']
 item={a:b for a,b in o.items() if a!='parts'};item.update(edition='R01 宗座宫版 · REV 04',size=span.round(2).tolist(),minZ=round(lo[2],2),parts=parts)
 page=Image.new('RGB',(2560,2592),cream);draw=ImageDraw.Draw(page)
 draw.rectangle((0,0,2560,14),fill=ink)
 text(62,85,code,65,rust,True)
 text(256,84,o['name'],53,ink,True,mx=880)
 text(2492,57,'圆与莫比乌斯环    /    R01     ·     '+o['category'],31,ink,True,'rm')
 text(2492,112,'宗座宫版     /     REV 04     ·     设计图     /     毫米',25,grey,False,'rm')
 text(65,157,'外包尺寸    '+dims(span)+'     （宽 × 深 × 高）',29,grey)
 seg(60,192,2500,192,ink,3)
 rects=[(55,218,814,890),(834,218,1593,890),(55,912,814,1584),(1613,218,2505,1584),(834,912,1593,1584)]
 for x,y,X,Y in rects:draw.rectangle((x,y,X,Y),fill=white,outline=line,width=2)
 sc=505/span.max()
 for vi,(x,y,X,Y) in enumerate(rects[:3]):
  text(x+32,y+42,['01    正视','02    右视','03    俯视'][vi],31,ink,True)
  text(X-22,y+42,['朝向 −Y','左为正面','下为正面'][vi],23,grey,anchor='rm')
  w=h=518;cx=x+412;cy=y+339
  im,ids,dx,dy=paint(v,k,(w,h),vi,sc);assert ids.any(),(code,vi)
  page.paste(im,(cx-w//2,cy-h//2))
  A,B=[(0,2),(1,2),(0,1)][vi]
  def measure(a,b,c,d,s,t):
   seg(a,b,c,d,grey);seg(a-6,b+6,a+6,b-6,grey);seg(c-6,d+6,c+6,d-6,grey)
   if t:text((a+c)/2,b+26,s,23,ink,True,'mm')
   else:text(a-12,(b+d)/2,s,22,ink,True,'rm',96)
  measure(cx-dx/2,Y-60,cx+dx/2,Y-60,fmt(span[A]),True)
  measure(x+113,cy-dy/2,x+113,cy+dy/2,fmt(span[B]),False)
 text(864,954,'04    装配轴测',31,ink,True);text(1566,954,'独立缩放',23,grey,anchor='rm')
 im,_,_,_=paint(v,k,(658,539));page.paste(im,(882,1004))
 text(1645,260,'05    分解轴测',31,ink,True);text(2475,261,'按部件组与工艺层拆分',23,grey,anchor='rm')
 U=np.array([p['offset'] for p in parts],dtype=float);n=len(parts);shift=v+U[k[:,3]-1,None,:]
 def explode(V):return paint(V,k,(754,670))[:2]
 im,ids=explode(shift)
 ids_cnt=np.bincount(ids.ravel(),minlength=n+1)[1:]
 # If a hidden internal layer is too small, show a separated array rather than an opaque callout.
 if min(ids_cnt)<24:
  for factor in [1.65,2.25]:
   sample,ii=explode(v+U[k[:,3]-1,None,:]*factor)
   ic=np.bincount(ii.ravel(),minlength=n+1)[1:]
   if min(ic)>min(ids_cnt):im,ids,ids_cnt=sample,ii,ic;item['explodeScale']=factor
 if min(ids_cnt)<10:
  coords=np.array([[(j%2-.5)*1.32,0,(n//2-j//2)*1.34] for j in range(n)])*max(span)
  offsets=coords-np.array([(np.array(p['minimum'])+p['maximum'])*.5 for p in parts])
  im,ids=explode(v+offsets[k[:,3]-1,None,:]);item['isolated']=True
 x=1681;y=309
 page.paste(im,(x,y));placed=[]
 for j in range(n):
  yy,xx=np.where(ids==j+1)
  if not len(xx):raise ValueError((code,j+1))
  mx,my=np.median(xx),np.median(yy)
  dist=(xx-mx)**2+(yy-my)**2
  best=(1e10,0,0,0,0)
  for t in range(16):
   a=math.tau*t/16;u=math.cos(a);q=math.sin(a)
   l=np.argmax(xx*u+yy*q-.001*dist)
   sx,sy=xx[l],yy[l]
   for rr in (35,54,78,108,136):
    px=int(sx+rr*u);py=int(sy+rr*q)
    if not (-37<=px<=791 and -1<=py<=679) or any(math.hypot(px-X,py-Y)<43 for X,Y in placed):continue
    penalty=0
    if -18<px<772 and -18<py<688:penalty=np.count_nonzero(ids[max(0,py-19):py+20,max(0,px-19):px+20])*.13
    score=rr+penalty+.00048*dist[l]
    if score<best[0]:best=(score,px,py,sx,sy)
  _,px,py,sx,sy=best;placed.append((px,py))
  seg(x+px,y+py,x+sx,y+sy,white,5);seg(x+px,y+py,x+sx,y+sy,ink,2)
  draw.ellipse((x+sx-4,y+sy-4,x+sx+4,y+sy+4),fill=ink)
  marker(x+px,y+py,j+1)
 seg(1642,1016,2475,1016)
 for X,s in [(1649,'组'),(1706,'部件'),(1956,'主材 / 表面'),(2130,'分组尺寸  W × D × H')]:text(X,1050,s,23,grey,True)
 for j,p in enumerate(parts):
  y=1110+j*60
  marker(1664,y,j+1);text(1706,y,p['name'],25,ink,True,mx=236)
  draw.rectangle((1955,y-11,1977,y+11),rgb[p['mat']],outline=grey)
  text(1990,y,cn[p['mat']],22,grey,mx=131);text(2130,y,dims(p['size']),23,ink,mx=339)
  if j<n-1:seg(1651,y+30,2470,y+30,light,1)
 for j,(a,b) in enumerate([('造型核对',o['look']),('制作要点',o['tech'])]):
  x=65+j*1250;text(x,1644,a,27,rust,True);text(x,1693,b.replace('；','，'),28,ink,mx=1178)
 seg(59,1733,2500,1733);text(61,1765,'三视图同比例   /   尺寸取自同一套设计图稿   /   分解间距仅作示意   /   成品材质与细节另验',23,grey)
 text(2490,1765,code+'    ·    '+str(n)+' 组',23,grey,True,'rm')
 refpanel(code,page,item)
 keys,note=plans[code]
 item.update(patterns=keys,placement=note,patternSources=[patterns[k]['ref'] for k in keys])
 seg(60,2261,2500,2261,ink,3)
 text(65,2323,'06    细部落位' if keys else '06    近看细节',33,rust,True)
 if keys:
  for j,key in enumerate(keys):
   p=patterns[key]
   x=2486-448*len(keys)+j*448
   tile=Image.open(base/'纹样'/(key+'.png')).convert('RGB').resize((432,216),Image.Resampling.LANCZOS)
   page.paste(tile,(x,2285))
   text(x,2544,key+'   '+p['name'],25,ink,True,mx=427)
  width=2390-448*len(keys)
  text(65,2401,'    /    '.join(k+'   '+patterns[k]['name'] for k in keys),29,ink,True,mx=width)
  text(65,2468,note,30,ink,mx=width)
  text(65,2540,'彩样示工艺与排布，三视图只标主要轮廓，细纹依本栏制作。',24,grey,mx=width)
 else:
  text(65,2411,note,34,ink,True,mx=2380)
  text(65,2520,'观察材料转折、表面肌理与接触部位的细小变化。',25,grey)
 item={k:(v.replace('；','，') if isinstance(v,str) else v) for k,v in item.items()}
 page.save(out/(code+'.png'),compress_level=3)
 return item
if __name__=='__main__':
 for group in ['bed','living','light','flora','wood','vessels','study','decor']:
  if Path(__file__).with_name(group+'.py').exists():importlib.import_module(group)
 target=sys.argv[1:]
 for code in sorted(catalog):
  if target and not any(code.startswith(p) for p in target):continue
  print(code,flush=True)
  entry=render(catalog[code])
  (out/(code+'.json')).write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf8')

