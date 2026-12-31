@echo off
setlocal
pushd "%~dp0"
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
cl /nologo /LD /EHsc /O2 /utf-8 raster.cpp /Fo"%TEMP%\r01vatican.obj" /link /out:"%TEMP%\r01vatican.dll" /implib:"%TEMP%\r01vatican.lib"
popd
