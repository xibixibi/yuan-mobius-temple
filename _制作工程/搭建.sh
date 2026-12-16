#!/bin/bash
set -o pipefail
# 重新搭整座神殿并导出到 Unity 工程
B="$(cd "$(dirname "$0")/.." && pwd)"; M="$(cygpath -m "$B")"
"/c/AI/blender-5.3.1-windows-x64/blender.exe" -b --factory-startup --python-exit-code 1 --python "$M/3_Blender参数文件/脚本/搭神殿.py" -- "$M/3_Blender参数文件/神殿_结构白模.blend" "$M/_制作工程/Unity/Assets/神殿_结构白模/模型" "$M/_制作工程/Unity/Assets/神殿_结构白模/神殿清单.json" 2>&1 | grep -v "FBX export\|export finished\|^Blender\|^$\|Saved\|Read prefs"
