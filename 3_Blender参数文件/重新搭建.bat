@echo off
chcp 65001 >nul
rem 改完 脚本 里的 布局表.py、内装.py、外观.py 以后双击这个，整殿重搭。会覆盖 神殿_结构白模.blend
set BLENDER=C:\AI\blender-5.3.1-windows-x64\blender.exe
set D=%~dp0
"%BLENDER%" -b --factory-startup --python-exit-code 1 --python "%D%脚本\搭神殿.py" -- "%D%神殿_结构白模.blend" "%D%..\_制作工程\Unity\Assets\神殿_结构白模\模型" "%D%..\_制作工程\Unity\Assets\神殿_结构白模\神殿清单.json"
if errorlevel 1 echo 出错了，没有搭完，上面有原因。
if not "%1"=="auto" pause
