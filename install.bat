@echo off
cd /d "%~dp0"
python -m venv .venv || goto erreur
.venv\Scripts\python -m pip install -r requirements.txt || goto erreur
echo Installation terminee. Lance lancer.bat
pause
exit /b
:erreur
echo Echec. Verifie que Python est installe et ajoute au PATH.
pause
