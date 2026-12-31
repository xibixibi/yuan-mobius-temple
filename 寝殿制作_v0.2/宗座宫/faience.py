"""Carved crest, stone stringcourses and glazed relief for the reading hearth.
The flame and the hood are the original L12. Metres, Z into the wall.
"""
from carving import box,cord,leaf,pin,quad,write,pieces,pi,tau,sin,cos,np,norm,read
from math import sqrt
white,red,jade,blue='ArtBayAlabaster','ArtBayRosso','ArtBayVerde','MaiolicaBlu'

def hood(x,y,h):
    return [x,y,-.139+(y-2.304)*.329/2.196-h]

def disc(fn,m,x,y,r,depth,edge,back,n=48):
    # Raised circular profile built in the actual plane of the raking hood.
    def at(k,rad,h):
        t=k*tau/n
        return fn(x+rad*cos(t),y+rad*sin(t),h)
    for i in range(n):
        u=(i+.5)*tau/n
        for r1,h1,r2,h2 in [(r,back,r,depth-edge),(r,depth-edge,r-edge,depth)]:
            a=[at(i,r1,h1),at(i+1,r1,h1),at(i+1,r2,h2),at(i,r2,h2)]
            normal=norm(np.cross(np.subtract(a[3],a[0]),np.subtract(a[1],a[0])))
            if np.dot(normal,[cos(u),sin(u),-1])<0:normal=-normal
            quad(m,a,normal)
    from shell import face
    face(m,[at(i,r-edge,depth) for i in range(n)],norm(np.cross(np.subtract(at(3,r,depth),at(0,r,depth)),np.subtract(at(1,r,depth),at(0,r,depth)))),[(.5+.5*cos(i*tau/n),.5+.5*sin(i*tau/n)) for i in range(n)])

def arc(fn,x,y,r,h,m,w,half=False):
    cord(m,[fn(x+r*cos(t),y+r*sin(t),h) for t in np.linspace(0,pi if half else tau,36 if half else 72,endpoint=half)],w,not half)

def rosette(fn,x,y,k=1):
    # White ceramic petals on a blue ground. Carved leaves alternate with berries.
    for m,r,h,bevel,b in [('stone',.341,.047,.016,-.006),(jade,.305,.055,.008,.042),(blue,.242,.067,.008,.051)]:
        disc(fn,m,x,y,r*k,h*k,bevel*k,b*k)
    for r,h,m,w in [(.318,.048,'limestone',.01),(.25,.059,white,.008),(.206,.068,blue,.009)]:
        arc(fn,x,y,r*k,h*k,m,w*k)
    for i in range(12):
        t=i*tau/12
        def local(u,v,h):
            return fn(x+k*(u*cos(t)-v*sin(t)),y+k*(u*sin(t)+v*cos(t)),k*(.065+h))
        leaf(local,.016,0,.181,0,.038,white,'limestone',.009,2)
        for sign in [-1,1]:
            a=t+sign*.074
            q=lambda r,b:fn(x+r*k*cos(a),y+r*k*sin(a),b*k)
            pin('stone',q(.279,.05),q(.279,.077),.014*k,8,.007*k)
    for r,h,m in [(.054,.10,'limestone'),(.038,.115,red),(.019,.126,white)]:
        pin(m,fn(x,y,.067*k),fn(x,y,h*k),r*k,20,.76*r*k)

def fireplace():
    rosette(hood,0,3.992,1.015)
    for s in [-1,1]:
        # Inlaid ribbon between existing limestone mouldings.
        def edge(y,d,h):return hood(s*(1.137-.407*(y-2.304)/2.196-d),y,h)
        quad(jade,[edge(y,d,.0028) for y,d in [(2.323,.1),(2.323,.137),(4.488,.137),(4.488,.1)]],norm(np.array([0,.15,-1])))
        for j in range(10):
            y=2.48+j*.207
            quad(white,[edge(y+t,.117+z,.0038) for t,z in [(-.041,0),(0,-.015),(.041,0),(0,.015)]],norm(np.array([0,.15,-1])))
        for a in [0,.042]:
            def arm(t):
                return hood(s*(.308+.191*t+.072*sin(t*pi)),3.871+.493*t-.12*sin(t*pi)+a,.002)
            cord('limestone' if a else 'stone',[arm(t) for t in np.linspace(0,1,28)],.009 if a else .016)
        for j in range(5):
            y=3.856+.105*j
            x=.396+.117*j/5
            leaf(hood,x*s,y,.15*s,.073,.034,white,'stone',s*.024)
        # Shouldered stone corbels under the horizontal frieze.
        x=s*.974
        for m,y,z,w,h,d in [(jade,1.775,-.158,.284,.254,.044),('stone',1.787,-.186,.246,.219,.032),(red,1.789,-.203,.185,.168,.016)]:
            box(m,x,y,z,w,h,d)
        pin(white,(x,1.79,-.207),(x,1.79,-.249),.071,8,.059)
        pin(jade,(x,1.79,-.246),(x,1.79,-.257),.038,12,.028)
        for j in range(5):
            box(jade,x+(j-2)*.057,.952,-.102,.021,.951,.031)
    for m,y,z,w,h,d in [(jade,2.259,-.255,2.512,.041,.015),('limestone',2.219,-.252,2.546,.009,.015),
                        (red,2.19,-.224,2.438,.023,.015),(jade,4.752,.064,1.674,.037,.014)]:
        box(m,0,y,z,w,h,d)
    # Small alternate lozenges make the shelf thickness legible.
    for j in range(-12,13):
        x=j*.1
        quad(white,[(x+t,2.259+v,-.2635) for t,v in [(-.028,0),(0,.014),(.028,0),(0,-.014)]],[0,0,-1])
    write('HearthRelief')

def triptych():
    # Natural walnut tabernacle frame for the original folding panel.
    def wall(x,y,h):return [x,y,.024-h]
    box('ArtWoodWalnut',0,.230,.206,1.182,.82,.356)
    box('ArtWoodWalnut',0,.234,.041,1.043,.736,.033)
    for m,r,h in [('ArtWoodWalnut',.541,.0),('umber',.491,.006)]:
        angles=np.linspace(0,pi,49)
        from shell import face
        for z,n in [(.024-h,[0,0,-1]),(.39-h,[0,0,1])]:
            face(m,[(r*cos(t),.621+r*sin(t),z) for t in angles],n,[(cos(t),sin(t)) for t in angles])
        for a,b in zip(angles,angles[1:]):
            quad(m,[(r*cos(t),.621+r*sin(t),z) for t,z in [(a,.024-h),(a,.39-h),(b,.39-h),(b,.024-h)]],(cos((a+b)/2),sin((a+b)/2),0))
    for r,m,w in [(.54,'umber',.025),(.50,'pear',.012),(.438,'walnut',.026),(.378,'pear',.006)]:
        arc(wall,0,.621,r,.009,m,w,True)
    rosette(wall,0,.836,.519)
    for side in [-1,1]:
        x=.478*side
        box('walnut',x,.207,-.002,.15,.726,.071)
        for j in range(-1,2):
            pin('ArtWoodWalnut',(x+.043*j,-.104,-.036),(x+.043*j,.534,-.036),.018,10)
        for y in [-.129,.548]:
            box('umber',x,y,-.006,.18,.058,.108)
            box('pear',x,y,-.061,.162,.009,.009)
    for m,y,z,w,h,d in [('walnut',.592,.15,1.262,.068,.45),('umber',.632,.168,1.325,.035,.55),
                        ('walnut',-.166,.149,1.246,.058,.488),('umber',-.21,.143,1.341,.052,.558),
                        ('walnut',-.038,-.014,.748,.052,.154),('pear',-.062,-.019,.775,.009,.165)]:
        box(m,0,y,z,w,h,d)
    write('TriptychFrame')

if __name__=='__main__':
    fireplace()
    triptych()
