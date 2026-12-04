@echo off
rem style-study: update yt-dlp (run this when downloads that used to work start failing).
set "Y=%~dp0tools\bin\yt-dlp.exe"
if exist "%Y%" ( "%Y%" -U ) else ( echo yt-dlp not found: double-click 1 - Get and analyse first. )
pause
