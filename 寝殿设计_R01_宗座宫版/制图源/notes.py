from book import *
from collections import defaultdict
refs=defaultdict(list)
for k,info in pat.items():refs[info['ref']].append(k)
for k,q in assets.items():
 for n in q['ref']:refs[n].append(k)
def link(n):
 m=meta(n)
 return f"[Met {m['accessionNumber']}]({m['objectURL']})"
def dest(k):
 return f'[{k}](纹样/{k}.svg)' if k in pat else f'[{k}](图册/{k}.png)'
entries=['# 馆藏与图像索引','图册直接采用 '+str(len(refs))+' 条大都会艺术博物馆馆藏记录。点藏号查原始资料，点缩略图打开本地公版图片，点用途编号返回本作彩样或技术图。资料夹另保留五件首版的比较材料，未计入本版直接使用的藏品。跨期参考和其他机构的补充来源见[美术与验收标准](美术与验收标准.md)。','| 原件 | 藏号与品名 | 年代与材质 | 出现在 |','| --- | --- | --- | --- |']
for n,ids in refs.items():
 m=meta(n)
 desc=m['title'].replace('|',' / ')
 entries.append(f"""| [<img src="馆藏/{n}.jpg" width="92" alt="{n}">](馆藏/{n}.jpg) | {link(n)} <br>{desc} | {m['objectDate']} <br>{m['medium'].replace(';',',')} | {' '.join(dest(k) for k in ids)} |""")
(base/'馆藏索引.md').write_text('\n\n'.join(entries[:2])+'\n\n'+'\n'.join(entries[2:])+'\n','utf8')
pg={k:i+1 for i,(k,*rest) in enumerate(pages())}
prompts=['# 逐件设计说明　/　宗座宫版 REV 04','配套[美术与验收标准](美术与验收标准.md)与[图册](宗座宫版_全套设计图册.pdf)。毫米制，以下外包包含伸出件。分组既含木构件、纺织物等实物，也含织纹与浅雕等工艺层。整件、附件和替换件之间的关系见标准。','前视朝 −Y，右为 +X，上为 +Z。胡桃木为主，浅枫与梨木区分受光面。旧茜红绒、石蓝锦和原色亚麻分区。银器以暗錾和锤痕显形，旧铜给常握的小件。装饰服从构件边界。所有文字和剧情标记沿用原稿。']
changes=['# 宗座宫版修订对照','按原册编号一一对照。尺寸为图示摆放状态下的最大宽、深、高，单位毫米，精度 0.1。束帘、被褥和织巾的摆放姿态改变也会影响外包。墙饰含挂杆。这里列的是设计差异，未回写关卡。','[全册](宗座宫版_全套设计图册.pdf)　[逐件说明](逐件设计说明.md)　[美术与验收标准](美术与验收标准.md)']
def size(q):return ' × '.join(map(num,q['size']))
for g,title in cats.items():
 prompts.append('## '+title)
 changes+=['## '+title,'| 图纸 | 原版 | 宗座宫版 | 原外包 → 新外包 | 本次取舍 |','| --- | --- | --- | --- | --- |']
 group=[]
 for k,q in assets.items():
  if k[0]!=g:continue
  prompts+=[f"### {k}　{q['name']}　/　全册第 {pg[k]} 页", f"[三视与拆解](图册/{k}.png)　[部件与尺寸](图册/{k}.json)　"+'　'.join(link(n) for n in q['ref'])]
  prompts += [f"外包 {dims(q)}。{q['look']}{q['tech']}",'图中分组依次为 '+'、'.join(str(p['id'])+' '+p['name'] for p in q['parts'])+'。', f"**实物取法**　{q['learn']}。　**寝殿改编**　{q['change']}。",q['placement']]
  for pk in q['patterns']:
   info=pat[pk]
   prompts+=[f"配套彩样 {dest(pk)} {info['name']}，取法见 {link(info['ref'])}。{info['learn']}"]
  if k in ('F06','F21'):prompts+=['凸面镜另据 [NG186](https://www.nationalgallery.org.uk/paintings/jan-van-eyck-the-arnolfini-portrait)。F06 与 F21 使用同一面镜。']
  oldfile=base.parent/'寝殿设计_R01'/'图册'/(k+'.json')
  if oldfile.exists():
   old=json.loads(oldfile.read_text('utf8'))
   dim=size(q)+'（相同）' if size(q)==size(old) else size(old)+'<br>→ '+size(q)
   group.append(f"| {dest(k)}　{len(q['parts'])}组 | {old['name']} | {q['name']} | {dim} | {q['change']} |")
 if group:
  changes.append(chr(10).join(group))
(base/'逐件设计说明.md').write_text(chr(10).join(chr(10)+s for s in prompts).strip()+chr(10),'utf8')
if oldfile.exists():
 chunks=[]
 for s in changes:
  if s.startswith('|') and chunks and chunks[-1].startswith('|'):chunks[-1]+=chr(10)+s
  else:chunks.append(s)
 (base/'修订对照.md').write_text((chr(10)*2).join(chunks)+chr(10),'utf8')
print(len(refs),'records',len(assets),'plates',sum(len(q['parts']) for q in assets.values()),'groups')
