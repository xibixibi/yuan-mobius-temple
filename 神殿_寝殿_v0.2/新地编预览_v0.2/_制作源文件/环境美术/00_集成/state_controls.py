"""在 Blender 的文本编辑器改下方选项后按 Alt+P，或在命令行 -- B 4 Night 运行。
这段脚本只改变当前内存中的场景。请自行另存副本，原件不会被覆盖。"""
import sys
import bpy
from mathutils import Vector,Quaternion

SIDE='A'
DIRT=0
HOUR='Dawn'

def set_state(side,dirt,hour):
    if side not in ('A','B') or dirt not in range(5) or hour not in ('Dawn','Night'):
        raise ValueError('使用 A 或 B、0 到 4、Dawn 或 Night')
    scene=bpy.context.scene
    if scene.name!='神殿 · 环境重制':raise RuntimeError('请在总装场景中运行')
    back=side=='B'
    for col in bpy.data.collections:
        if len(col.objects)==0:continue
        state=col.objects[0].get('YuanState','')
        if not state:continue
        active=(state in {'C','S'} or state==side or (state.startswith('D') and int(state[1:])<=dirt))
        col.hide_viewport=not active;col.hide_render=not active
        for obj in col.objects:obj.hide_render=not active
    for o in scene.objects:
        if o.type=='EMPTY':
            if o.name.endswith('_内容_翻面') or o.name=='位置点':
                o.scale.x=(-1 if back else 1)*abs(o.scale.x)
            elif o.name.endswith('_仪轨牌_字不翻'):
                if 'YuanInitial' not in o:
                    o['YuanInitial']=[*o.location,*o.matrix_basis.to_quaternion()]
                x,y,z,w,i,j,k=o['YuanInitial']
                o.location=((-x if back else x),y,z)
                rot=Quaternion((w,-i,-j,k)) if back else Quaternion((w,i,j,k))
                if o.rotation_mode=='QUATERNION':o.rotation_quaternion=rot
                else:o.rotation_euler=rot.to_euler()
        elif o.type=='LIGHT':
            if 'YuanInitial' not in o:o['YuanInitial']=[o.location.x,o.data.energy]
            x,power=o['YuanInitial']
            o.location.x=-x if back else x
            window=o.get('YuanSite')=='Window'
            o.data.energy=power*(.24 if hour=='Night' and window else 1)
            if window:o.data.color=(.32,.51,1) if hour=='Night' else (1,.76,.54)
            else:o.data.color=(.68,.82,1) if back else (1,.54,.28)
    scene['当前预览']=f'{side} · D{dirt} · {hour}'
    bpy.context.view_layer.update()
    print('DCC PREVIEW',scene['当前预览'])
if __name__=='__main__':
    if bpy.app.background and '--' in sys.argv:
        SIDE,_d, HOUR=sys.argv[sys.argv.index('--')+1:][:3];DIRT=int(_d)
    set_state(SIDE,DIRT,HOUR)
