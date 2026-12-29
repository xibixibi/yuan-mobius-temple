@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0Game" || exit /b 1
start "" ".\圆与莫比乌斯环_环境重制.exe" 
popd
endlocal
