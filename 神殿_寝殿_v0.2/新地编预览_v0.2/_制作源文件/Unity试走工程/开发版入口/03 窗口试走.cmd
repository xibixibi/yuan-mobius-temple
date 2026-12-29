@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0"
start "" "%~dp0圆与莫比乌斯环_环境重制.exe" -screen-fullscreen 0 -screen-width 1600 -screen-height 1000
popd
endlocal
