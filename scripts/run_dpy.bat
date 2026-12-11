@echo off
rem Run DPy at T on every reviewed project. Requires DPy.exe (v0.0.6) on PATH.
rem Windows must use UTF-8 as the system code page (the Beta UTF-8 option in the Region settings),
rem otherwise DPy fails to decode files with characters outside ASCII.
set PYTHONIOENCODING=utf-8
for /f %%a in ('powershell -NoProfile -Command "(Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\Nls\CodePage).ACP"') do set ACP=%%a
if not "%ACP%"=="65001" (
  echo System code page is %ACP%, not UTF-8 ^(65001^). Enable it, reboot and run again.
  exit /b 1
)
py preparar_repos.py dpy --manifesto ..\data\sample\manifesto_amostra_final.csv --config dpy_config.json --saida ..\data\dpy\raw
