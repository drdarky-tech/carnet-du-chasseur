@echo off
rem Ouvre le Carnet du chasseur sans lancer le jeu
"%~dp0python\python.exe" "%~dp0woth_stats.py"
if errorlevel 1 pause
