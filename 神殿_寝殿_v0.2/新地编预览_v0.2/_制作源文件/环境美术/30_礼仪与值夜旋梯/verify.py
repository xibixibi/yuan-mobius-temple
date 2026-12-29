"""Blender 5.3.1 后台空场景自检。只读旧场景的指定网格，不修改或导出文件。"""
import json
from math import radians,pi,cos,sin,hypot,atan2
from pathlib import Path
import runpy
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
read=lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
base=read(HERE.parent/'00_集成'/'baseline.json')
replace=read(HERE/'replace.json')
boxes=read(HERE/'colliders.json')
bpy.ops.wm.read_factory_settings(use_empty=True)
g=runpy.run_path(str(HERE/'build.py'),run_name='author_30')
g['build']()
scene=list(bpy.context.scene.objects)
assert all(o.name.startswith(('R07_','R10_')) for o in scene)
assert set(replace)=={'R07','R10'} and sum(map(len,replace.values()))==12
for room in replace:
    for key in replace[room]:
        assert [s for s in base[room] if s.startswith(key)]==[key],key
        assert not any(s in key for s in ('螺旋梯','梯台','毯','灯火','壁烛','灯蜡','牌','门')),key
for b in boxes:
    assert b['room'] in replace and b['group']=='C' and min(b['size'])>0

basefile=HERE.parents[2]/'模型'/'新地编_v0.2.blend'
keep={}
for room in replace:
    keep.update({name:room for name in base[room] if any(k in name for k in
        ('壁烛','灯火','灯芯','仪轨牌','门套','窗','灯蜡','螺旋梯','梯台','梯毯','圣毯','上平台'))})
with bpy.data.libraries.load(str(basefile),link=False) as (source,dest):
    dest.objects=[name for name in keep if name in source.objects]
old={o.name:o for o in dest.objects}
assert set(old)==set(keep),set(keep)-set(old)


def tree(items,sign=1,original=False):
    verts,faces,info=[],[],[]
    for o in items:
        m=o.data
        m.calc_loop_triangles()
        origin=len(verts)
        flip=(base[keep[o.name]][o.name]['group'].find('壳')<0 if original else o.name[4]=='C')
        for v in m.vertices:
            p=o.matrix_basis@v.co
            if flip:
                p.x*=sign
            verts.append(p)
        for t in m.loop_triangles:
            if t.area<=1e-11:
                continue
            faces.append(tuple(origin+i for i in t.vertices))
            info.append(o.name)
    return BVHTree.FromPolygons(verts,faces,all_triangles=True),info


def dbox(b,x,y,sign):
    a=radians(b['yaw'])
    u,v,_=b['center']
    dx,dy,_=b['size']
    x,y=x*sign-u,y-v
    return hypot(max(0,abs(x*cos(a)+y*sin(a))-dx/2),max(0,abs(y*cos(a)-x*sin(a))-dy/2))


def self_folds():
    # 各网格由隔开的实体构成。排除缝线共点和不同零件相接，只报单个连续表面的自交。
    for mesh in {o.data for o in scene}:
        verts=[v.co.copy() for v in mesh.vertices]
        triangles=[t.vertices[:] for t in mesh.loop_triangles]
        parents=list(range(len(verts)))
        def root(i):
            while i!=parents[i]:
                parents[i]=parents[parents[i]]
                i=parents[i]
            return i
        for edge in mesh.edges:
            i,j=map(root,edge.vertices)
            parents[max(i,j)]=min(i,j)
        group=[root(t[0]) for t in triangles]
        t=BVHTree.FromPolygons(verts,triangles,all_triangles=True)
        for i,j in t.overlap(t):
            if i<j and group[i]==group[j]:
                assert set(triangles[i])&set(triangles[j]),(mesh.name,i,j)
    print('no folded components')


def closeups():
    # 在基线梯井与本模块上检查中心视线。机位按 World3 的 Unity 世界坐标登记。
    all_new,tags=tree(scene)
    existing,old_tags=tree(list(old.values()),original=True)
    def trace(eye,aim,token):
        p,q=[V((x,z,y)) for x,y,z in (eye,aim)]
        d=(q-p).normalized()
        hit,_,j,t=all_new.ray_cast(p,d,(p-q).length+.065)
        before,_,k,old_distance=existing.ray_cast(p,d,(p-q).length+.065)
        assert hit is not None and token in tags[j],(eye,aim,tags[j] if hit else None)
        assert before is None or old_distance>t,(aim,old_tags[k],old_distance,t)
        print('focus',eye,aim,tags[j],round(t,3))
    trace((.55,8.96,-120.82),(-.398,8.047,-121.452),'LacqueredRunnerHooks')
    trace((.22,1.17,-120.49),(-1.17,.036,-121.70),'LacqueredRunnerHooks')
    trace((-.39,4.92,-127.65),(.918,4.38,-127.607),'RunnerFolds')
    trace((.46,5.92,-128.15),(.784,5.438,-126.97),'StairNewels')
    trace((.68,4.40,-58.95),(1.267,2.4,-59.661),'UpperRebatedNosings')
    # 从下行方向看每一级的立面，确认收边在石唇之前，旧毯与石阶不会把新绒面埋掉。
    for i in range(45):
        a=radians(69-318*(i+(.17 if i else .08))/45)
        down=V((sin(a),-cos(a),0))
        for r in (3.075,3.91,4.725):
            p=V((r*cos(a),-124.5+r*sin(a),8-8*i/45-.077))+down*.086
            hit,_,j,t=all_new.ray_cast(p,-down,.09)
            assert hit is not None and 'RunnerFolds' in tags[j],(i,r)
            assert existing.ray_cast(p,-down,t)[0] is None,(i,r)
    assert all('Basalt' not in o.data.materials and 'Verdant' not in o.data.materials
               for o in scene if o.name.endswith('RebatedNosings'))
    print('visible runner folds',45*3)


def checks(sign):
    intersections=set()
    # 压条、收边必须抓住原布边。上平台有角钩插脚；下端位置按实际末列验收。
    expected={('大楼梯间_'+old_name+'_01','R07_C_'+piece)
              for old_name in ('圣毯','梯毯')
              for piece in ('RunnerFolds','RunnerSelvedges','LacqueredRunnerHooks')}
    expected.add(('大楼梯间_上平台_01','R07_C_LacqueredRunnerHooks'))
    samples,rays,boxes_tested=0,0,0
    for room in replace:
        t,names=tree([o for o in scene if o.name.startswith(room)],sign)
        contacts=[b for b in boxes if b['room']==room]
        for nm,o in old.items():
            if keep[nm]!=room:
                continue
            other,_=tree([o],sign,True)
            for idx,_ in t.overlap(other):
                obj=names[idx]
                if '灯蜡' in nm and 'DripPans' in obj:
                    continue
                if '壁烛托_01' in nm and ('LampCleat' in obj or 'QuickReleaseBight' in obj):
                    continue
                if '螺旋梯' in nm or '上平台' in nm or '梯台' in nm:
                    if any(k in obj for k in ('Curb','Newels','Stanchions','Cramps','Nosings','ShaftMasonry')):
                        continue
                intersections.add((nm,obj))
        anchors=([('绳',2.6,-127.3,.9),('牌',-1.7,-119.9,1.5),('帘',-.6,-128.4,1.2)]
                 if room=='R07' else [('钎',3,-66.8,.6),('单',-3.3,-66.4,.8),('扣',2.2,-64,1.9)])
        for title,x,y,z in anchors:
            _,_,idx,dist=t.find_nearest(V((sign*x,y,z)))
            print('anchor',sign,title,names[idx],round(dist,5))
            assert dist<.025,(title,names[idx],dist)
        def traverse(x,y,z,vertical=True,checkgeo=True,height=2.,pitch=None):
            # 半径 270 mm。旋梯按各采样点的方位角计算当地坡面，不能沿用中心高程。
            nonlocal samples,rays,boxes_tested
            x*=sign
            samples+=1
            for b in contacts:
                z0=b['center'][2]-b['size'][2]*.5
                z1=z0+b['size'][2]
                if z1<=z+.02 or z0>=z+height:
                    continue
                boxes_tested+=1
                gap=dbox(b,x,y,sign)
                assert gap>.27,(x,y,z,b,gap)
            if vertical:
                for u,v in ((0,0),(.265,0),(-.265,0),(0,.265),(0,-.265)):
                    foot=z+.05
                    if pitch:
                        yc,rise=pitch
                        a=atan2((y+v)-yc,(x+u)*sign)-atan2(y-yc,x*sign)
                        foot+=((a+pi)%(2*pi)-pi)*rise
                    p,n,idx,d=t.ray_cast((x+u,y+v,foot),(0,0,1),height-.05)
                    rays+=1
                    assert p is None,('head',x,y,z,names[idx],p)
            if checkgeo:
                # 球形脚底与斜面相切时球心高度为半径乘以坡角的正割。
                lower=.301 if not pitch else .2713*hypot(1,pitch[1]/hypot(x,y-pitch[0]))+.051
                steps=int((height-lower-.27)/.05)+1
                for j in range(steps+1):
                    h=lower+j*(height-.27-lower)/steps
                    _,_,idx,d=t.find_nearest((x,y,z+h),.2713)
                    assert idx is None,(x,y,z,h,d,names[idx])
        runs=([(3.95,-124.5,69,-318,8,0,45)] if room=='R07' else
              [(1.45,-60.5,70,-140,3.2,0,16),(1.45,-60.5,-110,-320,0,-5.5,28)])
        for r,y,start,sweep,z0,z1,n in runs:
            for j in range(n*12+1):
                q=j/(n*12)
                a=radians(start+sweep*q)
                traverse(r*cos(a),y+r*sin(a),z0+(z1-z0)*q,pitch=(y,(z1-z0)/radians(sweep)))
        if room=='R07':
            for j in range(121):
                for z in (0,8):
                    traverse(0,-118.9-j*.018,z)
            for j in range(31):
                a=radians(90+21*j/30)
                traverse(3.95*cos(a),-124.5+3.95*sin(a),0)
                a=radians(90-21*j/30)
                traverse(3.95*cos(a),-124.5+3.95*sin(a),8)
            # 衣帘可拨开。尾凳后置，前面每段抬杠各有独立支脚。
            for j in range(81):
                v=-3.43+j*3.43/80
                u=-.271*max(0,min(1,(-v-1.15)/.87))
                traverse(-.2-u*sin(.15)-v*cos(.15),-127.9+u*cos(.15)-v*sin(.15),
                         .322 if v>=-1.07 else 0,True,True,1.02)
            assert t.ray_cast((-.2*sign,-127.9,.347),(0,0,1),1.02)[0] is None
        else:
            for j in range(113):
                traverse(0,-62.12-j*.05,0)
            for j in range(45):
                traverse(0,-57.05-j*.05,3.2)
            for j in range(101):
                a=radians(-70-198*j/100)
                traverse(1.45*cos(a),-60.5+1.45*sin(a),-5.5,
                         pitch=(-60.5,5.5/radians(320)) if a>radians(-82) else None)
            for j in range(30):
                a=radians(-70-40*j/29)
                traverse(1.45*cos(a),-60.5+1.45*sin(a),0,
                         pitch=(-60.5,3.2/radians(140)) if a>radians(-82) else None)
            for a,b in [((0,-66.46),(-2.585,-66.46)),((-2.585,-66.46),(-2.585,-65.49)),
                        ((-2.585,-65.49),(-3.4,-65.49))]:
                for j in range(46):
                    traverse(a[0]+(b[0]-a[0])*j/45,a[1]+(b[1]-a[1])*j/45,0)
            for j in range(30):
                y=-65.49+.99*j/29
                traverse(-3.4,y,0,True,True,1.02)
            roof=t.ray_cast((-3.4*sign,-64.5,.012),(0,0,1),2)[0]
            assert roof and roof.z>1.2,roof
            print('bunk clearance',round(roof.z,3))
    assert expected<=intersections,('missing carpet contacts',expected-intersections)
    intersections-=expected
    print('face',sign,'locations',samples,'rays',rays,'box pairs',boxes_tested,
          'runner contacts',len(expected),'extra hits',sorted(intersections))
    return intersections


self_folds()
closeups()
violations=checks(1)|checks(-1)
assert not violations,violations
cap=next(o for o in scene if o.name=='R07_S_HoistChain')
apex=max((cap.matrix_basis@v.co for v in cap.data.vertices),key=lambda p:p.z)
assert 19.767<apex.z<19.85 and hypot(apex.x,apex.y+124.5)<.089,apex
print('hoist top',tuple(round(v,5) for v in apex))
print('PASS 30',len(keep),'original meshes',len(boxes),'contact boxes')
