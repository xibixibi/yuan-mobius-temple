@echo off
chcp 65001 >nul
rem 在 神殿_结构白模.blend 里拖完滑杆、存盘以后双击这个。只导出，不重搭，不改 .blend
set BLENDER=C:\AI\blender-5.3.1-windows-x64\blender.exe
set D=%~dp0
"%BLENDER%" -b "%D%神殿_结构白模.blend" --python-exit-code 1 --python "%D%脚本\导出.py" -- "%D%..\_制作工程\Unity\Assets\神殿_结构白模\模型"
if errorlevel 1 echo 出错了，没有导出完，上面有原因。
if not "%1"=="auto" pause
