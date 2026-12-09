@echo off
rem Lance tous les tests avec le Python de QGIS.
rem Usage : run_tests.bat [chemin\vers\python-qgis-ltr.bat]
setlocal
set "QGISPY=%~1"
if "%QGISPY%"=="" set "QGISPY=C:\Program Files\QGIS 3.44.15\bin\python-qgis-ltr.bat"
set QT_QPA_PLATFORM=offscreen
set "QT_QPA_FONTDIR=%WINDIR%\Fonts"
cd /d "%~dp0tests"
call "%QGISPY%" -W ignore -m unittest discover -s . -p "test_*.py" -v
endlocal
