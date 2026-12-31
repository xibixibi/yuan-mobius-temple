"""R01 metalwork. Dimensions on the shop drawing are in mm. +Y is up, -Z the reader.
The socket is seated on the existing 13.359 stone tread. The lamp lifts at the
beaded saucer; no second casting or overlapping collar at the joint."""
from math import sin,cos,pi,tau
import ast,json
import numpy as np
from scipy.spatial.transform import Rotation
from models import base,out,norm,write_mesh
from shell import pieces,face,box,write
from atelier import rail,frame,patch,sheet
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter

B='VotiveBronze'; G='Burnished'; E='MidnightGlaze'; W='ArtWoodWalnut'; D='umber'

def transform(k,shift=(0,0,0),ang=0,axis='y'):
    r=Rotation.from_euler(axis,ang,degrees=True)
    for j in range(k,len(pieces)):
        m,p,n,uv,f=pieces[j]
        pieces[j]=(m,r.apply(p)+np.asarray(shift)*.001,r.apply(n),uv,f)

def disk(m,ring,sg):
    p=ring[:-1]
    v=np.vstack((p.mean(0),p))
    n=np.tile([0,sg,0],(len(v),1))
    idx=np.arange(1,len(v))
    f=np.stack([0*idx,idx,np.roll(idx,-1)],1)
    if sg<0:f=f[:,::-1]
    pieces.append((m,v,n,v[:,::2],f))

def lathe(stock,path,N=96,lobes=0,caps=True):
    """Each pair of consecutive stations shares its edge, including changes
    of alloy. Turn the rolled mouldings and chase the flutes along the curve."""
    a=np.linspace(0,tau,N+1)
    p=[]
    u=[0]
    for row in path:
        y,r=row[:2]
        c=row[2] if len(row)>2 and not isinstance(row[2],str) else 0
        lobe=(.5+.5*np.cos(lobes*a))**1.75
        radius=(r-c*lobe)*.001
        ring=np.array([radius*np.sin(a),a*0+y*.001,radius*np.cos(a)]).T
        if p:u.append(u[-1]+np.mean(np.linalg.norm(p[-1]-ring,axis=1)))
        p.append(ring)
    p=np.array(p)
    normal=norm(np.cross(np.roll(p,-1,axis=1)-np.roll(p,1,axis=1),np.gradient(p,axis=0)))
    seam=norm(normal[:,0]+normal[:,-1]);normal[:,0]=seam;normal[:,-1]=seam
    # Preserve hard shoulders. Sample each exposed tooling face only once.
    for j in range(len(path)-1):
        m=path[j][-1] if isinstance(path[j][-1],str) else stock
        q=p[j:j+2];nn=normal[j:j+2].copy()
        across=np.roll(q,-1,axis=1)-np.roll(q,1,axis=1)
        sn=norm(np.cross(across,q[1]-q[0]))
        nn=np.where(np.sum(nn*sn,-1,keepdims=True)<.84,sn,nn)
        x=np.arange(N)
        f=np.vstack([np.stack([x,x+1,x+N+1],1),np.stack([x+1,x+N+2,x+N+1],1)])
        uv=np.stack(np.meshgrid(a*max(path[j][1],18)*.001,u[j:j+2]),-1)
        pieces.append((m,q.reshape(-1,3),nn.reshape(-1,3),uv.reshape(-1,2),f))
    if caps:
        disk(stock,p[0],-1);disk(stock,p[-1],1)

def pivot(x,y,z,angle=0):
    k=len(pieces)
    lathe(B,[(-9,12),(-6,14),(-4,14,G),(-2,11),(7,10),(9,12,G),(11,12,G),(12,11),(13,8),(15,6),(16,3)],48)
    transform(k,(0,0,0),-90,'x');transform(k,(x,y,z),angle)

def bail():
    # The wide, hollow-ground band hinges on shouldered pins on the side ears.
    a=np.linspace(-pi/2,pi/2,113)
    r=133+3*np.cos(4*a)
    path=np.stack([r*np.sin(a),1168+159*np.cos(a),a*0-6],1)
    d=norm(np.gradient(path,axis=0));side=np.stack([-d[:,1],d[:,0],0*a],1)
    width=(1+.5*np.cos(a)**12+.65*np.sin(a)**28)
    profile=[(-5,-3,B),(-4.3,-4,G),(-3.2,-4,G),(-2.1,-3.25,B),(0,-4.25,B),(2.1,-3.25,G),(3.2,-4,G),(4.3,-4,B),(5,-3,B),(5,2.4,B),(4,3.5,B),(-4,3.5,B),(-5,2.4,B),(-5,-3,B)]
    def edge(i):return path+side*(profile[i][0]*width[:,None])+[0,0,profile[i][1]]
    for i,row in enumerate(profile[:-1]):
        patch(row[2],np.stack([edge(i),edge(i+1)],1)*.001,-1)
    for s in (-1,1):pivot(s*136,1168,-7)
    # Grip in a darker alloy, terminating in a rolled ferrule each side.
    for s in [-1,1]:
        k=len(pieces)
        lathe(G,[(-7,12),(-4,13),(0,12),(3,12),(6,10)],40)
        transform(k,(s*44,1317,-6),-90-s*19,'z')

def lamp():
    lathe(B,[(-1,159),(0,163),(1.6,169),(4,172),(9,172),(11,170),(14,168),(15,164),(18,161),(22,161),(26,164),(31,163),(33,158,G),(36,155,G),(38,151),(42,150),(46,147,1),(54,135,4),(64,117,7),(79,97,8),(98,80,7),(115,70,5),(129,67,1),(132,67),(136,71,G),(139,72,G),(142,70),(145,65),(151,64),(157,57),(160,53),(165,52,E),(176,52,E),(179,56,G),(182,57,G),(186,56),(190,51),(196,49),(204,49,2),(244,44,3),(318,39,3.8),(374,39,3.8),(414,43,3),(442,48,1),(448,51),(451,55,G),(455,56,G),(459,53),(462,52,E),(475,52,E),(479,57,G),(481,58,G),(485,56),(490,54),(501,57,2),(517,70,5),(531,89,6),(547,119,5),(557,142,3),(562,150),(565,153),(568,153),(571,154),(574,152),(577,145),(579,141),(580,132),(580,102),(577,100),(575,98)],144,12)
    lathe(B,[(574,94),(575,96),(576,98),(580,98),(582,105,G),(585,107,G),(588,105),(592,94),(599,71),(607,57),(619,52),(632,55),(647,70,1),(662,96,3),(681,123,6),(703,140,5),(725,149,2),(734,150),(736,154,G),(740,156,G),(744,156),(747,152),(751,151,'Cloisonne'),(761,151,E),(764,155,G),(767,155,G),(770,151),(773,142),(773,131),(769,126),(769,112),(770,111),(771,105),(764,97),(745,89),(742,87)],144,12,False)
    # Oil well and cotton wick. Front of the cage stays open to the eye.
    lathe('oil',[(738,92),(745,90)],96)
    lathe(G,[(743,32),(751,31),(755,29),(757,22),(763,18),(785,12),(790,14),(792,14),(794,11)],64)
    lathe('ink',[(794,6),(804,5.8),(811,4),(814,3)],32)
    for j in range(6):
        k=len(pieces)
        lathe(B,[(771,11),(773,13,G),(777,13,G),(781,10),(786,10),(796,7),(801,6),(851,5),(964,5),(1010,6),(1021,8),(1027,11,G),(1030,11,G),(1032,11)],32)
        transform(k,(0,0,140));transform(k,ang=60*j+30)
    # Spun rain cap with an open vent gallery, solid underside, knopped cowl.
    lathe(B,[(1030,132),(1031,163),(1033,169,G),(1036,171,G),(1040,170,G),(1042,165),(1045,163),(1047,157,'Cloisonne'),(1057,156,E),(1059,155,G),(1061,154,G),(1064,149),(1077,138,1),(1096,118,3),(1113,89,5),(1124,68,4),(1138,51,1),(1144,50),(1147,53,G),(1151,53,G),(1153,49),(1153,43),(1143,43),(1131,49),(1111,81),(1092,111),(1072,133),(1057,143),(1036,130),(1034,130),(1030,132)],144,12,False)
    for j in range(12):
        k=len(pieces)
        lathe(B,[(1153,6),(1158,6),(1171,4),(1183,6)],16)
        transform(k,(0,0,46));transform(k,ang=j*30)
    lathe(B,[(1182,56),(1184,60,G),(1187,60,G),(1190,58),(1201,45),(1211,23),(1216,18,G),(1219,19),(1221,14),(1227,12),(1234,16,2),(1242,16,2),(1251,10),(1258,3)],84,6)
    for s in [-1,1]:
        k=len(pieces)
        lathe(B,[(1070,12),(1076,15,G),(1080,15,G),(1086,12),(1110,8),(1146,7),(1157,11),(1167,12),(1176,9),(1179,4)],36)
        transform(k,(s*136,0,2))
    bail()
    write('Votive')
    lathe('Windshield',[(769,124),(773,127),(811,130),(880,131),(978,129),(1026,127),(1035,127)],96,0,False)
    write('VotiveGlass')
    # Local 3-D volume. Origin is the burnt end of the wick.
    box('LivingLight',0,.083,0,.145,.19,.145)
    write('LivingWick')

def rubric():
    # A fluted baluster carrying a reading desk between twin scroll brackets.
    rail(W,0,0,[(0,.521,.378),(.012,.54,.4),(.037,.54,.4,G),(.043,.526,.385),(.053,.50,.36),(.088,.437,.3),(.104,.435,.296),(.113,.417,.281)],.024)
    lathe(B,[(113,132),(117,136,G),(123,136),(128,129),(135,127),(147,110),(177,85,4),(188,84,1),(192,85,G),(197,84),(203,78),(206,73,E),(216,73,G),(218,74),(226,71),(239,65,2),(305,55,6),(438,50,6),(535,52,5),(569,63,3),(577,69),(585,73,G),(590,73),(595,70,E),(613,70,G),(618,73),(627,74),(644,94,3),(667,116,4),(674,119),(684,123),(689,128,G),(694,129),(699,130)],120,12)
    for s in [-1,1]:
        t=np.linspace(0,1,53)
        xy=np.stack([s*(.051+.224*t),.533+.186*np.sin(t*pi*.49),t*0-.033],1)
        n=norm(np.gradient(xy,axis=0))
        side=np.stack([-n[:,1],n[:,0],0*t],1)
        path=[(-16,-19),(-12,-23),(-10,-23),(-7,-19),(-2,-22),(2,-22),(7,-19),(10,-23),(12,-23),(16,-19),(16,16),(13,21),(-13,21),(-16,16),(-16,-19)]
        def edge(i):
            a,b=path[i]
            return xy+.001*(side*a*(1+.76*t[:,None]**9)+[0,0,b])
        for i in range(len(path)-1):
            patch(G if i in (1,7) else B,np.stack([edge(i),edge(i+1)],1),-1)
    rail(W,0,-.035,[(.695,.595,.18),(.704,.622,.186,G),(.713,.622,.186),(.724,.666,.207),(.758,.684,.216),(.765,.737,.218,G),(.771,.751,.225),(.783,.765,.228),(.796,.764,.224)],.009)
    k=len(pieces)
    rail(W,0,0,[(-.523,.745,.073),(-.512,.767,.085),(.505,.767,.085),(.516,.75,.080)],.006,True)
    sheet('RiteField',0,0,.652,.915,-.044)
    frame(0,0,.652,.915,-.044,1.18,main=B,edge=G)
    frame(0,0,.707,.97,-.043,1.09,main=W,edge=B)
    for x in (-351,351):
        for y in (-474,474):pivot(x,y,-50)
    transform(k,(0,1289,1),9,'x')
    rail(W,0,.080,[(1.786,.755,.123),(1.805,.761,.129,G),(1.812,.773,.136),(1.826,.795,.151),(1.84,.796,.154),(1.845,.783,.146)],.011)
    for s in [-1,0,1]:
        k=len(pieces)
        offset=27 if s==0 else 0
        lathe(B,[(0,49),(4,51,G),(9,48),(13,37),(21,27),(30+offset,19),(36+offset,28),(43+offset,50,G),(47+offset,53),(51+offset,53),(52+offset,47),(49+offset,36),(54+offset,28),(63+offset,27)],56)
        h=(113,137,120)[s+1]+offset
        lathe('RiteWax',[(63+offset,21),(h-5,21),(h,20),(h+1,15),(h-3,12),(h-5,9)],44)
        lathe('ink',[(h-6,2),(h+7,1.5)],12)
        transform(k,(s*211,1845,79))
    write('Rubric')

def panel():
    # Fire in a glory. Ribbons and lanceolate leaves engraved in a chased
    # bronze field. The two ruled reserves are intentionally free of writing.
    z=3;dim=(1080*z,1516*z)
    im=Image.new('RGB',dim,'#272529')
    cut=Image.new('L',dim,90)
    I=ImageDraw.Draw(im);H=ImageDraw.Draw(cut)
    gold='#daa65c';glint='#ffde95';shadow='#83532c';lapis='#182e43';red='#63271f'
    def draw(kind,pts,c,h,w=0):
        pts=[(int(x*z),int(y*z)) for x,y in pts]
        for dr,col in [(I,c),(H,h)]:
            if kind=='l':dr.line(pts,col,max(1,int(w*z)),joint='curve')
            elif kind=='e':dr.ellipse(pts,col)
            elif kind=='p':dr.polygon(pts,col)
            else:dr.rounded_rectangle(pts,int(w*z),col)
    def roundel(x,y,r,c,h):draw('e',[(x-r,y-r),(x+r,y+r)],c,h)
    for b,c,h in [(5,gold,155),(12,shadow,116),(21,glint,165),(24,lapis,98),(54,gold,155),(58,shadow,105),(68,gold,164),(76,lapis,101)]:
        draw('r',[(b,b),(1080-b,1516-b)],c,h,24)
    for s in (-1,1):
        for y0 in (192,1397):
            line=[(540+s*x,y0+19*sin(x*.048)) for x in range(9,455)]
            draw('l',line,gold,160,4)
        for j in range(37):
            x=540+s*(502+9*sin(j*.52));y=88+37*j
            roundel(x,y,5,gold,163)
    for y in [556,940]:
        for b,c,h in [(0,shadow,85),(7,gold,156),(14,red,100),(23,gold,155),(26,'#593625',93),(31,'#815738',110),(41,'#352421',83)]:
            x=118+b
            pts=[(x,y+b+37),(x+37,y+b),(1043-x,y+b),(1080-x,y+b+37),(1080-x,y+309-b),(1043-x,y+346-b),(x+37,y+346-b),(x,y+309-b)]
            draw('p',pts,c,h)
        for side in [-1,1]:
            for sy in [-1,1]:
                x=540+side*351;cy=y+173+sy*103
                roundel(x,cy,13,shadow,96);roundel(x,cy,9,gold,172)
    # Hand-routed acanthus to either side of the seal.
    def leaf(a,b,spread,paint):
        a=np.array(a);b=np.array(b);t=np.linspace(0,1,41)[:,None]
        d=(b-a)/np.linalg.norm(b-a);n=np.array([-d[1],d[0]])
        mid=a+(b-a)*t+n*spread*.57*np.sin(t*pi)
        off=n*spread*np.sin(t*pi)**.87*(.65+.56*t)
        draw('p',np.vstack([mid+off,(mid-off)[::-1]]),paint,182)
        draw('p',np.vstack([mid,(mid-off)[::-1]]),shadow,140)
        draw('l',mid[:-4],glint,194,2.5)
    for s in (-1,1):
        t=np.linspace(0,1,177)
        stem=np.stack([540+s*(74+336*t),458-157*t+30*np.sin(t*tau)],1)
        draw('l',stem,gold,169,8)
        for j in range(6):
            x,y=stem[13+j*26]
            if j>1:leaf([x,y],[x+s*(20+j*3),y-94+6*j],s*(14+j),gold)
            leaf([x,y],[x+s*(59+j*5),y+49-j*4],-s*16,gold)
        for j in range(33):
            x,y=stem[-1];a=j*.197;r=50-j*1.28
            roundel(x+s*r*sin(a),y-50+r*cos(a),4,gold,162)
    for r,c,h in [(193,shadow,118),(189,gold,170),(178,red,113),(158,gold,156),(152,shadow,98),(145,glint,173),(140,lapis,99)]:roundel(540,313,r,c,h)
    for i in range(48):
        t=i*tau/48;roundel(540+168*cos(t),313+168*sin(t),5 if i%3==0 else 3,gold,166)
    for dx,top,bow,wide in [(-81,248,-24,21),(90,268,21,22),(15,187,34,39)]:
        t=np.linspace(0,1,79)
        x=540+dx*t+bow*np.sin(2*pi*t);y=431+(top-431)*t
        a=wide*np.sin(t*pi)**1.22*(1.46-t)
        draw('p',list(zip(x-a,y))+list(zip((x+a)[::-1],y[::-1])),gold,185)
        draw('p',list(zip(x,y))+list(zip((x+a)[::-1],y[::-1])),glint,202)
    for y in [919,1396]:
        t=np.linspace(0,tau,241);draw('l',list(zip(540+57*np.sin(t),y+12*np.sin(2*t))),gold,168,5)
    # Separate approved monochrome stencil per original public clause.
    spec=base/'寝殿设计_R01_宗座宫版/铭文'
    data=base/'神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件/Blender脚本/src/level_data.py'
    rules=next(a.value for a in ast.parse(data.read_text('utf-8-sig')).body if isinstance(a,ast.Assign) and getattr(a.targets[0],'id','')=='RULES')
    text=ast.literal_eval(next(v.value for v in rules.keywords if v.arg=='R01'))
    assert len(text)==3
    # rule_sign(..., dark=0) omits the final, hidden clause.
    content={'id':'R01','title':'仪轨','lines':list(text[:-1]),'slots':[]}
    for j in range(2):
        key=f'R01-{j+1:02}';src=spec/(key+'.png')
        slot=(200,615+384*j,680,228)
        content['slots'].append(dict(id=key,area=slot,ready=src.exists()))
        if src.exists():
            stencil=Image.open(src)
            if stencil.mode!='L' or stencil.size!=(2040,684):raise ValueError(src)
            rect=(slot[0]*3,slot[1]*3)
            im.paste(gold,(*rect,rect[0]+2040,rect[1]+684),stencil)
            cut.paste(179,(*rect,rect[0]+2040,rect[1]+684),stencil)
    (out/'R01Rubric.json').write_text(json.dumps(content,ensure_ascii=False,indent=2),'utf-8')
    size=(1536,2156)
    from scipy.ndimage import zoom
    rng=np.random.default_rng(752)
    def fleck(n):
        return zoom(rng.normal(size=(n,n)).astype('f'),(size[1]/n,size[0]/n),order=1)
    g=fleck(64)*.036+fleck(378)*.035+fleck(1500)*.033
    a=np.asarray(im.resize(size,Image.Resampling.LANCZOS))*(1+g[:,:,None])
    Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/'RiteField.png')
    h=np.asarray(cut.resize(size),dtype='f')/255
    dy,dx=np.gradient(gaussian_filter(h,1.3)+g*.35)
    n=norm(np.stack([-dx*10,dy*10,np.ones_like(dx)],-1))
    Image.fromarray(np.clip(127.5*(1+n),0,255).astype('uint8')).save(out/'RiteCut.png')

if __name__=='__main__':
    lamp()
    rubric()
    panel()
