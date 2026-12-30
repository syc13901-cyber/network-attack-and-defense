@echo off
cd /d "%~dp0"
start "study-site-server" /min python -m http.server 8777 --bind 127.0.0.1 --directory "%~dp0..\study-site"
timeout /t 1 /nobreak >nul
start "" "http://127.0.0.1:8777/"
