@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ======================================================
echo   مشاركة استوديو إعلانات PRO عبر رابط HTTPS عام فوري
echo ======================================================
if exist "%~dp0cloudflared.exe" (
  "%~dp0cloudflared.exe" tunnel --url http://127.0.0.1:5455
) else (
  cloudflared tunnel --url http://127.0.0.1:5455
)
pause
