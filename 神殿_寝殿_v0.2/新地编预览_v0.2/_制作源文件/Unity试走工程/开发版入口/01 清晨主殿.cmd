@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0"
start "" "%~dp0圆与莫比乌斯环_环境重制.exe" -startRoom 6 -hour dawn -gallery 1
popd
endlocal
