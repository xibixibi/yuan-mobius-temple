"""D05. A chased bronze holdback and the eye of the braid.
XYZ in metres, F01 frame. The old two placement pivots have the same
15 mm eccentricity. Correct it *inside* the new casting on both posts.
"""
from math import pi,tau
import numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
from spindle import STOCK
from models import norm,write_mesh
from bedvelvet import _grid,_path


def build():
    pieces=[]
    # Oval double-lobed saddle. Its rear conforms to the turned timber.
    # The lip beds 0.65 mm into the wood. A raised boss receives the tang.
    theta=np.linspace(0,tau,65)
    stock=np.array(STOCK,dtype=float)*.001
    def radius(y):return np.interp(y+1.116,stock[:,0],stock[:,1])
    def ring(r,depth,fit=0):
        x=.029*r*np.cos(theta)*(1+.155*np.cos(theta*4))
        y=.021+.038*r*np.sin(theta)
        z=(.151-np.sqrt(radius(y)**2-x*x))*fit+(1-fit)*depth
        return np.stack([x-.015,y,z],1)
    rows=[ring(.99,.0,1)-[0,0,.00065]]
    # Cast bevel, rubbed rim, dark line, a burnished shoulder and undercut.
    for r,z in [(1,.064),(.993,.062),(.957,.060),(.917,.0593),(.88,.0602),
                (.846,.0611),(.79,.0605),(.74,.0595),(.56,.053),(.55,.051),
                (.51,.049),(.48,.0492),(.445,.05),(.35,.0502),(.01,.0502)]:
        rows.append(ring(r,z))
    _grid(pieces,rows,np.array(['bronze','bronze','brass','brass','bronze','iron','bronze',
            'bronze','bronze','bronze','brass','brass','bronze','bronze','bronze'])[:,None],flip=True,loop=True)
    # Pair of peened studs, vertically aligned so they enter the post.
    for sign in (-1,1):
        rows=[]
        for r,z in [(.0031,.061),(.0034,.059),(.0031,.058),(.0023,.057),(.0011,.0566),(.0001,.0565)]:
            rows.append(np.stack([-.015+r*np.cos(theta),.021+sign*.0255+r*np.sin(theta),np.full_like(theta,z)],1))
        _grid(pieces,rows,'brass',flip=True,loop=True)

    # Bent leaf with a stout root, a flattened bearing and a recurved bud.
    # Sections are half-width and half-height, not wire radius.
    stations=np.array([
        [56,21,10,12],[48,21,11,13],[42,21,10,12],[34,20,8.2,10],
        [21,17,7.4,8.9],[4,13,7.1,8.4],[-12,11,7.2,7.3],[-25,11,7.8,7.1],
        [-36,14,8,7],[-45,21,7.6,6.7],[-49,30,6.6,6.2],
        [-49,41,5.1,5.8],[-47,49,5.6,6.2],[-42,56,8.3,7.1],
        [-35,59,9.6,7.4],[-29,58,7.1,5.9],[-25,55,4.7,3.8],
        [-23,52,2.5,1.9],[-22.45,50,.25,.21]
    ],float)*.001
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(stations[:,:2],axis=0),axis=1))]
    path=CubicSpline(s,stations[:,:2],bc_type='natural')
    arc=np.linspace(0,s[-1],83)
    z,y=path(arc).T
    tz,ty=norm(path(arc,1)).T
    rx,ry=PchipInterpolator(s,stations[:,2:])(arc).T
    t=np.linspace(0,tau,49)[None,:]
    # Shallow, worked central arris with a pair of recessed flutes.
    # The forged cheeks carry a split acanthus lance. Two scalloped
    # polished ridges grow out of the shoulder and taper below the eye.
    leaf=np.clip((arc[:,None]-.007)/.061,0,1)
    bell=np.sin(pi*leaf)**.85
    shoulder=bell*(1.+.14*np.cos(leaf*6*pi))
    # Curve the inlay rails in parameter space. Keeping one material strip
    # per vein prevents a staircase along the burnished silhouette.
    boost=np.sin(2*t)*np.exp(-.85*np.sin(t)**2)
    t=t+boost*(.39*bell-.217)
    a=np.cos(t)
    b=np.sin(t)*(1+.095*np.exp(-(a/.162)**2)-.090*np.exp(-((abs(a)-.445)/.205)**2))
    rib=1.12*np.exp(-(b/.106)**2)-.42*np.exp(-((abs(b)-.235)/.102)**2)
    rx=rx*(.74+.23*np.clip(arc/.030,0,1))
    x=-.015+rx[:,None]*a*(1.+.27*shoulder*rib)
    ry=ry*(1.+.69*shoulder[:,0])
    q=np.stack([x,y[:,None]-(tz*ry)[:,None]*b,z[:,None]+(ty*ry)[:,None]*b],2)
    m=np.full((len(arc)-1,q.shape[1]-1),'bronze',dtype='<U6')
    m[:,[11,12,35,36]]='brass'
    for j in np.flatnonzero((arc[1:]>.010)&(arc[1:]<.063)):
        m[j,[0,23,24,47]]='brass'
        k=3
        m[j,[k,23-k,24+k,47-k]]='brass'
    m[5:7]='brass'
    m[-17:-15]='brass'
    m[-4:]='brass'
    _grid(pieces,q,m,flip=True,loop=True)
    # Close the end of the rolled lip.
    p=q[-1,:-1]
    i=np.arange(1,len(p)-1)
    tri=np.column_stack([0*i,i+1,i])
    n=np.repeat([[0,ty[-1],tz[-1]]],len(p),axis=0)
    pieces.append(('brass',p,n,p[:,::2]*3,tri))
    write_mesh('D05',pieces)


def eye(parts):
    # The loop straddles the low seat of the hook. The second leg returns
    # below the forged leaf rather than crossing through it. Mirrored in F01.
    _path(parts,[(.931,1.182,1.451),(.961,1.181,1.477),
                 (1.008,1.164,1.504),(1.044,1.145,1.513),
                 (1.061,1.1388,1.514),(1.072,1.136,1.514),
                 (1.077,1.127,1.514),(1.072,1.117,1.514),
                 (1.057,1.113,1.514),(1.027,1.117,1.508),
                 (.976,1.139,1.483),(.934,1.156,1.451)],.0048,'wine')
