# 宗座宫版图册制图说明

本目录保存的是制作设计图、工艺彩样和 PDF 的源文件。输出为 PNG、SVG、JSON、Markdown 与 PDF。不会写入 Unity 或导出可玩的模型。

## 输入与装配

- draft.py 管理制图坐标、部件与层。正面朝 −Y，右为 +X，上为 +Z，单位毫米。item 登记单品，part 标出部件组、分解位移和主材。分解位移只用于图面，同一组可以含不同的表面材料。图纸外包包含杆头、扣件、绳边等突出部。
- bed.py、wood.py、living.py、decor.py、study.py、light.py、vessels.py、flora.py 分别绘制寝具、柜桌、座具、装饰织物、书具、炉灯、器物和花果。F01 的寝具直接使用对应 D 系列图稿。F06 和 F21 使用同一套圆镜图稿。
- woodpattern.py、fabricpattern.py、metalpattern.py 绘制 18 款彩样。placement.py 将彩样与逐件说明关联。各组 refs.json 配对本地馆藏号、取法与改编。
- plates.py 与 raster.cpp 将同一套制图数据投成三视图、装配轴测和分解轴测。JSON 中的 size 为设计外包，parts 记录分组、明细尺寸和初始分解位移，explodeScale 存在时表示分解间距放大倍数。一个工艺层未必对应一个零件。
- elevation.py 将 F04 按实心弧面展开。arrange.py 组合等比例立面与三组桌面器物。guide.py 读取本册根目录里的概念全景作局部对照。book.py 生成彩样图版、索引及带跳转的 PDF，notes.py 生成逐件说明和馆藏索引。修订对照依赖同级目录里的旧版 JSON，仅读取。

## 本机复排

Windows 需已有 MSVC、微软雅黑、Python 及 numpy、Pillow、reportlab、pypdf。samples.py 使用本机现有的 Node 与 sharp。只做浏览或校验时无需编译和重绘。

从制图源目录重排本版时，依次使用 build_raster.cmd、python -B samples.py wood fabric metal、python -B elevation.py、python -B plates.py、python -B book.py、python -B notes.py。重绘会替换本版同名图册文件。只更新部分单品可在 plates.py 后列出编号。校验使用 python -B check.py，检查图幅、彩样、部件外包、PDF 书签与站内目标。馆方网址只核对链接内容，离线校验不请求网站。

设计图内的材料高光、图例和木纹用来辨认分区。没有最终贴图、可动机构或游戏资源。
