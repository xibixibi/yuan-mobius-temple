"""Submerged plinths and springing blocks under the eight original drum ribs."""
import kit,kit2 as k,bpy
from collections import defaultdict
from math import cos,sin,pi
from mathutils import Vector
def build():
    batches=defaultdict(k.MB)
    for i in range(8):
        angle=(i+.5)*pi/4
        m=kit.T(5.90*cos(angle),-8.5+5.90*sin(angle),0)@kit.Rz(angle)
        # The shaft starts above water. Bond the lower courses right through
        # the channel bed so that the rib reads as a foundation pier from the island.
        for lo,hi,depth,width,offset,mat in [
            (-10.67,-9.79,.94,1.08,-.12,'Basalt'),(-9.80,-9.62,.83,.96,-.10,'Verdant'),
            (-9.625,-9.19,.74,.90,-.09,'Basalt'),(-9.195,-9.10,.77,.93,-.09,'Verdant'),
            (-9.105,-9.03,.68,.79,-.07,'Basalt'),(-9.035,-8.80,.60,.75,-.06,'Verdant'),
            (-8.804,-8.74,.63,.79,-.06,'Basalt'),(-8.744,-8.69,.52,.67,-.05,'Verdant'),
            (-8.694,-8.60,.45,.57,-.035,'Basalt'),
            (-4.86,-4.76,.41,.56,-.02,'Basalt'),(-4.765,-4.68,.48,.60,-.03,'Verdant'),
            (-4.684,-4.50,.58,.74,-.06,'Basalt'),(-4.505,-4.39,.67,.82,-.08,'Verdant'),
            (-4.395,-4.235,.75,.91,-.08,'Basalt')]:
            k.cbox(batches[mat],(offset,0,(lo+hi)/2),(depth,width,hi-lo),min(.035,(hi-lo)*.24),m)
        # L-shaped cramp plates straddle the joints on the channel face.
        for sign in [-1,1]:
            k.cbox(batches['Iron'],(-.36,sign*.209,-8.93),(.028,.078,.186),.006,m)
            for z in [-8.87,-8.991]:
                k.ball(batches['Bronze'],(-.378,sign*.209,z),.019,8,4,M=m)
            for z in [-4.64,-4.526]:
                k.beam(batches['Verdant'],m@Vector((-.237,sign*.116,z-.163)),
                         m@Vector((-.38,sign*.273,z+.106)),.112,.097,.012,up=(0,1,0))
    for mat,b in batches.items():
        name='R14_S_SpringPier'+mat
        material=bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
        kit.put(name,b.mesh(name,material,angle=36))
