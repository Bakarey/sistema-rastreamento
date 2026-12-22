# Sistema de Rastreamento

Monitoramento e localização de dispositivos em tempo real.
HTML, CSS, JavaScript, Python e SQLite. Não precisa instalar bibliotecas (Python 3.8+).

## Como executar

    python app.py

Abra http://localhost:8000 e entre com a senha mostrada no terminal.
Para definir uma senha fixa (Linux/macOS): `SENHA_PAINEL="uma-senha-longa" python app.py`
No PowerShell: `$env:SENHA_PAINEL="uma-senha-longa"; python app.py`

## Uso
1. Cadastre um dispositivo.
2. Toque em "Copiar link" e abra o link no aparelho a ser rastreado.
3. Nele, toque em "Iniciar" e permita a localização.
4. No painel, selecione o dispositivo para ver o mapa e o histórico.

## Usar no celular
O navegador só libera a localização em HTTPS (ou em localhost). Publique o
servidor atrás de um proxy HTTPS ou use um túnel (ex.: cloudflared, ngrok).

## Limitações
- A página de rastreamento precisa ficar aberta e com a tela ligada.
- É um projeto de estudo: para produção, use servidor WSGI/ASGI, login por
  usuário e limite de tentativas.
- O mapa (Leaflet/OpenStreetMap) precisa de internet.

## Privacidade
Rastreie apenas aparelhos seus ou de quem sabe e concordou (LGPD).

## Windows: iniciar tudo de uma vez
Dê dois cliques em `iniciar.bat` (requer Python e cloudflared).
