const botao = document.getElementById("alternar");
const status = document.getElementById("status");
const token = location.hash.slice(1);
let observador = null, ultimoEnvio = 0;

function parar(mensagem) {
  navigator.geolocation.clearWatch(observador);
  observador = null;
  botao.textContent = "Iniciar";
  status.textContent = mensagem;
}

async function enviar({ coords }) {
  if (Date.now() - ultimoEnvio < 5000) return;   // no máximo 1 envio a cada 5 s
  ultimoEnvio = Date.now();
  try {
    const r = await fetch("/api/posicoes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, latitude: coords.latitude,
        longitude: coords.longitude, precisao: coords.accuracy }),
    });
    if (observador === null) return;
    if (r.status === 401) return parar("Link inválido ou dispositivo excluído.");
    status.textContent = r.ok
      ? "Compartilhando. Último envio: " + new Date().toLocaleTimeString("pt-BR")
      : "Erro ao enviar a posição.";
  } catch { status.textContent = "Sem conexão. Tentando novamente..."; }
}

botao.onclick = () => {
  if (observador !== null) return parar("Compartilhamento desligado.");
  if (!token) return (status.textContent = "Abra o link gerado no painel.");
  if (!window.isSecureContext) return (status.textContent = "A localização exige HTTPS.");
  botao.textContent = "Parar";
  status.textContent = "Obtendo localização...";
  ultimoEnvio = 0;
  observador = navigator.geolocation.watchPosition(
    enviar,
    (e) => e.code === 1 ? parar("Permissão de localização negada.")
                        : (status.textContent = "Aguardando sinal..."),
    { enableHighAccuracy: true, maximumAge: 5000 });
};
