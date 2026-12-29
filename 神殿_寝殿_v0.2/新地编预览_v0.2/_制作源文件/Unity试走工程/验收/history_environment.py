"""Keep instrumentation trials separate from the measurements on the release build."""
from pathlib import Path
from statistics import mean,median
from math import ceil
import sys,csv
from stage_release import put
src,release=map(Path,sys.argv[1:])
out=release/'验收/开发批次'
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def archive(folder,files,target):
    for name in files:put(folder/name,out/target/name)
def stat(data):
    a=sorted(float(v['interval_ms']) for v in data)
    return f'平均 {1000/mean(a):.2f} FPS　1% Low {1000/mean(a[-ceil(len(a)/100):]):.2f} FPS　最长帧 {a[-1]:.2f} ms'
text=['圆与莫比乌斯环　·　环境美术迭代实测','',
      '本目录留存开发时的抽测。正式批次、重复测试和分档数据另存于上一级的“实测数据”。',
      '固定镜头取每个状态预热后的 200 帧，连续行走排除标记为准备的帧。所有 1% Low 均按最慢百分之一的平均帧时间换算。','',
      '一　房间遮挡与阴影提交']
for k,desc in [('World4Portals','按相邻房间调整可见对象'),('World11Shadow','赐福厅的局部阴影分区')]:
    path=src/(k+'.csv');put(path,out/path.name)
    values=read(path)
    exact=sum(float(x['peak_delta'])==0 for x in values)
    assert len(values)==216 and exact==216
    text.append(f'{desc}。相同机位、同一时刻的 {len(values)} 对实机图中，解码后完全相同的有 {exact} 对。结论只涵盖已取样的画面。')
text+=['','赐福厅分区仅作用于投影几何。覆盖 3 个原始网格的 186,602 个三角形，按空间分成 104 块，实机显示仍使用原模型。',
       '按关闭、开启、开启、关闭的顺序运行。以下仅列第 2 段的赐福厅原生极高测试。']
for i in range(1,5):
    folder=src/f'World11time{i}'
    enabled='ENV SHADOW whole=3' in (folder/'player.log').read_text(encoding='utf-8-sig')
    assert enabled==(i in [2,3])
    archive(folder,['frames.csv','summary.csv','run.log','adapter.csv'],folder.name)
    data=[r for r in read(folder/'frames.csv') if r['segment']=='2' and r['phase']=='steady']
    assert len(data)==200
    text.append(f'{i}　'+('开启' if enabled else '关闭')+'　'+stat(data))
aa=src/'World5aaGrid.csv';put(aa,out/aa.name)
rows=read(aa)
text+=['四次结果次序交叉，无法据此断言分区有稳定的帧率增益。','',
       '二　抗锯齿与画质',
       f'对 {len(rows)} 个机位分别取 1、2、4 倍采样图，前两组相对 4 倍组的平均绝对误差中位数为 '+
       f'{median(float(r["error1"])for r in rows):.4f} 和 {median(float(r["error2"])for r in rows):.4f} 个 8 位色阶。',
       '此处用于量化差异，无法替代移动观察。默认极高档保留原生分辨率与 SMAA，高成本的四倍 MSAA 可单独启动。','',
       '三　迭代期长路径压力测试',
       '此轮采于 World8，开发与导出并行，观察到过可用内存极少的情况。之后取消了新增静态模型的运行时可读副本，复测单独运行。环境与代码都发生过变化，不能由两轮差值推出单一原因。',
       'moveA 和 moveB 为深夜正反面，sunA 和 sunB 为清晨正反面。反面持灯，moveFsr 另开 FSR。']
for name in ('moveA','moveB','moveFsr','sunA','sunB'):
    folder=src/'World8Move/验收/实测数据'/name
    archive(folder,['adapter.csv','motion.csv','motion.txt'],Path('World8Move')/name)
    rows=[r for r in read(folder/'motion.csv') if int(r['phase'])]
    spike=max(rows,key=lambda r:float(r['interval_ms']))
    text.append(f'{name}　{len(rows)} 帧　{stat(rows)}　最长帧位于 R{int(spike["room"]):02d}，帧号 {spike["unity_frame"]}')
text+=['','四　独立复核',
       '历次评审见“美术评审原稿”，每一轮的对应画面以目录名区分。正式批次的图片可在交付目录的“环境图录.html”内查看。']
(out/'说明.txt').write_text('\n'.join(text)+'\n','utf-8-sig')
print('\n'.join(text[-9:-3]))
