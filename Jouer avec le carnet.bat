@echo off
rem Lance Way of the Hunter + le Carnet du chasseur (mise a jour automatique)
start "" "steam://rungameid/1288320"
start "" "%~dp0python\pythonw.exe" "%~dp0woth_stats.py" --watch
