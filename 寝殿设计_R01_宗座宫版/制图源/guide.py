"""Editorial sequence, concept crops and layout of the six ensembles."""
from PIL import Image,ImageOps
from pathlib import Path
ref0='https://www.museivaticani.va/content/museivaticani/en/collezioni/musei/'
sources=[
 ('壁画分层','梵蒂冈博物馆  ·  尼各老五世小堂','拱肋收住画面，墙面故事随层次展开。',ref0+'cappella-niccolina.html'),
 ('拱下叙事','梵蒂冈博物馆  ·  博尔贾寓所圣人厅','人物退到拱下，风景与树木贯穿背景。',ref0+'appartamento-borgia/sala-dei-santi/sala-dei-santi.html'),
 ('错视木镶嵌','大都会艺术博物馆  ·  古比奥公爵书斋','异色木片拼出格扇、书册与器物的纵深。','https://www.metmuseum.org/art/collection/search/198556')]
sets=[
 ('寝床与更衣',[
 ('床尾的石榴与回廊',(569,283,949,665),'F01 F02 D01 D10 F03 F20','直裁帷檐上方露出一幅白焰。石榴纹垂到床脚，与坐箱的柱廊上下相接。','柱脚、绦边与床侧柜都用低明度的暖色，衬出枕口的原色细麻。'),
 ('四扇门与一面小镜',(50,249,387,831),'F04 F06 F21 F12 D04 F18','四扇柜门轮换菱格和错视器物，底排的城景与坐箱相应。','圆镜内缘留细金圈，铜叶只围镜框。更衣架为备选，随礼服另挂。')]),
 ('盥洗与起居',[
 ('石台上的晨间用具',(379,406,581,651),'F05 S01 S02 S03 B04 D11','低盆接住高壶的反光，银瓶插三花两苞。巾端一行靛蓝水禽垂过白石边。','台面不切水槽。只在壶肩和盆底刻细纹，银腹留完整的光。'),
 ('石蓝长凳与山谷挂毯',(936,337,1239,675),'D02 F13 D08 F10 S12 B08','横毯把拱下的远山接到视线高度。靠枕上一对长尾鸟，离近才读得出羽色。','石蓝垫连续铺过弧形箱座。八角几的城景藏在围牙，顶面留给果盘。')]),
 ('壁炉与授课',[
 ('灰白石上的白焰',(1205,177,1544,660),'L12 L15 L10 L11 F08 P13','白焰在烟罩上浅刻，借侧光显形。炉膛内的折叶和双卷随火光浮现。','两侧书柜成对。放射圆章只嵌在下门，书格上缘留一道细羽边。'),
 ('一张案，两把椅',(1137,546,1526,941),'F09 F16 F17 P05 P02 P04','两人同侧朝炉火坐。神子椅背高而透，神父的交叉折椅以弯肋承重。','折椅背板与薄垫为选配。经书页边留石蓝白蔓，案心只见木纹。')])]
def crop(im,src,rect,x,y,w,h):
 area=src.crop(rect) if rect else src
 im.paste(ImageOps.fit(area,(w,h),method=Image.Resampling.LANCZOS),(x,y))
def draw(b):
 t=b.t
 with Image.open(b.base/'00_宗座宫版全景.png') as src:
  b.start('神子寝殿    /    宗座宫版','圆与莫比乌斯环      ·      第四版室内布局      /      家具、织物与日用器物','R01      /      REV 04',1956)
  crop(b.im,src,None,70,246,2420,1362)
  t(70,1685,'从全景看六组陈设',46,b.ink,1)
  t(2484,1689,'上图为选定的概念全景     /     本册展开单品设计与装配关系',29,b.mut,0,1510,'rm')
  b.bar(1751)
  for j,entry in enumerate(['色彩与取法','寝床与更衣','盥洗与起居','壁炉与授课','纹样与出处']):
   x=70+j*490;t(x,1826,'0'+str(j+1),31,b.rus,1);t(x+76,1826,entry,40,b.ink,1)
  t(70,1904,'89 个设计条目     /     18 款纹样     /     同一件的三视与拆解使用同一套尺寸。整件和配套部件分别列图。',26,b.mut)
  b.save('00_封面')
  b.start('石、木与织物的层次','本作取意十五世纪意大利宫室。白焰、弧形家具、无金柱头和单一天窗沿用寝殿设定。','01     /     色彩与取法',2040)
  crop(b.im,src,(22,0,1648,354),70,246,2420,525)
  for i,(h,a,z) in enumerate([('拱顶与柱头','叙事画放在高处，柱头留灰白石本色。','白焰靠侧光显形，轮廓不描金。'),('胡桃木与异色木镶','浅枫、梨木和乌木拼出深浅，手触处磨圆。','羽边停在横枋，柜面大图不跨门缝。'),('日用的颜色','茜红绒围住寝床，石蓝锦落在起居一侧。','银腹映光，旧铜压暗，金只留在细部。')]):
   x=73+815*i
   t(x,850,h,41,b.rus,1);t(x,918,a,30,b.ink,0,770);t(x,967,z,30,b.ink,0,775)
  pal=[('灰白石','e1d9c9'),('原色亚麻','f1e9d8'),('胡桃木','754932'),('浅枫','d6b181'),('旧茜红','86323d'),('石蓝','4e6580'),('锤银','bfc6cc'),('旧铜','856748')]
  for j,(label,color) in enumerate(pal):
   x=70+j*304;b.d.rectangle((x,1050,x+284,1204),fill='#'+color,outline=b.hair,width=1)
   t(x,1249,label,29,b.ink,1);t(x,1295,'#'+color.upper(),25,b.mut)
  b.bar(1363)
  t(70,1435,'从原件取什么',42,b.ink,1);t(2485,1439,'点击馆名查看馆方资料     /     取色为本作底色建议',25,b.mut,0,1360,'rm')
  for j,(h,a,z,url) in enumerate(sources):
   y=1550+145*j
   t(74,y,h,34,b.rus,1);t(548,y,a,34,b.ink,1,855);t(1458,y,z,32,b.mut,0,1006)
   b.bar(y+70)
  t(72,1960,'项目改编     /     原作的形制与工艺提供依据。具体纹样、色彩分配与神子的生活场景由本作重新设计。',27,b.mut)
  b.save('00_美术标准')
  for idx,(head,rows) in enumerate(sets):
   b.start(head,'左侧取自概念全景，右侧按组拆看。小图独立缩放，图中未露出的配套件也在右侧列出。',f'0{idx+2}     /     全景对照',2240)
   for i,(h,rect,codes,desc,detail) in enumerate(rows):
    y=250+977*i
    crop(b.im,src,rect,70,y,806,912)
    x=935;t(x,y+43,h,48,b.ink,1)
    t(2475,y+46,f'{idx*2+i+1:02d}   /   06',28,b.rus,1,201,'rm')
    t(x,y+120,desc,30,b.ink,0,1545);t(x,y+171,detail,29,b.mut,0,1545)
    for j,k in enumerate(codes.split()):
     u=x+523*(j%3);v=y+226+350*(j//3)
     b.d.rectangle((u,v,u+501,v+330),fill='#fffef9',outline=b.hair,width=2)
     b.asset(k,u+15,v+9,473,254)
     t(u+19,v+293,k,28,b.rus,1);t(u+95,v+293,b.assets[k]['name'],29,b.ink,1,396)
    if not i:b.bar(y+945)
   b.save(f'0{idx+3}_'+head)
def entries():
 yield 'start','00_封面','神子寝殿  /  宗座宫版',[((70+j*490,1765,472,113),key) for j,key in enumerate(['guide','a0','a1','a2','overview'])]
 yield 'guide','00_美术标准','色彩与取法',[((531,1491+j*145,1900,113),row[-1]) for j,row in enumerate(sources)]
 for idx,(head,rows) in enumerate(sets):
  ll=[]
  for i,(_,rect,codes,_,_) in enumerate(rows):
   for j,k in enumerate(codes.split()):ll.append(((935+523*(j%3),250+977*i+226+350*(j//3),501,330),k))
  yield 'a'+str(idx),f'0{idx+3}_'+head,'全景对照  /  '+head,ll
