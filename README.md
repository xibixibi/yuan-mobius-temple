# 圆与莫比乌斯环 · TJW开发版

**0.2.0-tjw.1**　｜　Unity 6000.6.12f1　｜　Windows x64　｜　R01 宗座宫寝殿 · 光照修订

这是 V0.2 已审核地编上的可继续开发版本。后续开发统一使用 `TJW开发版`。首版以 `level-preview-v0.2` 的 `b615ae2` 为起点，保存交接时的实际场景、脚本、美术源文件和本地试玩。游戏仍处于开发阶段，未完成正式性能验收。

## 当前寝殿

[宗座宫版的可编辑源件](寝殿建模_R01_宗座宫版)和 [Unity 工程](寝殿制作_v0.2/U)已包含新家具及重烘后的寝殿照明。直接启动工程的神殿环境场景即可查看。菜单「圆环境 → R01 → 宗座宫寝殿 Windows 试玩」生成当前 Windows 包。[光照说明和实机对照](寝殿制作_v0.2/宗座宫/灯光复核.md)给出烘焙与重建方法。仓库中的旧版可执行包仍为 B06b。

## 首次获取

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

在工作区干净时用 `git pull --ff-only` 同步。提交前核对 `git status -sb` 中的当前分支、修改内容、资源及对应的 .meta。只在 `TJW开发版` 上更新，保留历史分支。版本编号记录在 [VERSION](VERSION)，现有试玩包继续沿用其原始标识 B06b。
