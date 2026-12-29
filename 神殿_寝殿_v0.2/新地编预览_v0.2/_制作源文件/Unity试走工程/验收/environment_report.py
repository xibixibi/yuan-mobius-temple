"""Read-only extraction of the final, version-matched QA tables for a portable review."""
from pathlib import Path
import csv,statistics,json,html,re,sys,math
from html import escape as h
from collections import defaultdict
R=Path(sys.argv[1]).resolve()
Q=R/'验收'
def read(f):return json.loads((Q/f).read_text(encoding='utf-8-sig'))
def rows(f):
    with (Q/f).open(encoding='utf-8-sig',newline='') as st:return list(csv.DictReader(st))
def tag(url,label):
    return '<a href="'+h(url,quote=True)+'">'+h(label)+'</a>'
def files(url):
    assert (R/url).is_file(),url
    return url
def shot(file,caption,cls=''):
    url=files(file)
    return f'<figure class="{cls}"><a href="{url}"><img src="{url}" alt="{h(caption)}" loading="lazy"></a><figcaption>{h(caption)}</figcaption></figure>'
def find(folder,name):
    found=list((R/folder).glob(name))
    assert len(found)==1,(folder,name,len(found))
    return found[0].relative_to(R).as_posix()
def table(head,entries):
    return ('<div class="scroll"><table><thead><tr>'+''.join('<th>'+q+'</th>' for q in head)+'</tr></thead><tbody>'+
            ''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in line)+'</tr>' for line in entries)+'</tbody></table></div>')
def title(n,heading):
    return '<h2 id="ch'+str(n)+'"><span>0'+str(n)+'</span> '+heading+'</h2>'
def gallery(num,mode='split',label='拖动对照',extra=''):
    return tag('环境图录.html#r='+str(num)+'&m='+mode+extra,label)
def sec(t):return f'{t/1000:.2f} 秒' if t>=1000 else f'{t:.1f} ms'
def rounded(v):return f'{float(v):.1f}'
rooms='寝殿 净足所 长楼梯间 餐厅 授课厅 神位与赐福厅 大楼梯间 中枢大厅 厨房 石阶间 杂役院 奉献库 水闸室 排水暗渠 历代墓窖'.split()
package=read('构建标识.json')
seats=read('座席/checks.json')
art=read('终审.json')
stat=read('画面统计.json')
door=read('门槛复核.json')
perf=read('性能统计.json')
clips=read('影片复核.json')
p=perf['profiles']
if (Q/'单次_repeat.json').exists():p.update(read('单次_repeat.json')['profiles'])
if (Q/'单次_repeatFsr.json').exists():p.update(read('单次_repeatFsr.json')['profiles'])
motion=read('试走统计.json')
replay=motion['routes']
d4=rows('双面污染动态.csv')
points=rows('通行/site.csv')
ceil=rows('建筑/抬头检查.csv')
photos=rows('实测数据/album/measure.csv')
topology=rows('EnvironmentTopology.csv')
assert len(photos)==300 and len({z['name'] for z in photos})==300
assert all(int(z['expected'])==int(z['imported']) for z in topology)
assert len(art["rooms"])==15
assert len(art['rooms'][0]['scores'])==8
assert all(len(z['scores'])==8 and all(0<=i<=cap for i,cap in zip(z['scores'],(20,20,15,10,10,10,10,5))) for z in art['rooms'])
mark=[sum(z['scores']) for z in art['rooms']]
ticks=sum(int(z['rays']) for z in ceil)
stillfail=[name for name,x in p.items() if x['steady']['low1']<60 or x['scenes_under_60'] or x['steady']['p99']>1000/60]
movefail=[name for name,x in replay.items() if x['motion']['low1']<60 or x['motion']['p99']>1000/60]
ledger=(Q/'回归结果.txt').read_text('utf-8-sig')
performance_ok=not stillfail and not movefail and 'FAIL' not in ledger
tone='通过' if performance_ok and min(mark)>=90 and not art['blockers'] else '保留意见'
rawdata=(R/'图录数据.js').read_text('utf-8').strip()
album=json.loads(rawdata.removeprefix("const album=").removesuffix(";"))
details=sum(len(album[k]) for k in ('close','clay','detail'))
video=clips['film']
guide=clips['guide']
def values(txt,caption):
    return '<div class="stat"><strong>'+txt+'</strong><small>'+caption+'</small></div>'
doc=['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>圆与莫比乌斯环 · 环境审阅</title>','<style>',(Path(__file__).with_name('环境验收.css')).read_text(encoding='utf-8'),'</style></head><body>']
doc.append(f'''<header><div class="eyebrow">YUAN &nbsp; / &nbsp; WORLD ART &nbsp; / &nbsp; V0.2</div>
<h1>圆与莫比乌斯环</h1><p>神殿环境重制　·　实机审阅与验收</p>
<nav>{gallery(1,'split','打开环境图录')} {tag(files('神殿巡礼.mp4'),'观看实机漫游')} {tag(files('操作示范.mp4'),'查看操作演示')} {tag(files('使用说明.txt'),'试玩说明')}</nav></header>''')
doc.append('<main><div class="nav">'+ ' '.join(tag('#ch'+str(i),t) for i,t in enumerate(('','结论','两间样板','逐房复核','双面与污染','通行与照明','性能','资产与来源')) if i)+'</div>')
doc.append(title(1,'本轮结论'))
doc.append(f'''<div class="card"><div class="eyebrow">WINDOWS　×　UNITY 6000.6.12f1</div><h3>内部验收　{tone}</h3>
<p>{h(art['verdict'])}</p>
<p>本次交付沿用通过审核的 V0.2 试走工程，保留原有机关与路线。范围限于环境美术、照明和试走检查。守卫、仪轨玩法与完整游戏循环仍留在后续阶段。</p></div>''')
doc.append('<div class="grid stats">'+values(f'{statistics.mean(mark):.1f}','独立美术均分 · 每房目标 90')+values(f'{len(photos)}','原生实拍 · 另有旧版对照')+values(str(details),'近景、灰模与状态图')+values(str(len(points)),'角色接近测试')+'</div>')
doc.append(f'''<p>先打开「Windows试玩」内的<b>圆与莫比乌斯环_环境重制.exe</b>。单击画面后用鼠标抬头看穹顶。按 6 看赐福厅，按 F1 切清晨与深夜，按 T 翻面。想看同一机位的变化，按 F4 或打开环境图录。</p>
<p>试玩包内的运行库与数据目录需要放在一起。使用压缩包时先完整解压。额外四倍抗锯齿入口可用于看穹顶细金线，以下性能成绩均按默认设置采集。</p>''')
if art['blockers']:doc.append('<h3>仍需处理</h3><ul>'+''.join('<li>'+h(s)+'</li>' for s in art['blockers'])+'</ul>')
doc.append(title(2,'两间样板'))
doc.append('<h3>寝殿 · 封闭穹顶与日用痕迹</h3><div class="grid pair">'+shot('重制前/R01_Night_A_D0_Q3.jpg','灯光版 · 夜间正面')+shot('高清实机/R01_Night_A_D0_Q3.jpg','本次重制 · 同一视角')+'</div>')
doc.append(f'<p>八个肋间分区分别接收宗教画、金线与灰泥。仰视中心是玻璃与骨架封闭的天窗，下方铜栅保持通透。床柱、绳结、受压枕芯和柜内刻痕可近观。{gallery(1,"close","查看寝殿细部")}</p>')
doc.append('<div class="grid trio">'+shot(find('专项','R01_*_Fresco07to08_Dawn_A_D0.jpg'),'第七、八幅穹画')+shot(find('专项','R01_*_PillowEast_Dawn_A_D0.jpg'),'枕心、滚边与绳结')+shot(find('专项','R01_*_EscutcheonWest_Dawn_A_D0.jpg'),'柜门铜环与刻线')+'</div>')
doc.append('<h3>神位与赐福厅 · 从座位看向祭台</h3><div class="grid pair">'+shot('重制前/R06_Dawn_A_D0_Q3.jpg','灯光版 · 清晨正面')+shot('高清实机/R06_Dawn_A_D0_Q3.jpg','本次重制 · 同一视角')+'</div>')
layout=seats['layout']
doc.append(f'''<p>二十张会众长椅面向神位，前方两组双联唱诗席相向排列，两把独立礼仪椅向内偏转。普通席前缘 {layout['front_nominal_m']*1000:.0f} mm，座深 {layout['seat_depth_m']*1000:.0f} mm，靠背后倾 {layout['lean_back_deg']}°，中间通道净宽 {layout['mid_aisle_m']:.3f} m。用 1.60、1.75、1.90 m 三种尺寸人偶检查 {seats['samples']} 个姿态样本。姿态检查服务于模型尺度，未添加坐下动作。{tag('验收/座席/checks.json','查看测量记录')}</p>''')
doc.append('<div class="grid trio">'+''.join(shot(z.relative_to(R).as_posix(),c) for z,c in zip(sorted((Q/'座席').glob('*.png')),['座席全貌','坐姿与起身','平面排距','榫接和跪垫','跪姿校核','祈愿位置']))+'</div>')

doc.append(title(3,'逐房复核'))
doc.append('<p>'+tag('美术终审.md','逐项终审和原图证据')+'　'+tag('验收/美术评审原稿/World11_终审.md','上轮评审记录')+'</p>')
doc.append('''<p>各房等权。八项依次是建筑、模型、材质、陈设、叙事、灯光、世界观与细节。满分分别为 20、20、15、10、10、10、10 和 5。分数记录本轮独立审查意见，由制作方另行验收技术条件。90 分为内部美术通过线，95 分为提升目标。</p>''')
cells=[]
for i,(room,z) in enumerate(zip(rooms,art['rooms']),1):
    cells.append([gallery(i,'split',f'{i:02}　{room}'),*z['scores'],f'<b>{sum(z["scores"])}</b>'])
doc.append(table(['重制对照','建筑','模型','材质','陈设','叙事','灯光','世界观','细节','总分'],cells))
doc.append('<div class="grid trio">')
for i,(room,z) in enumerate(zip(rooms,art['rooms']),1):
    url='环境图录.html#r='+str(i)+'&m=close'
    doc.append(f'<article><a href="{url}"><img src="缩略/{i:02}.jpg" loading="lazy" alt="{h(room)}"></a><h4>{i:02} · {room}</h4><p>{h(z["note"])}</p><div class="links">'+gallery(i,'close','近看')+'　'+gallery(i,'clay','灰模')+'　'+gallery(i,'scene','夜景反面','&h=Night&f=B&d=4')+'</div></article>')
doc.append('</div>')
doc.append('<h3>修复记录</h3>')
doc.append(table(['部位','上一版发现的问题','同机位复核'],[
 ['寝殿','上方可直接见天，夜窗过亮',tag(find('细部','R01_*_Dome_Night_A_D0.jpg'),'封闭穹顶')+'　'+tag(find('细部','R01_*_Lancet_Night_A_D0.jpg'),'夜窗')],
 ['赐福厅','会众座席朝向难读，侧厅过暗，祭台火焰晕染过强',tag(find('专项','R06_*_ChairsAndDoor_Dawn_A_D0.jpg'),'座板朝向')+'　'+tag(find('专项','R06_*_Shrift_Night_A_D0.jpg'),'告解亭')+'　'+tag(find('专项','R06_*_AltarEdge_Dawn_B_D0.jpg'),'烛台')],
 ['餐厅','白布和绣线从桌旗转折处穿出',tag(find('专项','R04_*_RunnerHem_Dawn_A_D0.jpg'),'近端')+'　'+tag(find('专项','R04_*_RunnerFar_Dawn_A_D0.jpg'),'远端')],
 ['排水暗渠','提灯与石座承托不足，暗部开龛和栅门难分',tag(find('专项','R14_*_Bail_Dawn_A_D0.jpg'),'吊耳')+'　'+tag(find('专项','R14_*_Alcove_Night_A_D0.jpg'),'开龛')+'　'+tag(find('专项','R14_*_Alcove_Night_B_D0.jpg'),'栅门')],
 ['历代墓窖','柱头托座下沿有三角形黑斑',tag(find('专项','R15_*_Newel_Dawn_A_D0.jpg'),'石托收边')]]))
# Each pair is a separate in-engine exposure at an identical pose.
refinement=[
    ('专项','R01_07_PillowEast_Dawn_A_D0','枕芯受力'),('细部','R02_01_PoolEdge_Dawn_A_D0','池沿与水深'),
    ('细部','R03_02_Sedan_Dawn_A_D0','束带与垂帘'),('细部','R04_02_Hearth_Night_A_D0','炉内火舌'),
    ('细部','R05_00_Studio_Dawn_A_D0','窗间桁架'),('专项','R06_11_StoneHands_Dawn_A_D0','手指与掌侧'),
    ('细部','R07_01_Spiral_Night_A_D0','旋梯金边'),('细部','R08_00_Studio_Dawn_A_D0','吊灯与钟盘'),
    ('细部','R09_02_Prep_Dawn_A_D0','案板与面包'),('细部','R10_01_Stairwell_Night_B_D4','反面首阶'),
    ('细部','R11_01_Well_Dawn_A_D0','井壁砌石'),('细部','R12_01_Shoes_Night_A_D0','供鞋缝线'),
    ('细部','R13_02_Spillway_Dawn_A_D0','落水与泡沫'),('专项','R14_04_Bail_Dawn_A_D0','提灯握把'),
    ('专项','R15_00_Newel_Dawn_A_D0','旋梯背墙')]
if (Q/'开发批次/返工前').is_dir():
    doc.append('<h3>精修前后 · 同镜头复核</h3><p>以下只比较最近一次返工。展开任一房间，点图片看原始实机截图。更早的灯光版可在环境图录中拖动对照。</p>')
    for name,(sub,key,topic) in zip(rooms,refinement):
        before='验收/开发批次/返工前/'+key+'.jpg'
        after=sub+'/'+key+'.jpg'
        doc.append('<details><summary>'+name+'　·　'+topic+'</summary><div class="grid pair">'+shot(before,'返工前')+shot(after,'精修版')+'</div></details>')
doc.append(title(4,'双面与污染'))
motion4=[float(z['time_excess_pct']) for z in d4 if z['soil']=='4']
doc.append(f'''<p>十五间房，每房两个面、五档污染、两种时段。300 张全幅图片全部采用 2560 × 1600 的同房固定视角。对应旧版各有一张照片。翻面改变仪式性图案与局部空间关系，污染从积灰、染色发展到裂隙、筋膜与脉动，幅度最高为局部活体组织。</p>
<p>夜间每房另取两个观察点，比较第 4 秒与第 5.5 秒。两面共 {len(motion4)} 组 D4 样本，扣除基准变化后，额外变化像素中位数为 {statistics.median(motion4):.2f}%。这是画面差异量，不代表组织面积。{tag('验收/双面污染动态.csv','逐点数据')}</p>''')
doc.append('<div class="grid pair">'+''.join(shot(f'高清实机/R01_Night_{f}_D{d}_Q3.jpg',t) for f,d,t in [('A',0,'正面 · D0'),('B',0,'反面 · D0'),('A',4,'正面 · D4'),('B',4,'反面 · D4')])+'</div>')
doc.append(title(5,'通行、建筑与照明'))
doc.append('<div class="grid stats">'+values('30','正反面落脚点')+values('18','原有试走路线')+values(f'{door["shots"]:,}','过门与下行实拍')+values(f'{ticks:,}','向上检测射线')+'</div>')
doc.append(f'''<p>{len(points)} 处角色接近测试全部抵达判定范围。门闩未开启时，通往出口的门会挡住玩家。连续检查 {door['frames']:,} 对相邻画面和 {len(door['stairs'])} 段下行过程，另有 {stat['doors']} 对门槛同机位对照、{stat['letters']} 张告示图及 319 项操作检查。</p>
<p>穹顶检查取 {len(ceil)} 个采样位置。杂役院保留设计中的露天部分，彩绘玻璃与寝殿中央玻璃天窗计入建筑封闭面。采样结果与灰模、实机近景联合使用，无法覆盖玩家在飞行模式下的任意视点。</p>
<p>每房四个点光位置，加手持灯最多五个，最大半径 {max(float(r['range']) for r in photos):g} 米。没有定向光。极高档记录的阴影图集为 {photos[0]['shadowAtlas']}，单面阴影档位为 {photos[0]['shadowTier']}，启用软阴影、环境光遮蔽与 GGX 反射预滤波。净足所、水闸室和排水暗渠另用平面反射。</p>
<p>{tag('验收/回归结果.txt','回归记录')}　{tag('验收/通行/site.csv','接近检查')}　{tag('验收/建筑/抬头检查.csv','封闭采样')}　{tag('验收/门槛复核.json','连续过门')}　{tag('验收/实测数据/album/measure.csv','渲染条件')}</p>''')
doc.append(title(6,'性能实测'))
doc.append('<p>RTX 5070 Laptop GPU · Windows · Direct3D 12 · 2560 × 1600。关闭垂直同步和帧率上限。默认极高档为原生分辨率和高品质 SMAA。FSR 组的内部渲染比例为 77%，单列供比较。1% Low 取最慢百分之一帧的平均耗时再换算成帧率。</p>')
def line(name,x):return [h(name),f"{x['samples']:,}",rounded(x['avg']),rounded(x['low1']),f"{x['p99']:.2f}",sec(x['max']),f"{x['over60']:,}"]
header=['采样','帧数','平均 FPS','1% Low','P99 ms','最长帧','超 16.67 ms']
doc.append('<h3>固定镜头 · 每个场景预热 30 帧后取 200 帧</h3>')
doc.append(table(header,[line(label,p[key]['steady']) for key,label in [('native','原生极高'),('repeat','原生复测'),('fsr','FSR 极高'),('repeatFsr','FSR 复测'),('q2','原生高'),('q1','原生中'),('q0','原生低')] if key in p]))
doc.append('<h3>连续试走 · 每组六段路线，包含进门后的画面</h3>')
doc.append(table(header,[line(label,replay[key]['motion']) for key,label in [('moveA','深夜正面'),('moveB','深夜反面持灯'),('sunA','清晨正面步行'),('sunB','清晨反面持灯'),('moveFsr','深夜反面持灯 FSR')]]))
native=p['native'];v=perf['hardware']['native']
doc.append(f'''<p>原生极高的 300 个状态中，平均帧率低于 60 的有 {native['scenes_under_60']} 个，各自 1% Low 低于 60 的有 {native['scenes_low1_under_60']} 个。最慢场景为 {tag('高清实机/'+native['slowest']['image']+'_Q3.jpg',native['slowest']['image'])}，平均 {rounded(native['slowest']['value'])} 帧。整组 1% Low 与单个场景、单帧最低值分开统计。</p>
<p>原生首轮记录的 CPU / GPU 平均耗时为 {native['cpu_ms']:.2f} / {native['gpu_ms']:.2f} ms。应用专用显存峰值 {rounded(v['dedicated'])} MiB，系统共享显存峰值 {rounded(v['shared'])} MiB。45 次房间跳转单独记录，去除首次启动后 P99 为 {motion['switches']['p99']:.2f} ms，最长帧为 {sec(motion['switches']['max'])}。</p>''')

doc.append('<h3>按房间复核原生极高</h3>')
doc.append(table(header,[line(f'{i+1:02} {name}',native['rooms'][f'R{i+1:02}']) for i,name in enumerate(rooms)]))
doc.append('<p>'+h(art['performance'])+'</p><p>迭代期间的早期行走批次曾出现约 4.31 秒的单帧停顿。当时系统可用内存很低，无法仅凭这一条记录确定原因。这个批次在关闭新增静态网格的运行时可读副本前采集，独立列入历史记录。'+tag('验收/开发批次/说明.txt','查看历史测试与条件')+'</p>')
doc.append('<p>'+tag('验收/性能统计.json','性能汇总')+'　'+tag('验收/试走统计.json','试走与切换')+'　'+tag('验收/逐房帧率.csv','逐房明细')+'　'+tag('验收/实测数据/native/summary.csv','原生 300 状态')+'</p>')
doc.append(title(7,'工程、资产与来源'))
doc.append(f'''<p>本地分支 <code>level-environment-v0.2</code> 从灯光版 <code>9c9008e</code> 创建。美术层 {len(package['modules'])} 个，共 {package['meshes']:,} 个高模实例和 {package['lod']:,} 组距离分级。新高模合计 {package['triangles']:,} 个三角面，包含互斥状态与重复实例，和单帧渲染量不同。加入 {package['boxes']} 个接触盒。原作业目录与其他分支保留。</p>
<p>Unity 工程、Blender 5.3.1 总装及材质构件库均在「工程」目录。可用工程压缩包独立保存。{tag('工程/打开工程.md','打开工程说明')}　{tag('验收/EnvironmentTopology.csv','导入逐件核对')}　{tag('验收/构建标识.json','构建标识')}</p>
<p>实机漫游共 {video['decoded']:,} 帧，操作示范共 {guide['decoded']:,} 帧。两段均为游戏内采集的无声 1080p 视频，按每秒 60 帧输出。影片的帧率与实时性能分开记录。{tag('验收/影片复核.json','解码与原帧复核')}</p>''')
fresco=read('作品来源/Fresco.json')
mats=read('作品来源/Sources.json')
doc.append('<h3>寝殿穹画</h3><p>八幅画均取自大都会艺术博物馆的馆藏，作者为 Giovanni di Paolo。原作标为公共领域，开放数字图像按 CC0 记录。画面在游戏内按比例映射至曲面并叠加灰泥与旧损。保留完整画幅，可单独换画。</p>')
doc.append(table(['区域','馆藏题名','年代','馆藏号'],[[f'{i:02}',tag(z['collection']['record_url'],z['title']),h(z['collection']['date']),h(z['collection']['accession'])] for i,z in enumerate(fresco['files'],1)]))
doc.append('<h3>扫描材质</h3><p>六组 Poly Haven 材质采用 CC0。下列馆藏与材质原站链接需要联网，实机、图录和本报告可以离线查看。</p><p>'+'　'.join(tag(m['page'],m['asset']) for m in mats)+'</p>')
doc.append('<p>'+tag('验收/作品来源/Fresco.json','馆藏与授权记录')+'　'+tag('验收/作品来源/Sources.json','材质来源记录')+'　'+tag('验收/Windows文件.sha256','试玩文件校验')+'　'+tag('验收/源工程文件.sha256','源文件校验')+'</p>')
doc.append('<footer>'+gallery(1,'split','回到图录')+'　·　'+tag('#ch1','回到结论')+'</footer></main></body></html>')
page='\n'.join(doc)
for url in re.findall(r'(?:href|src)="([^"]+)"',page):
    if url.startswith(('https://','http://','#')):continue
    files(url.split('#')[0])
(R/'验收报告.html').write_text(page,encoding='utf-8')
print('Report links and tables validated', len(photos),len(ceil),len(points),len(topology))
