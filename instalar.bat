@echo off
echo ============================================
echo    Instalando Gerador de NFS-e
echo ============================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] Python nao encontrado!
    echo Instale o Python em https://python.org e marque "Add to PATH"
    pause
    exit /b 1
)

echo Instalando dependencias Python...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)

echo.
echo Instalando navegador Chromium para automacao...
playwright install chromium
if %errorlevel% neq 0 (
    echo [ERRO] Falha ao instalar Chromium.
    pause
    exit /b 1
)

echo.
echo ============================================
echo    Instalacao concluida com sucesso!
echo    Execute "iniciar.bat" para abrir o sistema
echo ============================================
pause
