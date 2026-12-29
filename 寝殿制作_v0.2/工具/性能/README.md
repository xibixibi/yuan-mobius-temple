# R01 原生极高压力测试

使用 Python 3.9+ 标准库，不装包、不注册任务。所有命令由主对话在获准实测后执行。示例从项目根目录打开 PowerShell，先将 $exe 指向实际 Win64 Player。每次用新输出目录，勿复用旧数据。只在本目录提供工具，未改 Unity 工程。

~~~powershell
$tool = '.\寝殿制作_v0.2\工具\性能\r01.py'
$exe  = 'D:\Win64\Temple.exe'
$base = '.\寝殿制作_v0.2\实机'
~~~

## 正式 30 分钟

主对话先按 [单进程接入稿](单进程接入.md) 在 RouteProof.cs 中接入一个显式分支和协程并构建。无需改 BenchCapture。运行下面一行即可启动一个真实 Player 并在结束后分析。

~~~powershell
python -B $tool run $exe "$base\R01_01"
~~~

底层参数为 -popupwindow -screen-fullscreen 0 -screen-width 2560 -screen-height 1600 -driveStudio <新目录> -r01Stress 1 -driveShort 1 及独立 -logFile。最后的短路线参数仅限制旧构建误入常规 Drive 时的范围，正式分支忽略它。90 秒未出现 r01.start 视为入口缺失。保持实际渲染窗口可见，关闭额外限帧，不要切换分辨率、最小化或挂起设备。

每整轮 20 个状态，晨夜 × A/B × 污损 0–4。每态站立关手灯 200 个稳态帧，随后开手灯沿真实角色控制器走向第 5 号节点。每次切换等待反射后预热 30 帧，房间、灯数及照明状态逐帧检查。原生要求质量 3、FSR 请求及 URP FSR 都为 0、RenderScale 为 1、VSync 为 0、targetFrameRate 为 -1，窗口、相机和缩放后三组尺寸均为 2560×1600。桌面尺寸单列。

只用符合条件的 R01 稳态帧间隔累计 1800 秒，至少 2 个完整轮次，达到时跑完当前轮。超过 1 秒的间隔计入所有卡顿及性能统计，排除在时长验收之外。启动、转场、预热、轮间写盘均不充抵 30 分钟。实际总用时会更长。默认整个会话超时 7200 秒，可用 --timeout 10800 延长。项目根出现 环境暂停.flag、超时或 Ctrl+C 时仅停止本次工具创建的 Player。暂停期间停止写入。已完成轮次的原始文件可在恢复后复算。

## 原版构建对照

~~~powershell
python -B $tool stock $exe "$base\R01_stock_01"
~~~

无需接入。每轮先用 -benchStudio <目录> -benchAll 1 跑极高原生 300 段并提取 R01 20 态。然后在四种昼夜与正反组合各跑一次 -driveStudio <目录> -driveShort 1 -driveWalk 1 -driveBack 0|1 -hour dawn|night -hand 1 -driveFsr 0。每次都指定同样的窗口和分辨率，串行执行，每轮结束检查是否已累计全图稳态 1800 秒。

**此模式仅作对照，不能证明 R01 连续 30 分钟。** 原版 BenchCapture.Plan 遍历 15 房，只在段末记录窗口和相机尺寸，未记录 scaled_w/h。RouteProof.Drive 的短路线仍有两段，污损写死为 4。运动只取 motion.csv 的 room=1，手灯、昼夜和正反来自 motion.txt，无法核实时标未知。原版配置缺少的列不作推定。即使全图采满 30 分钟也只输出 STOCK_ONLY。

## 离线复核与输出

~~~powershell
python -B $tool analyze "$base\R01_01" "$base\R01_01_复算"
python -B $tool analyze "$base\R01_stock_01" "$base\R01_stock_01_复算"
~~~

analyze 只读原始目录，不启动 Player。也支持单独的 BenchCapture 目录（summary.csv + frames.csv）或 RouteProof 目录（motion.csv + motion.txt）。历史多批结果应分目录分析，以免混合不同构建或画质。自动分析在本次输出下新建 report。原始 CSV、Player 日志、r01.start、r01.done 及 clock.jsonl 请保留。手工运行 Player 时没有外部进程时钟，该项为空。

| 文件 | 复核方法 |
| --- | --- |
| summary.json | launch_to_last_exit_s 为外部启动至退出时长，sum_process_wall_s 为各进程耗时之和，player_soak_s 为单进程内部计时，csv_span_s 为帧时间戳跨度，max_round_io_gap_s 为最大轮间空档。all_rooms_raw_s 和 r01_raw_s 包含各阶段，r01_verified_steady_s 仅累计配置可核对、单帧不超过 1 秒的 R01 稳态间隔 |
| rounds.csv | 每轮及 ALL 汇总，按 transition、warmup、steady 分列记录，mode=all 是该阶段合计。关灯站立 stand、开灯步行 walk_hand 分开看。原版为 bench 和 drive_hand 等。请勿重复相加 |
| states.csv | 各轮的稳态数据按模式、night、back、dirt 拆分。正式测试每轮应有 40 项，night=1 为夜、back=1 为 B 面 |
| resolutions.csv | 每轮、模式、阶段下每种实际尺寸和管线配置出现的帧数。?x? 表示缺失。原版 bench 对应段末读数，无法逐帧验证时 verified_native_profile 为 False |

平均 FPS 为帧数除以总秒数。最慢 1% 取最慢 ceil(N/100) 帧的平均毫秒 worst_1pct_mean_ms，1% Low 为其 1000 倍倒数。每组直接对原始帧重算，不平均各轮 FPS。P99 用向上取整的秩。帧耗严格大于 1000/30 ms 算卡顿帧，连续卡顿帧记一个 hitch_events，同时列出超过 50、100、1000 ms 的帧数。统计基于 Unity 帧间隔，不能替代显示器扫描或 GPU 独立计时。

正式结果需核对完整轮次、帧序、终止标志、时间账、实际移动和目标 GPU 名称。退出码 0 表示全程稳态合并达到平均 ≥90 FPS 且 1% Low ≥60 FPS，1 为完整但性能未达标，2 为证据不完整或运行错误，3 为原版对照，4 为需核对目标 5070 Laptop 设备。单轮或单态未达标可从 meets_fps 定位。未完成的数据不可作为长压通过依据。
