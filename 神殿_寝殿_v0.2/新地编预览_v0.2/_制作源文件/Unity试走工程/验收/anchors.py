"""Read art-layer cameras in Blender axes and emit a small external shot list for Player QA."""
from pathlib import Path
from argparse import ArgumentParser
import json, math,csv

def vector(v):
    x,y,z=map(float,v)
    assert all(math.isfinite(n) and abs(n)<1000 for n in [x,y,z])
    return x,z,y

def generate(root,out):
    names={f'R{n:02}' for n in range(2,16) if n!=6}
    sets=[]
    for group,kind in [('71','Tissue'),('70','Witness')]:
        it=root.glob(group+'_*/镜头.json')
        src=next(it)
        assert next(it,None) is None
        rows=json.loads(src.read_text('utf-8-sig'))
        assert set(rows)==names,(kind,set(rows)^names)
        sets.append((kind,rows))
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['room','view','ex','ey','ez','ax','ay','az','vfov','title'])
        for room in sorted(names):
            for kind,rows in sets:
                r=rows[room]
                e,a=vector(r['eye']),vector(r['aim'])
                vf=float(r['vfov'])
                assert 5<=vf<=120 and .12<math.dist(e,a)<45,(room,kind)
                t=r['title'].replace(',','，').replace('"','').replace('\n','').strip()
                assert t and '\r' not in t
                w.writerow([room,kind,*e,*a,vf,t])
    print('Validated',2*len(names),'variant camera labels and poses in',out)
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--art',type=Path,default=Path(__file__).resolve().parents[2]/'环境美术')
    a=p.parse_args()
    generate(a.art,a.out)
