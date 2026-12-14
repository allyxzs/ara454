"""Linha de comando do ARA 454 Peneira."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import core
from .report import grafico_svg, relatorio_texto
from .server import servir

AJUDA = """ARA 454 · PENEIRA — o que passa, o que fica
Validador heurístico de inputs/sanitização em código local.
Lê o código como texto e NUNCA o executa. 100% local, sem rede.

Uso:
  ./bin/ara454 demo [--json]        análise da lojinha de exemplo
  ./bin/ara454 scan <caminho> [--json]
                                    peneira um arquivo ou pasta local
                                    (sai com código 1 se houver achado alto)
  ./bin/ara454 serve [--porta N]    garimpo web em 127.0.0.1 (padrão 4540)
  ./bin/ara454 grafico [saida]      gera o grafico.svg do exemplo
                                    (padrão: assets/grafico.svg)
  ./bin/ara454 help                 esta ajuda
"""


def _imprimir(resultado: dict, como_json: bool) -> None:
    if como_json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        print(relatorio_texto(resultado), end="")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("help", "--help", "-h"):
        print(AJUDA, end="")
        return 0
    comando, resto = args[0], args[1:]

    if comando == "demo":
        desconhecidos = [a for a in resto if a != "--json"]
        if desconhecidos:
            print(f"argumento desconhecido: {desconhecidos[0]}",
                  file=sys.stderr)
            return 2
        _imprimir(core.exemplo(), "--json" in resto)
        return 0

    if comando == "scan":
        caminhos = [a for a in resto if a != "--json"]
        if len(caminhos) != 1:
            print("uso: ./bin/ara454 scan <caminho> [--json]",
                  file=sys.stderr)
            return 2
        try:
            resultado = core.analisar_caminho(caminhos[0])
        except (FileNotFoundError, ValueError) as erro:
            print(f"erro: {erro}", file=sys.stderr)
            return 2
        _imprimir(resultado, "--json" in resto)
        return 1 if resultado["por_severidade"]["alta"] else 0

    if comando == "serve":
        porta = core.PORTA
        if resto:
            if len(resto) == 2 and resto[0] == "--porta":
                try:
                    porta = int(resto[1])
                except ValueError:
                    print("porta deve ser um número", file=sys.stderr)
                    return 2
                if not 1 <= porta <= 65535:
                    print("porta fora do intervalo 1–65535", file=sys.stderr)
                    return 2
            else:
                print("uso: ./bin/ara454 serve [--porta N]", file=sys.stderr)
                return 2
        return servir(porta)

    if comando == "grafico":
        if len(resto) > 1:
            print("uso: ./bin/ara454 grafico [saida]", file=sys.stderr)
            return 2
        destino = Path(resto[0]) if resto else Path("assets/grafico.svg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(grafico_svg(core.exemplo()), encoding="utf-8")
        print(f"gráfico escrito em {destino}")
        return 0

    print(f"comando desconhecido: {comando}\n", file=sys.stderr)
    print(AJUDA, end="", file=sys.stderr)
    return 2
