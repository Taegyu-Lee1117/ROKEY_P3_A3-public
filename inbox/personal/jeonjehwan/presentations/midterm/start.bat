@echo off
cd /d "%~dp0"
echo Open http://127.0.0.1:3030 - Ctrl+C to stop
py -3 -m http.server 3030 --bind 127.0.0.1
pause

