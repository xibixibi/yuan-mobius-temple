from pathlib import Path
import json
p=Path('交验清单.md')
rows=['# R01 · 实模交验（待主开发复核）','','按编号打开各目录，源稿为 Blender 5.3.1，米制，正面 −Y，上 +Z。GLB 内嵌贴图，按 glTF 标准上 +Y、正面 +Z。源稿请连同同级「材质」目录一起保留。物件底部归零，组合安装高度按原图复位。','','每件图片由其 GLB 清空重导后用 Cycles 渲染。检查文件记录外包、底面、三角面、材质名、纹理像素、网格有效性、UV 层与尺寸校正系数 fit。木纹 1024²，织物、锤纹等 512²，有色常量另计。使用可重复 UV，未另展烘焙 UV。装配面、穿榫和錾饰根部存在接合重叠，未逐面排除穿插。未做游戏内性能、碰撞、光照和动作验收。','','|编号及源稿|交换|重导毫米|三角面 / 材质数|实模|等比三视|检查|','|---|---|---|---|---|---|---|']
rows[2:2]=[Path('工艺源/复检说明.md').read_text('utf8').strip(),'']
for f in sorted(Path('.').glob('???/检查.json'),key=lambda p:('FDSLPB'.index(p.parent.name[0]),p.parent.name)):
 d=json.loads(f.read_text('utf8'));c=f.parent.name
 if not (f.parent/'侧光.png').exists():continue
 rows.append(f"|[{c} {d['name']}]({c}/{c}.blend)|[GLB]({c}/{c}.glb)|{' × '.join(map(str,d['mm']))}|{d['triangles']} / {len(d['materials'])}|[全貌]({c}/全貌.png) · [侧光]({c}/侧光.png)|[正]({c}/正.png) [右]({c}/右.png) [俯]({c}/俯.png)|[数据]({c}/检查.json)|")
rows+=['','## 工艺与偏差','',Path('工艺源/制作记.md').read_text('utf-8-sig')]
p.write_text('\n'.join(rows),encoding='utf8')
