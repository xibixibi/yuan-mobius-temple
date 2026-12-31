"""One turned walnut member from foot to finial, in the F01 rail sockets."""
import numpy as np
from models import norm
from joinery import pieces

# One radius at each station (mm). Blacksmithed holdfasts and the rail
# pins are separate fittings. Beads, quirks and carved leaves are timber.
STOCK = [
 (0,81),(2,86),(5,89),(10,90),(38,90),(48,89),(55,87),(62,84),(69,80),
 (84,75),(99,73),(111,73),(119,75),(126,80),(132,86),(138,89),
 (141,89),(143,94),(146,95),(150,95),(153,94),(155,91),(162,91),
 (168,89),(174,83),(179,79),(184,78),
 (452,78),(469,79),(479,82),(489,89),(495,92),(497,94),(500,95),
 (505,95),(508,93),(512,92),(524,91),(532,89),(545,82),(557,76),
 (570,72),(584,69),(614,68),(719,66),(743,66),(746,68),(747,72),
 (749,74),(753,75),(759,75),(763,74),(766,72),(768,67),(771,66),
 (892,64),(904,64),(907,66),(908,71),(910,73),(914,74),(920,74),
 (924,73),(926,71),(927,66),(930,64),(1038,63),(1061,63),
 (1075,65),(1086,69),(1098,77),(1103,79),(1106,80),(1112,80),
 (1116,79),(1124,79),(1130,78),(1136,75),(1147,67),(1158,63),(1185,59),
 (1191,59),(1194,64),(1197,66),(1201,66),(1204,65),(1207,59),(1210,57),
 (1230,55),(1270,54),(1370,53),(1500,51.5),(1760,50),(2090,50),(2250,52),
 (2400,56),(2487,61),(2495,62),(2498,67),(2502,68),(2507,67),(2510,63),
 (2532,68),(2542,71),(2546,74),(2553,74),(2561,72),(2570,69),(2585,64),
 (2597,60),(2616,58),(2654,58),(2666,60),(2674,68),(2685,80),(2691,85),
 (2697,87),(2702,87),(2707,84),(2711,84),(2716,86),(2720,85),
 (2725,80),(2733,73),(2940,73),(2944,77),(2947,94),(2950,97),(2956,98),
 (2967,98),(2971,97),(2975,92),(2980,83),(2994,67),(3006,58),
 (3016,53),(3019,58),(3022,60),(3027,60),(3030,56),(3033,47),(3039,44),
 (3047,43),(3056,45),(3077,54),(3093,58),(3104,58),(3116,57),(3125,54),
 (3134,50),(3144,42),(3156,29),(3164,23),(3171,21),(3176,22),(3188,30),
 (3195,32),(3204,32),(3214,29),(3232,17),(3243,9),(3249,4),(3250,2)]

def turned(x,z):
    # The pointed leaves and central veins rise out of the same blank.
    # More angular cuts for the fluting than for a plain cylinder.
    sides=64
    src=np.asarray(STOCK)
    heights=np.unique(np.r_[src[:,0],np.arange(1212,1470,11)])
    phase=np.arctan2(-z,-x)
    theta,y=np.meshgrid(np.linspace(phase,phase+2*np.pi,sides+1),heights)
    r=np.interp(y,src[:,0],src[:,1])
    a=(theta-.085*np.sin(np.clip((y-1207)/266,0,1)*np.pi))*10/(2*np.pi)
    j=np.rint(a)
    q=np.clip((y-1207)/np.where(j%2,260,184),0,1)
    lobes=np.sin(q*np.pi)
    s=(a-j)/(.052+.375*lobes**.75)
    r+=lobes*np.maximum(0,1-s*s)**2*(6+2.6*np.exp(-17*s**2))
    v=np.stack([x+.001*r*np.cos(theta),y*.001,z+.001*r*np.sin(theta)],-1)
    n=norm(np.cross(np.gradient(v,axis=0),np.gradient(v,axis=1)))
    n[:,0]=n[:,-1]=norm(n[:,0]+n[:,-1])
    # Feed the axial grain across the quirks without rotating individual faces.
    stations=np.linalg.norm(np.diff(v,axis=0),axis=2).mean(1)
    grain=np.broadcast_to(np.r_[0,stations.cumsum()][:,None],y.shape)
    uv=np.stack([16.71+.75*grain+.117*z,.53+.14*x+.112*(theta-phase)],-1)
    i=np.arange(y.size).reshape(y.shape)[:-1,:-1].reshape(-1,1)
    f=np.vstack([i+[0,sides+1,1],i+[1,sides+1,sides+2]])
    pieces.append(('walnut',v.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),f))
    for end,direction in [(0,-1),(-1,1)]:
        p=v[end,:-1]
        tri=np.arange(1,sides-1)[:,None]
        tri=np.column_stack([np.zeros(len(tri),int),tri,tri+1])
        capUV=(p[:,(0,2)]-[x,z])*1.1+[16.3,.5]
        pieces.append(('walnut',p,np.tile([0,direction,0],(sides,1)),capUV,
                       tri if end==0 else tri[:,::-1]))
