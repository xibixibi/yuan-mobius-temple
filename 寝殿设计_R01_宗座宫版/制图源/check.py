"""Read-only checks for catalogue pages, member extents, sources and targets."""
from book import *
from pypdf import PdfReader
import numpy as np,re
assert len(assets)==89 and len(pat)==18
assert set(pat)=={i for a in assets.values() for i in a['patterns']}
assert all(pk in assets[z]['patterns'] for pk,z in targets.items())
for k,q in assets.items():
 assert q['edition'].endswith('REV 04') and q['name'] and q['ref']
 assert q['code']==k and plans[k]==(q['patterns'],q['placement'])
 assert q['minZ']>=0 and 3<=len(q['parts'])<=8
 assert Image.open(base/'图册'/(k+'.png')).size==(2560,2592)
 for i,p in enumerate(q['parts']):
  assert i+1==p['id'] and np.max(abs(np.array(p['maximum'])-np.array(p['minimum'])-np.array(p['size'])))<.015
 lo=np.min([p['minimum'] for p in q['parts']],axis=0)
 hi=np.max([p['maximum'] for p in q['parts']],axis=0)
 assert np.max(abs(hi-lo-q['size']))<.015
 assert 'REV 03' not in str(q)
 for a in q['ref']+q['patternSources']:assert meta(a)['isPublicDomain'] and (base/'馆藏'/(a+'.jpg')).exists()
for k,p in pat.items():
 ET.parse(out/(k+'.svg'))
 assert Image.open(out/(k+'.png')).size==(1800,900)
for doc in base.glob('*.md'):
 for path in re.findall(r'\]\(([^)]+)\)',doc.read_text('utf-8-sig')):
  if not path.startswith(('http','#')):assert (doc.parent/path).exists(),(doc.name,path)
for fn in ['宗座宫版_全套设计图册.pdf','宗座宫版_纹样与工艺.pdf']:
 f=PdfReader(str(base/fn))
 n=110 if '全套' in fn else 15
 entries=list(pages())[:n]
 assert len(f.pages)==len(f.outline)==n
 targetids={pg.indirect_reference.idnum:k[0] for pg,k in zip(f.pages,entries)}
 ni=ne=0
 for j,(pg,row) in enumerate(zip(f.pages,entries)):
  assert len(pg.images)==1
  assert f.get_destination_page_number(f.outline[j])==j and row[2]==f.outline[j].title
  actual=[]
  for x in pg['/Annots']:
   q=x.get_object()
   if '/Dest' in q:
    dest=targetids[q['/Dest'][0].idnum];ni+=1
   else:
    dest=q['/A']['/URI'];ne+=1;assert dest.startswith('https://')
   actual.append(dest)
  expected=[tg for box,tg in row[-1] if tg in targetids.values() or tg.startswith('https://')]
  assert actual[:len(expected)]==expected,(j,expected,actual)
 print(fn,n,'pages',ni,'internal links',ne,'external links',round((base/fn).stat().st_size/1e6,1),'MB')
print('OK',len(assets),'items',sum(len(q['parts']) for q in assets.values()),'groups')
