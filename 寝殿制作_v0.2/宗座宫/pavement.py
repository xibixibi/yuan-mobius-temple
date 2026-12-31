"""R01 floor in centimetres. A cut-stone walk between the central velvet
and the fitted outer carpets. All drafts use the same axis as the oculus."""
from math import cos,sin,pi
from pathlib import Path
import subprocess

def pave(append,fmt,path,turn,close,circle,stripe,use):
    # Linked disks, serpentine and porphyry, with an ivory guilloche between.
    stripe(362,('#3e3330',1.3),('#e4cfaa',2.2),('#393634',.9),('#29463e',3.8),
           ('#b18b56',.9),('#e3d2b6',1.4),('#644a3c',.6),('#cfb798',35.8),
           ('#856f53',.95),('#e6d6b9',1.3),('#54262b',3.2),('#deb584',1.1),('#242527',4.9))
    def tesserae(R,n,turns):
        for j in range(n):
            turn(j*360/n,0,-R)
            path('M-3 0 L0 -1.69 L3 0 L0 1.69Z',turns[j%2])
            close()
    tesserae(356,288,('#b19262','#9a8763'))
    tesserae(311,252,('#a68257','#c5ab7f'))
    for i in range(36):
        turn(i*10,0,-333.45)
        red,green='#662831','#18443f'
        base,alt=(green,red) if i%2 else (red,green)
        for f,c in [(1,base),(-1,alt)]:
            append(f'<g transform="scale(1 {f})">')
            path('M-28.6 -17.4 L-11.6 -17.4 Q-18 -13 -21 -4.6 L-24 -9 L-27 -5.7Z',c,'#e6d5b1',.65)
            path('M-28.4 -14 L-28.5 -4 L-23.4 0 L-28.5 4 L-28.4 14 L-16 0Z',alt,'#d8c39e',.69)
            close()
        for r,c in [(17.8,'#544e44'),(17.25,'#e7dabb'),(14.5,'#483832'),(13.9,alt),(10.4,'#dec691'),(9.75,'#88694c'),(9.1,base)]:
            circle(r,c)
        for j in range(16):
            turn(22.5*j,0,-12.15)
            path('M-2.34 -1.33 L2.34 -1.33 L0 1.5Z','#e6d7b3' if j%2 else '#b69a63')
            close()
        if i%3==0:
            for j in range(8):
                turn(45*j)
                path('M0 -8.1 L1.8 -3.75 L0 -1.4 L-1.8 -3.75Z','#d2ba82')
                close()
            circle(1.7,'#e1cda4')
        close()
        turn(i*10+5,0,-333.45)
        path('M0 -15.9 L11.2 0 L0 15.9 L-11.2 0Z','#d7c8a7','#7c6145',.78)
        path('M0 -12 L8.4 0 L0 12 L-8.4 0Z',alt,'#4a3732',.76)
        path('M0 -8 L3 -2 L6 0 L3 2 L0 8 L-3 2 L-6 0 L-3 -2Z','#b69463')
        close()

def outer(append,fmt,path,turn,close,circle,stripe,use):
    # Alternate shell and cypress grounds. Four wine-red paths lead to the
    # two service doors and the ablution / conversation alcoves.
    def sector(lo,hi,r,R):
        def pt(a,r):
            return f'{fmt(r*sin(a*pi/180))} {fmt(-r*cos(a*pi/180))}'
        return f'M{pt(lo,r)} A{r} {r} 0 0 1 {pt(hi,r)} L{pt(hi,R)} A{R} {R} 0 0 0 {pt(lo,R)}Z'
    def braid(lo,hi,y,n,m):
        for i in range(n):
            turn(lo+(hi-lo)*(i+.5)/n,0,-y,m)
            use('runner')
            close()
    for mid in [0,90,180,270]:
        # The altar and entry share a warmer, lighter field than the flanks.
        green=mid%180!=0
        base='#38534d' if green else '#b29770'
        line='#263f3e' if green else '#917149'
        silk='#97865c' if green else '#d7bb8c'
        highlight='#b3976c' if green else '#eed3a1'
        seed='#8a4840' if green else '#7a3832'
        turn(mid)
        for a,c in [(45,'#3a2625'),(44.7,'#b28a54'),(44.3,'#83323a'),(40.1,'#572329'),(39.7,'#b49a71'),(39.35,'#292c2b'),(38.8,line),(37.1,silk),(36.9,base)]:
            path(sector(-a,a,350,692),c)
        for idx in range(9):
            for j in range(4):
                angle=-32+idx*8
                turn(angle,0,-403-j*75,.53+j*.095)
                use('oat' if not green else 'deep',scale=.95)
                close()
        # Tone-on-tone damask, under a separate scrolling border and corner knots.
        append('<g opacity=".79">')
        path(sector(-37,37,359,685),base)
        close()
        for y,c,w in [(375,line,28),(371,silk,1),(385,silk,1.45),(391,line,1.15),(657,line,2)]:
            path(sector(-39,39,y-w*.5,y+w*.5),c)
        braid(-37,37,377,16,.76)
        for sign in (-1,1):
            turn(38.25*sign)
            for k in range(12):
                use('runner',0,-397-k*25,.615,90*sign)
            close()
            turn(33.8*sign,0,-412,.84)
            use('knot',scale=1.38)
            for x in [-1,1]:
                turn(90+90*x)
                path('M0 -11 C-5 -16 -7 -27 0 -37 Q9 -26 0 -11Z',line,highlight,.8)
                path('M0 -14 Q6 -22 0 -32 Q-5 -24 0 -14Z',silk)
                close()
            close()
        # Ivory cartouches enclosed by two dark threads, always
        # centred on the bay rather than on the nearest piece of furniture.
        for k in range(7):
            turn(-30+10*k,0,-463 if k%2 else -481,.85 if k%2 else .66)
            path('M0 -62 C4 -31 36 -37 38 0 C36 37 4 31 0 62 C-4 31 -36 37 -38 0 C-36 -37 -4 -31 0 -62Z',line,silk,1.4)
            path('M0 -50 C5 -29 32 -28 32 0 C32 28 5 29 0 50 C-5 29 -32 28 -32 0 C-32 -28 -5 -29 0 -50Z',base,silk,.84)
            for half in (0,180):
                turn(half)
                path('M0 0 Q-22 0 -22 -13 Q-11 -12 -6 -9 Q-15 -25 0 -37 Q14 -26 6 -9 Q18 -15 22 -13 Q17 -2 0 0Z',silk,line,1.12)
                path('M0 -8 C-6 -15 -7 -24 0 -29 Q9 -22 0 -8Z',seed,highlight,.9)
                path('M-27 3 Q-24 17 -10 24 Q-25 21 -29 13Z',highlight)
                close()
            circle(5,seed,highlight,1.6)
            close()
        # Each uninterrupted crimson runner has an embroidered centreline.
        turn(45)
        for j in range(8):
            turn(0,0,-382-j*40,.76)
            use('runner',a=90)
            use('knot',scale=.8)
            close()
        close()
        close()

def platform(src,svg,png):
    # Smaller repeat scale on the dais so that the three steps have
    # the same physical weaving density as the approach.
    import subprocess
    defs=src.split('</defs>')[0].split('<defs>')[1]
    data=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="2048" height="2048" viewBox="-250 -250 500 500">','<defs>',defs,'</defs>','<rect x="-250" y="-250" width="500" height="500" fill="#702431"/>']
    for j in range(6):
        count=max(4,6+j*6)
        for i in range(count):
            data.append(f'<use xlink:href="#deep" transform="rotate({360*(i+.5*(j%2))/count}) translate(0 {-18-34*j}) scale(.394 .31)" opacity=".32"/>')
    for radius,w,c in [(232,25,'#45212a'),(227,10,'#742733'),(241,1.8,'#c79561'),(237,1.1,'#ad6e4e'),(221,2.4,'#bd895d'),(216,1.1,'#c49364'),(211,.84,'#ae754e')]:
        data.append(f'<circle r="{radius}" stroke="{c}" stroke-width="{w}" fill="none"/>')
    for i in range(56):
        data.append(f'<g transform="rotate({360*i/56}) translate(0 -229.2)"><use xlink:href="#runner" transform="scale(.654 .91)"/><use xlink:href="#knot" transform="translate(12.85,0) scale(.62)"/></g>')
    for i in range(40):
        data.append(f'<use xlink:href="#rosepip" transform="rotate({360*i/40}) translate(0 -201) scale(.427)"/>')
    data.append('</svg>')
    svg.write_bytes(('\n'.join(data)+'\n').encode('utf8'))
    node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    task="require(process.argv[1]+'/node_modules/sharp')(process.argv[2]).removeAlpha().png().toFile(process.argv[3])"
    subprocess.run([str(node/'bin/node.exe'),'-e',task,str(node),str(svg),str(png)],check=True)
