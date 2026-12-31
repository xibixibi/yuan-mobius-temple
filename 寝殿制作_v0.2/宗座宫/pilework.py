"""Tailor the R01 pile at the existing graphic seams. Metres, Y up."""
import numpy as np
from math import tau
from bedvelvet import _grid
from rug import road, marble, field


def field_panels(pieces):
    # Match the annular stone walk and the two approaching runners to rug.py.
    # Lower only the marble between the two raised wool edges. All furniture
    # and the traffic lanes keep the original +24 mm reference surface.
    a=np.linspace(0,tau,385)
    x,z=np.sin(a),np.cos(a)
    course=marble/100
    outer=field/100
    def row(r,y):
        return np.stack([x*r,y+x*0,z*r],axis=1)
    rows=[row(1.237,.024),row(course-.035,.024)]
    for r,h in [(course-.014,.0245),(course-.008,.0258),(course-.003,.0248),
                (course,.021),(course+.002,.017),(course+.013,.0165),
                (outer-.014,.0165),(outer-.002,.017),(outer,.021),
                (outer+.003,.0248),(outer+.008,.0255),(outer+.014,.0245),
                (outer+.035,.024)]:
        dist=(np.abs(x*r)-road/100)/.023
        weight=np.clip(.5+dist,0,1)
        rows.append(row(r,.024+weight*(h-.024)))
    rows.append(row(7.515,.024))
    p=np.stack(rows)
    _grid(pieces,p,'Field',p[:,:,[0,2]]/16+.5,flip=True,loop=True)
    # Continue the runner from the actual edge of the round floor. The old
    # doorway quad overlapped the field for up to 105 mm at the threshold.
    path=rows[-1][183:202][::-1]
    cap=path.copy()
    cap[:,0]=np.linspace(-1.09,1.09,len(path))
    cap[:,2]=-8.04
    p=np.stack([path,cap])
    _grid(pieces,p,'Field',np.clip(p[:,:,[0,2]]/16+.5,0,1))


def dais(pieces):
    # Single connected profile. Returning the braid to r=2.431 removes a
    # coplanar strip on the old embroidered top. Ease both tread noses.
    theta=np.linspace(0,tau,257)
    profiles=[(2.849,.019),(2.855,.023),(2.857,.028),(2.856,.036),
              (2.852,.132),(2.850,.143),(2.845,.152),(2.839,.160),
              (2.832,.167),(2.824,.171),(2.812,.174),(2.803,.1753),
              (2.792,.175),(2.59,.175),(2.584,.176),(2.575,.175),
              (2.524,.175),(2.516,.176),(2.511,.18),(2.509,.187),
              (2.509,.306),(2.508,.312),(2.505,.319),(2.50,.325),
              (2.494,.331),(2.488,.334),(2.476,.336),(2.47,.337),
              (2.455,.338),(2.446,.3385),(2.437,.339),(2.431,.338)]
    p=np.stack([np.stack([r*np.sin(theta),theta*0+y,r*np.cos(theta)],1)
                for r,y in profiles])
    m=np.full(len(p)-1,'wine',dtype='<U8')
    m[[0,1,4,5,6,17,18,19,20]]='velvet'
    m[[2,9,10,13,14,25,26,29,30]]='piping'
    _grid(pieces,p,m[:,None],loop=True)
    rim=p[-1,:-1]
    vertices=np.vstack([[0,.338,0],rim])
    k=np.arange(1,len(rim)+1)
    pieces.append(('Dais',vertices,np.tile([0.,1.,0.],(len(vertices),1)),
                   vertices[:,[0,2]]/5+.5,np.column_stack([0*k,k,np.roll(k,-1)])))

