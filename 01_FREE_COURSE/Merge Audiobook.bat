@echo off
title KikiVoice Audiobook Merger
python3 "%USERPROFILE%\AudiobookTools\kikivoice_mp3_merger.py"
if errorlevel 1 (
    echo.
    echo The audiobook merger encountered an error.
    pause
)
