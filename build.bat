@echo off
echo Building Lyric Downloader EXE...
call d:\software\miniconda3\envs\py39\Scripts\activate.bat
pip install pyinstaller requests mutagen syncedlyrics
pyinstaller -F -w --name LyricDownloader main.py
echo Build complete.
