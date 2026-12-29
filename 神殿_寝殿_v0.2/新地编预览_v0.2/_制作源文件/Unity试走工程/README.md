# 圆与莫比乌斯环 · V0.2 神殿环境

本工程以经审核的十五房地编和灯光分支 9c9008e 为基础。环境分支为 `level-environment-v0.2`。保留原有路线、镜像关系、机关和关键点。开发台手动预览污染，不推进故事、不更新计时器。守卫与正式仪轨玩法不在本版范围内。

## 试玩与编辑

- Windows 试玩目录中双击「02 清晨试走.cmd」可从寝殿开始，直接运行「圆与莫比乌斯环_环境重制.exe」从深夜开始。查看「启动说明.txt」了解全部操作。请保留整个目录。
- 编辑环境使用 Unity 6000.6.12f1、URP 17.6.0 和 Windows x64 构建模块。用 Unity Hub 打开包含本说明的目录，打开 `Assets/Scenes/神殿环境.unity` 后进入 Play。独立交付的工程含预生成场景、材质、光照资源和模型。第一次打开需要导入，必要时联网恢复包依赖。
- 从 Git 取回分支后需在仓库根目录运行 `git lfs pull`，再用下面的命令补齐审核版 FBX 并生成场景。临时缓存、生成场景与原地编 FBX 的第二份拷贝不纳入 Git。不要在已打开的编辑器里重新执行同工程的批量构建。

## 从本目录构建

在 PowerShell 7 中运行。第一条只校核原版模型与数据。第二条重新创建场景、材质、照明缓存并构建程序，会替换本工程的生成物。若手改过生成场景，先另存副本。

```powershell
.\Build-Environment.ps1 -PrepareOnly
.\Build-Environment.ps1 -Rebake
```

构建输出在 `Build/Win64`。也可以指定全新的短路径构建，以减少 Windows 路径长度影响。

```powershell
.\Build-Environment.ps1 -StageTo C:\YuanWork\U -Rebake
```

## 环境来源

- `Assets/Environment/Models` 中每个编号的 FBX 与 JSON 成对使用。JSON 含房间、挂接组、名义中心、材质和替换清单。导入会校验哈希及位置。改模型后请从对应美术脚本重新导出。
- `Assets/Environment/Surfaces` 有六套实拍扫描材质。`Fresco` 是八块穹画。真实作品和许可见同级环境美术目录中的 07、08 模块。墙画在游戏内接受光照、阴影和材质污染。
- 环境层 S 为固定建筑，C 跟随内容镜像。A、B 是固定面别线索。D2、D3、D4 是逐层累加的受污染模型。D0、D1 的差别由表面着色给出，D2 起继续使用湿度、氧化等材质反馈。
- 烘焙网格使用已替换的建筑和家具，输出辐照度、通行磨耗、墙面返光与湿痕。点光源最多 4 个房间光位和 1 盏手持灯，作用半径最多 5 米。局部体积光、立方体反射和水面平面反射均由 URP 实现。
- 全场可编辑总装使用 Blender 5.3.1。材质和灯光以 Unity 实机为准，Blender 是轮廓、结构与空间关系的预览。

## 可重复验收

使用 Python 3.10 或更高版本，需安装 Pillow 和 NumPy。每次请指定新的空结果路径。以下脚本直接运行已生成的 Windows 包。

```powershell
.\验收\复测.ps1 -Suite Smoke
.\验收\复测.ps1 -Suite Images
.\验收\复测.ps1 -Suite Passages
.\验收\复测.ps1 -Suite Bench
.\验收\复测.ps1 -Suite Repeat
.\验收\复测.ps1 -Suite Motion
.\验收\复测.ps1 -Suite Media -Ffmpeg C:\Tools\ffmpeg.exe
```

定点测量的每个状态都等待反射完成，预热 30 帧，再记录连续 200 帧。正式结果另列首次加载、跳房与移动情况。原生和 FSR 结果分列，录制视频采用固定时间步，视频帧率不表示实测性能。录制使用含 libx264 的 FFmpeg，解码核验还需要 FFprobe。

`-walktest` 沿原版路线检查通行。`-siteAudit` 在两面以真实控制器从多个方向走向 77 个位置，共 154 项。`-envProof` 可复拍主视角、灰模、专项和变体。`-envNoPortals` 可关闭门洞裁剪以便同机位对照。各项参数以相应的验收脚本和脚本头部说明为准。旧照明基线的图纸和历史校核脚本仅用于追溯。
