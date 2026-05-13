@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m video_to_text.app
) else (
    python -m video_to_text.app
)
pause
