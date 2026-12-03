@echo off
setlocal
cd /d "%~dp0"

echo.
echo === Visualiseur SAFRAN ===
echo.

if not exist "visualiseur_safran.py" (
    echo ERREUR : visualiseur_safran.py est introuvable.
    echo Placez ce fichier batch dans le dossier du projet.
    echo.
    pause
    exit /b 1
)

if not exist "requirements.txt" (
    echo ERREUR : requirements.txt est introuvable.
    echo.
    pause
    exit /b 1
)

set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
) else (
    where python >nul 2>nul
    if not errorlevel 1 (
        set "PYTHON_CMD=python"
    )
)

if "%PYTHON_CMD%"=="" (
    echo ERREUR : Python 3 est introuvable.
    echo Installez Python depuis https://www.python.org/downloads/
    echo et cochez "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creation de l'environnement Python...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo ERREUR : impossible de creer l'environnement virtuel.
        echo.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import dash, pandas, plotly, openpyxl" >nul 2>nul
if errorlevel 1 (
    echo Installation des dependances...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERREUR : installation des dependances impossible.
        echo Verifiez votre connexion Internet et relancez le fichier batch.
        echo.
        pause
        exit /b 1
    )
)

echo.
echo Demarrage du visualiseur...
echo Le navigateur s'ouvrira lorsque le visualiseur sera pret.
echo Pour arreter le serveur, appuyez sur Ctrl+C.
echo.

start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "$deadline = (Get-Date).AddMinutes(5); do { $client = New-Object System.Net.Sockets.TcpClient; try { $client.Connect('127.0.0.1', 8050); $client.Close(); Start-Process 'http://127.0.0.1:8050'; exit } catch { $client.Close(); Start-Sleep -Milliseconds 500 } } while ((Get-Date) -lt $deadline)"

".venv\Scripts\python.exe" visualiseur_safran.py

if errorlevel 1 (
    echo.
    echo Le visualiseur s'est arrete avec une erreur.
    pause
)

endlocal
