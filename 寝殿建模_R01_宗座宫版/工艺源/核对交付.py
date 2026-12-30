from pathlib import Path as p
from PIL import Image
import json,re
g=json.loads(p('网格复检.json').read_text(encoding='utf8'));b=json.loads(p('源稿复检.json').read_text(encoding='utf8'))
assert len(g)==89 and set(g)==set(b)
for c,r in g.items():
 d=p(c)
 m=json.loads((d/'检查.json').read_text(encoding='utf8'))
 assert r['tri']==m['triangles'] and not any(r[k] for k in ['tiny','dup','zeroUV','normals','negative','nonfinite']) and r['embedded'],c
 card=json.loads((p('../寝殿设计_R01_宗座宫版/图册')/(c+'.json')).read_text(encoding='utf-8-sig'))
 assert [round(x,2) for x in r['mm']]==card['size'] and abs(r['base'])<.001,c
 assert not b[c]['broken'] and not b[c]['absolute'] and not b[c]['missingUV'],c
 for v in ['全貌','正','右','俯','侧光']:assert (d/(v+'.png')).is_file()
for item in re.findall(r'\]\(([^)]+)\)',p('交验清单.md').read_text(encoding='utf8')):assert p(item).exists(),item
for im in p('.').rglob('*.png'):Image.open(im).verify()
print(len(g),sum(r['tri'] for r in g.values()),max(r['err'] for r in g.values()),len(list(p('.').glob('???/*.png'))),len(list(p('配套').glob('*.png'))))
for s in 'FDSLPB':print(s,sum(c.startswith(s) for c in g))
