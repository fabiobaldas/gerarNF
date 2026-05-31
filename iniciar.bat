@echo off
cd /d "%~dp0"
echo Iniciando Gerador de NFS-e...
echo Aguarde o navegador abrir automaticamente.
echo Para fechar, pressione Ctrl+C nesta janela.
echo.
python -m streamlit run app.py
pause
