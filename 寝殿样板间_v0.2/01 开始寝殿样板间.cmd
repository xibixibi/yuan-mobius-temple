@echo off
chcp 65001 >nul
setlocal
pushd "%~dp0Game" || exit /b 1
start "" ".\圆与莫比乌斯环_环境重制.exe" -hour dawn -screen-fullscreen 0 -popupwindow -screen-width 2560 -screen-height 1600 -cleanView 1 -bedroomEntry 1
popd
endlocal
