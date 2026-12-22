"""Sistema de Rastreamento - servidor (somente biblioteca padrão do Python)."""
import hmac, json, math, os, secrets, sqlite3
from contextlib import closing
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parent
BANCO = os.getenv("BANCO", str(BASE / "rastreamento.db"))
SENHA = os.getenv("SENHA_PAINEL") or secrets.token_urlsafe(9)


def conectar():
    con = sqlite3.connect(BANCO)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def criar_banco():
    with closing(conectar()) as con, con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS dispositivos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            token TEXT NOT NULL UNIQUE,
            criado_em TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posicoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dispositivo_id INTEGER NOT NULL
                REFERENCES dispositivos(id) ON DELETE CASCADE,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            precisao REAL,
            registrado_em TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_posicoes ON posicoes(dispositivo_id, id);
        """)


def agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def numero(valor, minimo, maximo):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError
    if not math.isfinite(valor) or not minimo <= valor <= maximo:
        raise ValueError
    return float(valor)


class Servidor(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE / "static"), **kwargs)

    def responder(self, codigo, dados):
        corpo = json.dumps(dados).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def corpo_json(self):
        tamanho = int(self.headers.get("Content-Length", 0))
        if not 0 < tamanho <= 4096:
            raise ValueError
        dados = json.loads(self.rfile.read(tamanho))
        if not isinstance(dados, dict):
            raise ValueError
        return dados

    def autorizado(self):
        enviada = self.headers.get("X-Senha", "")
        if hmac.compare_digest(enviada.encode(), SENHA.encode()):
            return True
        self.responder(401, {"erro": "Senha incorreta"})
        return False

    def partes(self):
        return urlparse(self.path).path.strip("/").split("/")

    def do_GET(self):
        p = self.partes()
        if p[0] != "api":
            return super().do_GET()
        if not self.autorizado():
            return
        with closing(conectar()) as con:
            if p == ["api", "dispositivos"]:
                linhas = con.execute("""
                    SELECT d.id, d.nome, d.token, p.latitude, p.longitude,
                           p.precisao, p.registrado_em
                    FROM dispositivos d LEFT JOIN posicoes p ON p.id =
                        (SELECT MAX(id) FROM posicoes WHERE dispositivo_id = d.id)
                    ORDER BY d.nome""").fetchall()
            elif len(p) == 4 and p[1] == "dispositivos" and p[2].isdecimal() and p[3] == "historico":
                linhas = con.execute("""
                    SELECT latitude, longitude, precisao, registrado_em
                    FROM posicoes WHERE dispositivo_id = ?
                    ORDER BY id DESC LIMIT 500""", (int(p[2]),)).fetchall()
            else:
                return self.responder(404, {"erro": "Rota não encontrada"})
        self.responder(200, [dict(l) for l in linhas])

    def do_POST(self):
        p = self.partes()
        try:
            dados = self.corpo_json()
            if p == ["api", "dispositivos"]:
                if not self.autorizado():
                    return
                nome = str(dados.get("nome", "")).strip()[:60]
                if not nome:
                    raise ValueError
                token = secrets.token_urlsafe(24)
                with closing(conectar()) as con, con:
                    cur = con.execute(
                        "INSERT INTO dispositivos (nome, token, criado_em) VALUES (?, ?, ?)",
                        (nome, token, agora()))
                return self.responder(201, {"id": cur.lastrowid, "nome": nome, "token": token})
            if p == ["api", "posicoes"]:
                lat = numero(dados.get("latitude"), -90, 90)
                lon = numero(dados.get("longitude"), -180, 180)
                prec = dados.get("precisao")
                prec = None if prec is None else numero(prec, 0, 1e7)
                with closing(conectar()) as con, con:
                    d = con.execute("SELECT id FROM dispositivos WHERE token = ?",
                                    (str(dados.get("token", "")),)).fetchone()
                    if not d:
                        return self.responder(401, {"erro": "Dispositivo não cadastrado"})
                    con.execute("""INSERT INTO posicoes
                        (dispositivo_id, latitude, longitude, precisao, registrado_em)
                        VALUES (?, ?, ?, ?, ?)""", (d["id"], lat, lon, prec, agora()))
                return self.responder(201, {"ok": True})
            self.responder(404, {"erro": "Rota não encontrada"})
        except (ValueError, OverflowError):
            self.responder(400, {"erro": "Dados inválidos"})

    def do_DELETE(self):
        p = self.partes()
        if not self.autorizado():
            return
        if len(p) != 3 or p[:2] != ["api", "dispositivos"] or not p[2].isdecimal():
            return self.responder(404, {"erro": "Rota não encontrada"})
        with closing(conectar()) as con, con:
            con.execute("DELETE FROM dispositivos WHERE id = ?", (int(p[2]),))
        self.responder(200, {"ok": True})


if __name__ == "__main__":
    criar_banco()
    porta = int(os.getenv("PORTA", "8000"))
    print(f"Painel: http://localhost:{porta}\nSenha do painel: {SENHA}", flush=True)
    ThreadingHTTPServer((os.getenv("HOST", "127.0.0.1"), porta), Servidor).serve_forever()
