@echo off
echo ========================================
echo   AI File Sorter - Build EXE
echo ========================================
echo.

REM Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado!
    pause
    exit /b 1
)

REM Activate venv if exists
if exist "..\..\.venv\Scripts\activate.bat" (
    echo Ativando ambiente virtual...
    call ..\..\.venv\Scripts\activate.bat
)

REM Install/upgrade PyInstaller
echo Instalando/atualizando PyInstaller...
pip install --upgrade pyinstaller

REM Build the EXE
echo.
echo Gerando executavel...
echo.

cd /d "%~dp0"
pyinstaller --clean --onefile --windowed --name "AI_File_Sorter" ^
    --add-data "scripts;scripts" ^
    --hidden-import PyQt6 ^
    --hidden-import PyQt6.QtCore ^
    --hidden-import PyQt6.QtGui ^
    --hidden-import PyQt6.QtWidgets ^
    main.py

echo.
if exist "dist\AI_File_Sorter.exe" (
    echo ========================================
    echo [OK] EXE criado com sucesso!
    echo ========================================
    echo.
    echo Arquivo: dist\AI_File_Sorter.exe
    echo.
    echo Para distribuir, copie:
    echo   - dist\AI_File_Sorter.exe
    echo   - scripts\ (pasta com os PS1)
    echo.
) else (
    echo [ERRO] Falha ao criar EXE!
)

pause
