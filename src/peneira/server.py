"""Servidor local da Peneira: só 127.0.0.1, só biblioteca padrão.

Rotas:
  GET  /              interface do garimpo (HTML, sem CDN)
  GET  /api/saude     {"ok": true, ...}
  GET  /api/exemplo   análise determinística da amostra
  POST /api/analisar  {"codigo": "...", "nome": "app.py"}
                      ou {"caminho": "/pasta/local"}
Erros em JSON: 400 entrada inválida, 404 rota desconhecida,
405 método não permitido nesta rota.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import core
from .web import PAGINA

MAX_CORPO = 512 * 1024


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA454-Peneira"
    protocol_version = "HTTP/1.1"

    # -- utilidades --------------------------------------------------------
    def _enviar(self, status: int, corpo: bytes, tipo: str,
                extras: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for chave, valor in (extras or {}).items():
            self.send_header(chave, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _json(self, status: int, dados: dict,
              extras: dict | None = None) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self._enviar(status, corpo, "application/json; charset=utf-8", extras)

    def _erro(self, status: int, mensagem: str,
              extras: dict | None = None) -> None:
        self._json(status, {"erro": mensagem}, extras)

    def log_message(self, formato: str, *args) -> None:  # silêncio no terminal
        pass

    # -- rotas -------------------------------------------------------------
    def do_GET(self) -> None:
        rota = self.path.split("?", 1)[0]
        if rota == "/":
            csp = ("default-src 'self'; style-src 'unsafe-inline'; "
                   "script-src 'unsafe-inline'; img-src 'self' data:")
            self._enviar(200, PAGINA.encode("utf-8"),
                         "text/html; charset=utf-8",
                         {"Content-Security-Policy": csp})
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "ferramenta": "ARA 454 Peneira",
                             "versao": core.VERSAO})
        elif rota == "/api/exemplo":
            self._json(200, core.exemplo())
        elif rota == "/api/analisar":
            self._erro(405, "use POST /api/analisar", {"Allow": "POST"})
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    def do_POST(self) -> None:
        rota = self.path.split("?", 1)[0]
        if rota != "/api/analisar":
            if rota in ("/", "/api/saude", "/api/exemplo"):
                self._erro(405, "esta rota só aceita GET", {"Allow": "GET"})
            else:
                self._erro(404, f"rota não encontrada: {rota}")
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = -1
        if tamanho < 0 or tamanho > MAX_CORPO:
            self._erro(400, f"corpo acima do limite de {MAX_CORPO} bytes")
            return
        bruto = self.rfile.read(tamanho) if tamanho else b""
        try:
            dados = json.loads(bruto.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._erro(400, "corpo não é JSON válido")
            return
        if not isinstance(dados, dict):
            self._erro(400, "esperado um objeto JSON")
            return
        tem_codigo = "codigo" in dados
        tem_caminho = "caminho" in dados
        if tem_codigo == tem_caminho:
            self._erro(400, "envie exatamente um de: codigo, caminho")
            return
        try:
            if tem_codigo:
                codigo = dados["codigo"]
                if not isinstance(codigo, str) or not codigo.strip():
                    self._erro(400, "codigo deve ser texto não vazio")
                    return
                nome = dados.get("nome", "codigo")
                if not isinstance(nome, str) or not nome.strip():
                    self._erro(400, "nome deve ser texto não vazio")
                    return
                nome = Path(nome.strip()).name[:80] or "codigo"
                resultado = core.analisar_texto(codigo, nome)
            else:
                caminho = dados["caminho"]
                if not isinstance(caminho, str) or not caminho.strip():
                    self._erro(400, "caminho deve ser texto não vazio")
                    return
                resultado = core.analisar_caminho(caminho.strip())
        except FileNotFoundError as erro:
            self._erro(400, str(erro))
            return
        except ValueError as erro:
            self._erro(400, str(erro))
            return
        self._json(200, resultado)

    def _metodo_nao_permitido(self) -> None:
        rota = self.path.split("?", 1)[0]
        if rota == "/api/analisar":
            self._erro(405, "use POST /api/analisar", {"Allow": "POST"})
        elif rota in ("/", "/api/saude", "/api/exemplo"):
            self._erro(405, "esta rota só aceita GET", {"Allow": "GET"})
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    do_PUT = _metodo_nao_permitido
    do_PATCH = _metodo_nao_permitido
    do_DELETE = _metodo_nao_permitido
    do_HEAD = _metodo_nao_permitido


def criar_servidor(porta: int = core.PORTA) -> ThreadingHTTPServer:
    """Servidor preso ao loopback: nunca escuta na rede."""
    return ThreadingHTTPServer((core.HOST, porta), Manipulador)


def servir(porta: int = core.PORTA) -> int:
    servidor = criar_servidor(porta)
    print(f"ARA 454 Peneira em http://{core.HOST}:{porta} "
          "(só nesta máquina; Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\npeneira guardada. até a próxima garimpagem.")
    finally:
        servidor.server_close()
    return 0
