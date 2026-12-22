@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Instale o Python e marque "Add python.exe to PATH". & pause & exit /b)
where cloudflared >nul 2>nul || (echo Instale o cloudflared: winget install --id Cloudflare.cloudflared & pause & exit /b)
set "SENHA_PAINEL="
set /p "SENHA_PAINEL=Crie uma senha longa para o painel: "
if not defined SENHA_PAINEL (echo A senha nao pode ficar vazia. & pause & exit /b)
start "Servidor de rastreamento" cmd /k python app.py
echo.
echo Abra no navegador o endereco https://....trycloudflare.com que aparecer abaixo.
echo.
cloudflared tunnel --url http://localhost:8000
pause
