# 圆与莫比乌斯环 · TJW开发版

**0.2.0-tjw.2**　｜　Unity 6000.6.12f1　｜　Windows x64　｜　R01 宗座宫寝殿 · 穹光织锦·天光与炉影

这是 V0.2 已审核地编上的可继续开发版本。后续开发统一使用 `TJW开发版`。首版以 `level-preview-v0.2` 的 `b615ae2` 为起点，保存交接时的实际场景、脚本、美术源文件和本地试玩。游戏仍处于开发阶段，未完成正式性能验收。

## Windows 试玩

**[直接下载 「天光与炉影」独立试玩（Windows x64，664 MiB）](https://github.com/xibixibi/yuan-mobius-temple/raw/refs/heads/TJW%E5%BC%80%E5%8F%91%E7%89%88/Playtest/R01-Palace-Win64-0.2.0-tjw.2.zip)**

1. 对下载的 ZIP 选择“全部解压”，打开 `R01-Palace-Win64` 文件夹。
2. 双击 `01 开始寝殿试玩.cmd` 进入晨光版，或双击 `02 夜间寝殿.cmd` 进入夜间版。请保留旁边的 `Game` 文件夹。
3. 用 WASD 移动，鼠标转头，C 蹲下，F 开关手灯，H 查看提示。靠近灯龛长按 E 翻面，按 Alt + F4 退出。

试玩无需 Unity、Git 或 Git LFS。上方链接是单独打包的游戏。仓库的 Code → Download ZIP 用于下载源码。

<details><summary>版本与下载校验</summary>

本版独立包共 696,020,724 字节，含游戏、晨夜启动脚本和试玩说明。移动中使用手灯仍有帧时间波动。详见[灯光与性能记录](寝殿制作_v0.2/宗座宫/实验/光照重构/06%20灯光验收.md)。原尺寸对照图片及视频保存在本机验收包中。

SHA-256　`e257f014736f164f6609e9a496e39eb3d5f45bb8c55a8e4348b0c324e95b779f`

[历史试玩 · 穿帮修订版](Playtest/R01-Palace-Win64-399f4e3.zip)

</details>

## 当前寝殿

[宗座宫版的可编辑源件](寝殿建模_R01_宗座宫版)和 [Unity 工程](寝殿制作_v0.2/U)已包含新家具及重烘后的寝殿照明。直接启动工程的神殿环境场景即可查看。菜单「圆环境 → R01 → 宗座宫寝殿 Windows 试玩」生成当前 Windows 包。[光照说明和实机对照](寝殿制作_v0.2/宗座宫/灯光复核.md)给出烘焙与重建方法。[早期装配与验证](寝殿制作_v0.2/宗座宫/装配与验证.md)记录了穿模修复、灯光和藏点走查情况。B06b 保留作历史对照。

## 首次获取 Unity 工程

安装 Git 和 Git LFS 后，在新目录的上一级执行以下命令。已有交接目录无需重新克隆。

```powershell
git lfs install
git clone --single-branch --branch "TJW开发版" https://github.com/xibixibi/yuan-mobius-temple.git yuan-tjw
Set-Location -LiteralPath .\yuan-tjw
git lfs pull
git lfs fsck
```

大文件包括整座神殿 FBX 和试玩包的 data.unity3d。若文件只有几行文字，请先执行 `git lfs pull`，不要直接使用指针文件。

## 打开工程或试玩

| 目的 | 入口 |
| --- | --- |
| 快速上手 | [操作说明与版本状态](00_从这里开始.md) |
| B06b 历史试玩 | 完整保留[寝殿样板间_v0.2](寝殿样板间_v0.2)文件夹，双击 `01 开始寝殿样板间.cmd` |
| 编辑 | Unity Hub 添加 [寝殿制作_v0.2/U](寝殿制作_v0.2/U)，打开 `Assets/Scenes/神殿环境.unity` |
| 美术源文件 | [环境美术](神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件/环境美术) 和 [Blender 脚本](神殿_寝殿_v0.2/新地编预览_v0.2/_制作源文件/Blender脚本) |
| 交接和注意事项 | [开发交接](01_开发交接.md) |

`神殿_寝殿_v0.2` 下的 Unity试走工程是生成源层。带完整场景、烘焙资源及原生插件的集成工程为 `寝殿制作_v0.2/U`。在场景中手工编辑前注意 `LoopBuilder.Build` 会先重建场景。

## 后续更新

在工作区干净时用 `git pull --ff-only` 同步。提交前核对 `git status -sb` 中的当前分支、修改内容、资源及对应的 .meta。只在 `TJW开发版` 上更新，保留历史分支。版本编号记录在 [VERSION](VERSION)，历史试玩包保留其原始标识 B06b。
