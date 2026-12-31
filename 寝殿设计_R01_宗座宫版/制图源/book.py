from samples import *
import guide,arrange
from placement import plans
from functools import lru_cache
from collections import Counter
import io,os
from reportlab import rl_config
rl_config.useA85=0
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from html import escape
import xml.etree.ElementTree as ET
ink='#21334a';mut='#53657a';ppr='#f7f4ee';gold='#ebd7b8';rus='#853443';hair='#cabba4'
cats={'F':'寝具、柜桌与座椅','D':'织物、壁饰与随身物','S':'银器与玻璃','L':'灯烛、炉具与壁炉','P':'书籍、书具与仪器','B':'百合、花插与鲜果'}
pat=read()
assets={k:json.loads((base/'图册'/(k+'.json')).read_text('utf8')) for g in cats for k in sorted(plans) if k.startswith(g)}
def meta(n):return json.loads((base/'馆藏'/(n+'.json')).read_text('utf8'))
def ref(n):return meta(n)['objectURL']
def num(z):return ('%.1f'%z).rstrip('0').rstrip('.')
def dims(q):return ' × '.join(map(num,q['size']))+' mm'
@lru_cache(None)
def font(sz,b):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',sz)
def t(x,y,s,z=30,c=ink,b=False,w=2450,a='lm'):
 while d.textlength(s,font=font(z,b))>w:z-=1
 d.text((x,y),s,c,font=font(z,b),anchor=a)
def bar(y):d.line((70,y,2490,y),fill=hair,width=2)
def start(title,subtitle,tag,H=1910):
 global im,d
 im=Image.new('RGB',(2560,H),ppr);d=ImageDraw.Draw(im)
 d.rectangle((0,0,2560,199),ink)
 t(70,77,title,58,ppr,1);t(72,151,subtitle,29,gold)
 t(2484,101,tag,36,ppr,1,805,'rm')
def pic(file,x,y,w,h,crop=None,save=None):
 with Image.open(file) as src:
  p=src.crop(crop) if crop else src.copy()
 if save:
  p.thumbnail((440,362),Image.Resampling.LANCZOS)
  p.save(save,quality=92)
 p.thumbnail((w,h),Image.Resampling.LANCZOS)
 im.paste(p,(x+(w-p.width)//2,y+(h-p.height)//2),p if p.mode=='RGBA' else None)
def save(name):im.save(base/(name+'.png'),compress_level=4)
def sample(k,x,y,w,h):pic(out/(k+'.png'),x,y,w,h)
def asset(k,x,y,w,h,save=None):pic(base/'图册'/(k+'.png'),x,y,w,h,(876,996,1552,1553),save)
def hero():
 start('神子寝殿    /    纹样总览','依次为九款木作与五金、五款织物与书页、四款器物细节。右下编号指向主要用例。','R01      ·      18 款工艺彩样',2470)
 order='W01 W02 W03 W04 W05 W06 W07 W08 W09 T01 T02 T03 T04 T05 M01 M02 M03 M04'.split()
 for i,k in enumerate(order):
  x=70+i%3*815;y=230+i//3*370
  sample(k,x,y,782,302)
  t(x+88,y+330,k,27,rus,1);t(x+164,y+330,pat[k]['name'],30,ink,1,438)
  t(x+688,y+330,uses[k][0],24,mut,1,106,'rm')
 save('01_纹样总览')
def cabinet():
 start('四扇门上的错视木镶嵌','F04    /    弧形衣柜    ·    展开立面配色稿    /    几何尺寸以技术图为准','R01     ·     木作与铁作')
 pic(out/'F04_衣柜展立面.png',43,233,1594,1464)
 for i,k in enumerate(['W01','W02','W03']):
  x=1706;y=244+i*495
  sample(k,x,y,720,360)
  t(x,y+398,k+'    '+pat[k]['name'],35,ink,1)
  t(x,y+454,['深浅木片交错。格眼是实板的暗面，不透光。','书册、星仪、天平与瓶器逐扇变化。','柱廊、门楼、圆顶与庭院依次落在下段。'][i],27,mut,0,774)
 bar(1759)
 t(66,1815,'四扇同宽，器物与菱格上下错置。中央两扇可开启，门后留出藏身净空，正面不标出入口。',33,ink,1)
 t(67,1870,'前后半径 5840 / 6950 mm     ·     张角 26°     ·     高 2660 mm     /     只看纹样位置时将弧面展开，实际柜体贴合圆墙。',26,mut)
 save('02_四扇衣柜展立面')
groups=[('格棂、器物与城景','W01 W02 W03'),('羽边、月桂与编带','W04 W05 W06'),('铁铰、锁面与圆章','W07 W08 W09'),('床帐与日用织物','T01 T02 T03'),('壁毯、书页与锤揲','T04 T05 M01'),('银、玻璃与铸铁','M02 M03 M04')]
targets={'W01':'F04','W02':'F04','W03':'F02','W04':'F09','W05':'F05','W06':'F14','W07':'F07','W08':'S10','W09':'F08','T01':'D10','T02':'D08','T03':'D11','T04':'D02','T05':'P02','M01':'S02','M02':'S01','M03':'S05','M04':'L15'}
uses={k:[targets[k]]+[z for z,q in assets.items() if k in q['patterns'] and z!=targets[k]] for k in pat}
def spreads():
 for i,(title,keys) in enumerate(groups):
  start(title,'左为大都会艺术博物馆藏品图，中为本作改绘，右为在寝殿中的用法。点左图可查原件，右侧编号对应全册技术图。',f'纹样取法     /     {i+1:02d}')
  for j,k in enumerate(keys.split()):
   info=pat[k];refid=info['ref'];m=meta(refid);y=240+j*552
   pic(base/'馆藏'/(refid+'.jpg'),64,y,451,352)
   t(68,y+391,'MET    '+m['accessionNumber'],26,rus,1,452)
   t(68,y+436,m['title'].split('(')[0],26,ink,1,452)
   t(68,y+482,m['objectDate'],24,mut,0,460)
   sample(k,558,y,984,492)
   x=1601
   t(x,y+38,k+'     '+info['name'],38,ink,1,882)
   t(x,y+112,info['learn'],28,mut,0,873);t(x,y+162,info['tech'],28,mut,0,874)
   z=targets[k];q=assets[z]
   asset(z,x,y+236,293,245)
   t(x+323,y+254,z+'   '+q['name'],29,rus,1,550)
   txt=q['placement']
   lines=[]
   while txt:
    cut=min(len(txt),19)
    if txt[cut:cut+1] in ('。','，','、','。','）','！','？'):cut+=1
    lines.append(txt[:cut]);txt=txt[cut:]
   for l,ln in enumerate(lines):t(x+323,y+320+l*42,ln,26,ink,0,553)
   if len(uses[k])>1:t(x+323,y+483,'局部变化    '+'    '.join(uses[k][1:]),23,mut,0,549)
   if j<2:bar(y+523)
  save('纹样/图版%02d'%(i+1))
thumb=base/'图册'/'索引';thumb.mkdir(exist_ok=True)
def index(g):
 kk=[k for k in assets if k[0]==g];n=5 if len(kk)>16 else 4
 rows=(len(kk)+n-1)//n;w=2420//n;h=395 if n==5 else 465
 start(cats[g],'点击任一件进入单品图。左上角编号返回本页。整组装配与可替换的单件分别列出。',f'索引     /     {g}      ·      {len(kk)} 个条目',302+h*rows)
 for i,k in enumerate(kk):
  x=70+i%n*w;y=236+i//n*h
  d.rectangle((x+6,y,x+w-8,y+h-26),fill='#fffef9',outline='#d4c7ae',width=2)
  asset(k,x+14,y+8,w-32,h-122,thumb/(k+'.jpg'))
  t(x+23,y+h-72,k,28,rus,1);t(x+102,y+h-72,assets[k]['name'],29,ink,1,w-129)
 save('图册/索引/'+g)
def pages():
 yield from guide.entries()
 yield from arrange.entries()
 yield 'overview','01_纹样总览','18 款纹样总览',[((70+i%3*815,225+i//3*370,790,370),'p'+str(i//3)) for i in range(18)]
 yield 'wardrobe','02_四扇衣柜展立面','四扇衣柜展开立面',[((50,240,1560,1430),'F04'),((1706,241,727,1471),'p0')]
 for i,(title,keys) in enumerate(groups):
  ll=[]
  for j,k in enumerate(keys.split()):
   y=240+j*552
   ll.extend([((62,y,466,510),ref(pat[k]['ref'])),((552,y,997,497),'overview'),((1595,y+213,890,294),targets[k])])
  yield 'p'+str(i),'纹样/图版%02d'%(i+1),'纹样  /  '+title,ll
 for g,title in cats.items():
  kk=[k for k in assets if k[0]==g];n=5 if len(kk)>16 else 4
  w=2420//n;h=395 if n==5 else 465
  yield g,'图册/索引/'+g,g+'  /  '+title,[((70+i%n*w,235+i//n*h,w,h),k) for i,k in enumerate(kk)]
 for k,q in assets.items():
  ll=[((30,13,218,144),k[0])]
  for i,n in enumerate(q['ref'][:2]):ll.append(((60+i*788,1885,770,349),ref(n)))
  if len(q['ref'])>2:ll.append(((1655,2164,831,78),ref(q['ref'][2])))
  if k in ('F06','F21'):ll.append(((1655,1860,840,290),'https://www.nationalgallery.org.uk/paintings/jan-van-eyck-the-arnolfini-portrait'))
  for i,pid in enumerate(q['patterns']):
   ll.append(((2486-448*len(q['patterns'])+i*448,2280,445,301),'p'+str(next(j for j,v in enumerate(groups) if pid in v[1].split()))))
  yield k,'图册/'+k,k+'  '+q['name'],ll
def pdf(seq,dest):
 cv=canvas.Canvas(str(base/(dest+'.working')),pageCompression=1)
 cv.setTitle('神子寝殿  /  宗座宫版   R01 · REV 04');cv.setAuthor('圆与莫比乌斯环')
 ids={p[0] for p in seq}
 from reportlab.pdfbase.ttfonts import TTFont
 pdfmetrics.registerFont(TTFont('R01Cn','C:/Windows/Fonts/msyh.ttc',subfontIndex=0))
 for no,(key,file,title,links) in enumerate(seq):
  im=Image.open(base/(file+'.png')).convert('RGB');w,h=im.size;s=840/w;ft=36
  cv.setPageSize((840,h*s+ft))
  cv.bookmarkPage(key);cv.addOutlineEntry(title,key,level=0,closed=False)
  b=io.BytesIO();im.save(b,format='JPEG',quality=89,subsampling=0,optimize=True);b.seek(0)
  cv.drawImage(ImageReader(b),0,ft,840,h*s)
  def jump(box,target):
   if target.startswith('https://'):cv.linkURL(target,box,relative=0,thickness=0)
   elif target in ids:cv.linkAbsolute('',target,box,thickness=0)
  for (x,y,X,Y),tg in links:jump((x*s,(h-y-Y)*s+ft,(x+X)*s,(h-y)*s+ft),tg)
  cv.setFillColorRGB(.129,.20,.29);cv.rect(0,0,840,ft,fill=1,stroke=0)
  cv.setFillColorRGB(.97,.93,.76);cv.setFont('R01Cn',11)
  for j,(tg,label) in enumerate([('start','目录'),('wall','立面'),('hand','近看'),('overview','纹样'),('wardrobe','衣柜'),('F','家具'),('D','软装'),('S','银器'),('L','灯炉'),('P','书具'),('B','花果')]):
   if tg in ids:
    cv.drawString(23+55*j,13,label);jump((13+55*j,1,67+55*j,34),tg)
  cv.setFont('Helvetica',10);cv.drawRightString(811,13,'R01     /    REV 04          %03d     /     %03d'%(no+1,len(seq)))
  cv.showPage()
 cv.save();os.replace(base/(dest+'.working'),base/dest)
if __name__=='__main__':
 assert len(assets)==89 and len(pat)==18
 for k,q in assets.items():
  assert q['patterns']==plans[k][0] and q['placement']==plans[k][1] and q['code']==k
  for a in q['ref']+q['patternSources']:assert meta(a)['isPublicDomain'] and (base/'馆藏'/(a+'.jpg')).exists()
 for f in out.glob('*.svg'):ET.parse(f)
 guide.draw(sys.modules[__name__]);arrange.draw(sys.modules[__name__]);hero();cabinet();spreads()
 for g in cats:index(g)
 pp=list(pages())
 print('pages',len(pp),flush=True)
 pdf(pp[:next(i for i,v in enumerate(pp) if v[0]=='F')],'宗座宫版_纹样与工艺.pdf')
 pdf(pp,'宗座宫版_全套设计图册.pdf')
