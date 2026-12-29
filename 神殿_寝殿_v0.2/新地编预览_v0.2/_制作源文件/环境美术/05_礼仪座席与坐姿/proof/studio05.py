"""仅供 check05.py 使用，渲染独立的检查场景。"""
import bpy,bmesh,math
from math import sin,cos,pi,radians
from mathutils import Vector,Matrix
from pathlib import Path


def material(name,col,metal=0.,rough=.56,emission=False):
    m=bpy.data.materials.new('proof_'+name)
    m.diffuse_color=(*col,1.)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if emission:
        bs.inputs['Emission Color'].default_value=(*col,1)
        bs.inputs['Emission Strength'].default_value=.65
    return m


def link(data,p=(0,0,0),yaw=0):
    o=bpy.data.objects.new('ProofOnly',data)
    stage.collection.objects.link(o)
    o.location=p
    o.rotation_euler.z=radians(yaw)
    return o


def solid(name,v,f,mat):
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f)
    me.materials.append(mat)
    me.update()
    return me


def cuboid(x0,x1,y0,y1,z0,z1,mat):
    m=solid('Plate',[(x,y,z) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)],
            [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],mat)
    return link(m)


def beam(p,target,w,power,col):
    ld=bpy.data.lights.new('Studio','AREA')
    ld.shape='DISK'
    ld.size=w
    ld.energy=power
    ld.color=col
    o=link(ld,p)
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()


def studio(shape,span,eye,aim,samples,brightness=.35):
    global stage
    stage=bpy.data.scenes.new('Proof')
    stage.render.engine='CYCLES'
    stage.cycles.device='CPU'
    stage.cycles.samples=samples
    stage.cycles.use_denoising=True
    stage.cycles.max_bounces=3
    stage.cycles.use_adaptive_sampling=True
    stage.render.resolution_x,stage.render.resolution_y=shape
    stage.render.resolution_percentage=100
    stage.render.image_settings.file_format='PNG'
    stage.render.image_settings.color_mode='RGB'
    stage.render.use_persistent_data=False
    stage.world=bpy.data.worlds.new('Diffuse sky')
    stage.world.use_nodes=True
    stage.world.node_tree.nodes.get('Background').inputs[0].default_value=(.77,.84,1,1)
    stage.world.node_tree.nodes.get('Background').inputs[1].default_value=brightness
    stage.view_settings.view_transform='AgX'
    stage.view_settings.look='AgX - Medium High Contrast'
    co=link(bpy.data.cameras.new('Orthographic'),eye)
    co.data.type='ORTHO'
    co.data.ortho_scale=span
    co.data.clip_end=200
    co.rotation_euler=(Vector(aim)-co.location).to_track_quat('-Z','Y').to_euler()
    stage.camera=co


def render(path):
    stage.render.filepath=str(path)
    bpy.ops.render.render(write_still=True,scene=stage.name)


def catalogue(folder,obs,detail=False):
    studio((1376,1088),5.86,(0,-11,7.5),(0,0,.58),5,.42)
    beam((-3,-2.5,5.5),(0,0,.55),4,790,(1,.85,.68))
    beam((2.5,2.3,4.5),(0,0,.65),3.25,740,(1,.79,.57))
    beam((4,-2,2),(0,0,.8),3,370,(.64,.79,1))
    wood=material('Fumed Oak',(.192,.077,.03),0,.46)
    shadow=material('Walnut',(.064,.021,.012),0,.42)
    trim=material('Antique gold',(.67,.36,.092),.77,.31)
    red=material('Wine',(.225,.015,.032),0,.75)
    red.node_tree.nodes.get('Principled BSDF').inputs['Sheen Weight'].default_value=.21
    swatch={'Oak':wood,'Walnut':shadow,'Gilt':trim,'Wine':red}
    swatch.update(Honey=material('Rubbed oak',(.314,.141,.052),0,.37),
                  Scarlet=material('Silk',(.365,.018,.026),0,.61),
                  Cord=material('Binding',(.362,.199,.077),0,.68),
                  Parchment=material('Fibre',(.61,.445,.269),0,.73))
    for mat in (wood,shadow,swatch['Honey']):
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        base=nodes.get('Principled BSDF')
        uv=nodes.new('ShaderNodeTexCoord')
        mapping=nodes.new('ShaderNodeVectorMath')
        mapping.operation='MULTIPLY'
        mapping.inputs[1].default_value=(1.5,8.5,.5)
        links.new(uv.outputs['UV'],mapping.inputs[0])
        noise=nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=9
        noise.inputs['Detail'].default_value=3
        noise.inputs['Distortion'].default_value=.6
        links.new(mapping.outputs[0],noise.inputs['Vector'])
        ramp=nodes.new('ShaderNodeValToRGB')
        for e,f,p in zip(ramp.color_ramp.elements,(.47,1.36),(.26,.77)):
            e.color=(*[c*f for c in mat.diffuse_color[:3]],1)
            e.position=p
        links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
        links.new(ramp.outputs[0],base.inputs['Base Color'])
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.0005
        bump.inputs['Strength'].default_value=.35
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs[0],base.inputs['Normal'])
    floor=material('Paper',(.197,.192,.17))
    cuboid(-20,20,-20,20,-.12,-.001,floor)
    for i,p,yaw in ((0,(-1.37,1.78,0),152),(1,(1.36,1.78,0),-28),
                    (20,(-1.59,-1.45,0),28),(21,(-.022,-1.71,0),-18),
                    (22,(1.58,-1.45,0),148)):
        me=obs[i].data.copy()
        for j,m in enumerate(me.materials):
            me.materials[j]=swatch[m.name]
        link(me,p,yaw)
    if detail=='slip':
        # 正面第三排，保留纸签、跪垫和座架的真实相对位置。
        studio((1088,736),.59,(.51,1.04,.73),(.266,.465,.161),6,.31)
        cuboid(-6,6,-6,6,-.1,-.002,material('Floor',(.172,.157,.144)))
        beam((-.56,.34,.96),(.18,.45,.15),.53,22,(1,.73,.5))
        beam((.24,.89,1.17),(.25,.46,.16),.71,17,(.71,.82,1))
        for o in (obs[5],obs[-1]):
            me=o.data.copy()
            for j,m in enumerate(me.materials):
                me.materials[j]=swatch[m.name]
            link(me)
        render(folder/'06_prayer.png')
    elif detail:
        studio((1168,984),1.88,(-.32,-4.7,1.79),(-.32,-.55,.58),5,.27)
        beam((1.4,-2.9,2.4),(-.45,-.8,.60),1.7,165,(1,.69,.4))
        beam((-3.4,1.2,3.2),(-.34,-.6,.72),2.4,560,(.63,.73,1))
        beam((-1.9,-1.3,2.4),(-.65,-.25,.68),1.58,105,(1,.82,.55))
        floor=material('Charcoal',(.113,.114,.136))
        cuboid(-30,30,-30,30,-.13,-.001,floor)
        me=obs[0].data.copy()
        for j,m in enumerate(me.materials):
            me.materials[j]=swatch[m.name]
        link(me,(0,0,0),-124)
        link(me,(-1.58*cos(radians(34)),1.58*sin(radians(34)),0),-124)
        render(folder/'04_detail.png')
    else:
        render(folder/'01_seating.png')


def txt(text,pt,size,mat,vertical=False,align='CENTER'):
    c=bpy.data.curves.new('Proof text','FONT')
    font=Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        c.font=bpy.data.fonts.get('Microsoft YaHei') or bpy.data.fonts.load(str(font),check_existing=True)
    c.body=text
    c.align_x=align
    c.align_y='CENTER'
    c.size=size
    c.resolution_u=6
    c.materials.append(mat)
    o=link(c,pt)
    if vertical:
        o.rotation_euler=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
    return o


def section(me,low,high,mat,mat2):
    # 纵切两个端板，让靠背、腿、前一排的跪垫保持可见。
    cut=me.copy()
    bm=bmesh.new()
    bm.from_mesh(cut)
    for pos,direction in ((low,-1),(high,1)):
        result=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],
            plane_co=(pos,0,0),plane_no=(direction,0,0),clear_outer=True,dist=1.e-6)
        edges=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if edges:
            bmesh.ops.holes_fill(bm,edges=edges)
    bm.to_mesh(cut)
    bm.free()
    for i,m in enumerate(cut.materials):
        cut.materials[i]=mat2 if m.name=='Wine' else mat
    return cut


def posture(folder,obs,fit,kneeling):
    studio((1760,1190),12.13,(18,0,3.52),(0,0,3.52),4,.56)
    beam((6,-4,8),(0,0,3.8),6,1150,(1,.94,.87))
    beam((4,4,5),(0,0,3),6,680,(.84,.92,1))
    bone=material('Limestone',(.61,.62,.61))
    shadow=material('Hinge',(.18,.236,.255))
    skin=material('Pearl',(.74,.729,.69))
    oak=material('Slate',(.115,.141,.159))
    pad=material('Pad',(.37,.295,.266))
    wall=material('Wall',(.377,.404,.424))
    floor=material('Base',(.17,.185,.20))
    ink=material('Type',(.032,.04,.047),emission=True)
    panel=material('Caption',(.022,.034,.055))
    light=material('Light type',(.87,.879,.83),emission=True)
    cut=section(obs[0].data,-.093,.546,oak,pad)
    cuboid(-.4,-.3,-10,10,-1,10,wall)
    cuboid(-.24,.78,-5.90,5.90,6.68,7.41,panel)
    txt('R06     /     坐姿、起身与跪姿      ·      最小排距 1.53 m',(.81,-5.70,7.17),.214,light,True,'LEFT')
    txt('神位  ←  南    −Y',(.81,5.70,7.17),.17,light,True,'RIGHT')
    for j,title in enumerate(['落座   01 / 21','前倾起身   09 / 21','直立   21 / 21','双膝着垫']):
        txt(title,(.81,(j-1.5)*2.91+.24,6.87),.166,light,True)
    for row,h in enumerate(fit.HEIGHTS):
        z=(2-row)*2.26-.12
        cuboid(-.27,.75,-5.90,5.90,z-.075,z,floor)
        cuboid(-.19,.70,-5.87,-5.02,z+1.59,z+1.88,panel)
        txt(f'{round(h*100)} cm',(.71,-5.79,z+1.73),.169,light,True,'LEFT')
        for j,t in enumerate([0,.4,1,0]):
            y=(j-1.5)*2.91+.69
            link(cut,(0,y,z))
            link(cut,(0,y-fit.GAP,z))
            knee=next(q['knee_m'] for q in kneeling if q['type']=='ordinary' and q['height_m']==h and q['x_m']==.2635)
            puppet=fit.Dummy(h,t,kneel_z=knee if j==3 else None)
            person=solid('Anatomy',puppet.v,puppet.f,bone)
            person.materials.append(shadow)
            person.materials.append(skin)
            for face,part in zip(person.polygons,puppet.owner):
                face.material_index=1 if part in ('knee','shoulder','elbow','shoe','neck') else 2 if part in ('head','nose','hand') else 0
                face.use_smooth=True
            link(person,(.2635,y,z))
            # 同一基准标出每米高度，刻度每 0.25 m。
            for k in range(1,9):
                length=.103 if k%4==0 else .051
                cuboid(-.297,-.29,y+.6,y+.6+length,z+k*.25-.003,z+k*.25+.003,ink)
    cuboid(-.23,.76,-5.90,5.90,-.57,-.21,panel)
    txt('灰模纵切    /    左侧为前排靠背与跪垫    ·    右侧刻度每格 25 cm',(.78,-5.75,-.365),.144,light,True,'LEFT')
    render(folder/'02_posture.png')


def route(points,z,mat,r=.049):
    c=bpy.data.curves.new('Route','CURVE')
    c.dimensions='3D'
    c.bevel_depth=r
    c.bevel_resolution=2
    c.use_fill_caps=True
    c.materials.append(mat)
    path=c.splines.new('POLY')
    path.points.add(len(points)-1)
    for p,(x,s) in zip(path.points,points):
        p.co=(x,-s,z,1)
    o=link(c)
    o.visible_shadow=False


def plan(folder,obs,paths,fixtures):
    studio((1460,2000),34.,(0,-94.3,47),(0,-94.3,8),5,.65)
    beam((-6,-99,23),(0,-94,8),14,5600,(1,.91,.79))
    beam((4,-86,19),(0,-92,8),11,3600,(.8,.89,1))
    floor=material('Paving',(.41,.397,.367))
    pier=material('Piers',(.206,.216,.217))
    velvet=material('Rug',(.295,.016,.030))
    wax=material('Candles',(.86,.63,.326))
    brass=material('Stand',(.44,.243,.067),.25)
    wood=material('Pews',(.141,.054,.019))
    shade=material('Walnut',(.053,.026,.015))
    padding=material('Padding',(.24,.018,.024))
    ink=material('Slate',(.021,.035,.049))
    white=material('Light text',(.86,.85,.83),emission=True)
    cyan=material('Through',(.003,.55,.84),emission=True)
    amber=material('Patrol',(.76,.121,.001),emission=True)
    purple=material('Shortcut',(.167,.009,.442),emission=True)
    cuboid(-15,15,-115,-75,7.8,7.999,floor)
    for name,o in fixtures.items():
        if not name.startswith(('圣堂_束柱','圣堂_圣毯','圣堂_忏悔亭_','圣堂_祭台基座',
                                '圣堂_烛丛蜡','圣堂_立烛台_','圣堂_仪轨牌框','圣堂_仪轨牌面',
                                '圣堂_侧墙','圣堂_北墙','圣堂_门扇','圣堂_门套')):
            continue
        me=o.data.copy()
        if '束柱' in name or '墙' in name or '门' in name:
            bm=bmesh.new()
            bm.from_mesh(me)
            inv=o.matrix_world.inverted()
            cut=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=inv@Vector((0,0,9.56)),
                                   plane_no=inv.to_3x3()@Vector((0,0,1)),clear_outer=True,dist=1.e-5)
            edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
            if edges:
                bmesh.ops.holes_fill(bm,edges=edges)
            bm.to_mesh(me)
            bm.free()
        me.materials.clear()
        me.materials.append(velvet if '圣毯' in name else brass if '立烛' in name or '仪轨' in name
                            else wax if '烛丛' in name else pier)
        obj=link(me)
        obj.matrix_world=o.matrix_world
    swatch={'Oak':wood,'Walnut':shade,'Gilt':brass,'Wine':padding}
    swatch.update(Honey=wood,Cord=brass,Parchment=white,Scarlet=velvet)
    cache={}
    for o in obs:
        if o.data not in cache:
            me=o.data.copy()
            for i,m in enumerate(me.materials):
                me.materials[i]=swatch[m.name]
            cache[o.data]=me
        link(cache[o.data]).matrix_world=o.matrix_world
    for key,mat,z in (('main',cyan,11.1),('shortcut',purple,11.2),('patrol',amber,11.32)):
        route(paths[key],z,mat,.065)
    # 面向箭头只存在于这张检查图。
    def arrow(x,s,yaw):
        p=[(-.058,.228),(.058,.228),(.058,-.024),(.177,-.024),(0,-.25),(-.177,-.024),(-.058,-.024)]
        me=solid('Gaze',[(a,b,0) for a,b in p],[tuple(reversed(range(len(p))))],white)
        o=link(me,(x,-s,11.5),yaw)
        o.visible_shadow=False
    for o in obs[:-1]:
        arrow(o.location.x,-o.location.y,math.degrees(o.rotation_euler.z))
    cuboid(-12.5,12.5,-79.32,-77.25,12,12.1,ink)
    cuboid(-12.5,12.5,-111.5,-108.92,12,12.1,ink)
    txt('R06    /    礼仪座席       正面俯视',(-11.61,-78.30,12.2),.78,white,False,'LEFT')
    txt('北端入口    +Y     ↑',(11.45,-78.32,12.2),.55,white,False,'RIGHT')
    for label,x,mat in (('主路线',-11.5,cyan),('寻神者巡线',-7,amber),('侧廊捷径',-1.55,purple),
                        ('座席朝向',3.4,white)):
        route([(x,109.67),(x+.73,109.67)],12.4,mat,.081)
        txt(label,(x+1.03,-109.65,12.2),.525,white,False,'LEFT')
    txt('↓   神位    −Y',(11.4,-109.65,12.2),.51,white,False,'RIGHT')
    txt('中轴净宽 3.558 m       ·       最窄排间 0.695 m       ·       横通道 1.725 m',(-11.5,-110.62,12.2),.48,white,False,'LEFT')
    txt('原坐标   /   米',(11.46,-110.62,12.2),.43,white,False,'RIGHT')
    render(folder/'03_plan.png')

def seated_and_kneeling(folder,obs,fit,kneeling):
    # 东列第二、三排。沿外侧上方回望，中间留一位空座，便于观察跪垫和端板关系。
    studio((1248,936),3.82,(3.3,1.10,2.96),(0,-.625,.57),5,.40)
    beam((1.85,2.7,4.0),(0,-.66,.83),3,340,(.90,.94,1))
    beam((-1.1,-3.8,3.6),(0,-.71,.41),2,510,(1,.80,.61))
    cuboid(-24,24,-24,24,-.07,-.001,material('Grey deck',(.174,.192,.218)))
    dark=material('Carpentry',(.102,.119,.142))
    trim=material('Brass',(.463,.287,.142),.4)
    pad=material('Kneeler',(.303,.061,.062))
    mark=material('Paper',(.66,.52,.393))
    figure=material('Plaster',(.657,.69,.729))
    joint=material('Pivot',(.308,.351,.401))
    for obj,dy in ((obs[3],0),(obs[5],-fit.GAP),(obs[-1],-fit.GAP)):
        data=obj.data.copy()
        for j,m in enumerate(data.materials):
            data.materials[j]={'Parchment':mark,'Wine':pad,'Gilt':trim,'Scarlet':pad}.get(m.name,dark)
        link(data,(0,dy,0))
    for x,h,pose in ((-.7905,1.60,0),(-.2635,1.75,.4),(.2635,1.90,None)):
        if pose is None:
            kz=next(q['knee_m'] for q in kneeling if q['type']=='tagged' and q['height_m']==h and q['x_m']==x)
            body=fit.Dummy(h,0,kneel_z=kz)
        else:
            body=fit.Dummy(h,pose)
        me=solid('Articulation',body.v,body.f,figure)
        me.materials.append(joint)
        for face,part in zip(me.polygons,body.owner):
            face.material_index=int(part in ('knee','shoulder','elbow','shoe','neck'))
            face.use_smooth=True
        link(me,(x,0,0))
    render(folder/'05_kneel.png')
