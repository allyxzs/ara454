"""Núcleo do ARA 454 Peneira.

Validador heurístico de inputs e sanitização em código local.

A Peneira lê o código como TEXTO, linha a linha, e procura sinais de:
  PEN001  SQL montado por concatenação/interpolação (risco de SQL injection)
  PEN002  entrada escrita no HTML sem escape (risco de XSS)
  PEN003  caminho de arquivo montado com entrada (risco de path traversal)
  PEN004  entrada do usuário sem validação visível no arquivo
  PEN005  sanitização caseira fraca (remover aspas/sinais na mão)

Ela NUNCA executa, importa ou compila o código analisado. É heurística:
aponta onde olhar, não prova que há (ou que não há) vulnerabilidade.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

VERSAO = "1.0.0"
PORTA = 4540
HOST = "127.0.0.1"

EXTENSOES_CODIGO = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".php", ".rb",
    ".go", ".java", ".cs", ".html", ".htm", ".jinja", ".jinja2", ".j2",
    ".erb", ".ejs", ".vue", ".pl", ".lua", ".sh",
}
PASTAS_IGNORADAS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist",
    "build", "target", ".next", "vendor", ".idea", ".tox",
}
MAX_ARQUIVOS = 2000
MAX_BYTES_ARQUIVO = 512 * 1024
MAX_CARACTERES_CODIGO = 200_000

# ---------------------------------------------------------------- fontes ---
# De onde a entrada do usuário costuma vir.
FONTE = re.compile(
    r"request\.(args|form|values|json|data|files|cookies|headers|GET|POST)"
    r"|req\.(body|query|params|headers|cookies|files)"
    r"|\$_(GET|POST|REQUEST|COOKIE|FILES|SERVER)"
    r"|\binput\s*\("
    r"|sys\.argv|process\.argv|os\.environ\.get|getenv\s*\("
    r"|request\.getParameter|getParameter\s*\("
    r"|params\[|params\.|form\[|query\["
)

# Funções que, envolvendo a entrada, contam como sanitização/conversão.
SANITIZADOR = re.compile(
    r"\b(escape|html\.escape|markupsafe\.escape|bleach\.clean|sanitize|"
    r"sanitizar|validar|validate|int|float|Number|parseInt|parseFloat|"
    r"basename|secure_filename|encodeURIComponent|quote|DOMPurify\.sanitize|"
    r"htmlspecialchars|htmlentities|strip_tags|uuid\.UUID|Decimal)\s*\("
)

# Linhas que indicam validação de verdade (regex, allowlist, tipo).
VALIDACAO = re.compile(
    r"fullmatch|re\.match|re\.search|preg_match|RegExp|\.test\s*\(|"
    r"allowlist|lista_branca|PERMITID|isdigit|isalpha|isalnum|"
    r"in\s*\{|in\s*\[|in\s*\(|includes\s*\(|startswith\s*\(.*\.\.|"
    r"resolve\(\)|is_relative_to|commonpath|realpath"
)

# Defesas reconhecidas (contadas à parte, como "pedras boas" da peneira).
DEFESA = re.compile(
    r"textContent|\.innerText|escape\s*\(|html\.escape|basename|"
    r"secure_filename|DOMPurify|htmlspecialchars|prepare\s*\(|"
    r"execute\s*\([^)]*(?:\?|%s)[^)]*,\s*[\(\[]|query\s*\([^)]*\?[^)]*,\s*\[|"
    r"bindParam|bindValue|parameteriz|fullmatch"
)

SQL_PALAVRA = re.compile(
    r"\b(SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM|DROP\s+TABLE|"
    r"UNION\s+SELECT|WHERE)\b",
    re.IGNORECASE,
)
SQL_DESTINO = re.compile(
    r"\.(execute|executemany|executescript|query|raw|prepare)\s*\(|"
    r"\b(cursor\.execute|db\.query|mysqli_query|mysql_query|pg_query)\s*\("
)
# Sinais de montagem de string: concatenação, f-string, template, format, %.
MONTAGEM = re.compile(
    r"""["'`]\s*\+|\+\s*\$?\w|f["']|\$\{|"""
    r"""\.format\s*\(|%\s*\(|%\s*\$?\w|\.\s*\$?\w+\s*\.\s*["']"""
)

XSS_DESTINO = re.compile(
    r"innerHTML\s*\+?=|outerHTML\s*\+?=|document\.write\s*\(|"
    r"insertAdjacentHTML\s*\(|dangerouslySetInnerHTML|v-html|"
    r"\|\s*safe\b|mark_safe\s*\(|render_template_string\s*\(|"
    r"\becho\b|\bprint\s*\(|res\.send\s*\(|response\.write\s*\("
)
HTML_LITERAL = re.compile(r"""["'`]\s*<\s*[a-zA-Z]""")

CAMINHO_DESTINO = re.compile(
    r"\bopen\s*\(|send_file\s*\(|send_from_directory\s*\(|"
    r"readFile(Sync)?\s*\(|createReadStream\s*\(|FileInputStream\s*\(|"
    r"file_get_contents\s*\(|readfile\s*\(|\binclude(_once)?\b|"
    r"\brequire(_once)?\b|os\.path\.join\s*\(|path\.join\s*\("
)

FRACA = re.compile(
    r"""\.replace\(\s*["'](['"<>\-;]|--|\.\./)["']\s*,\s*["']["']\s*\)|"""
    r"""str_replace\(\s*["'](['"<>\-;])["']|"""
    r"""replace\(\s*/<\[.*?\]\s*/"""
)

ATRIBUICAO = re.compile(
    r"^\s*(?:const|let|var|final)?\s*\$?([A-Za-z_]\w*)\s*(?::[^=]+)?=(?!=)\s*(.+)$"
)
IDENTIFICADOR = re.compile(r"\$?([A-Za-z_]\w*)")

REGRAS = {
    "PEN001": {
        "categoria": "sql-injection",
        "titulo": "SQL montado com entrada",
        "severidade": "alta",
        "explicacao": (
            "A consulta parece montada por concatenação ou interpolação. "
            "Se algum pedaço vier do usuário, ele pode mudar o sentido do "
            "SQL (SQL injection)."
        ),
        "correcao": (
            "Use parâmetros: execute(\"... WHERE nome = ?\", (nome,)) — "
            "o banco separa código de dado."
        ),
    },
    "PEN002": {
        "categoria": "xss",
        "titulo": "Entrada escrita no HTML sem escape",
        "severidade": "alta",
        "explicacao": (
            "Valor que pode vir do usuário é escrito direto na página. "
            "Se contiver HTML/script, o navegador executa (XSS)."
        ),
        "correcao": (
            "Escape na saída (escape()/htmlspecialchars) ou use "
            "textContent em vez de innerHTML."
        ),
    },
    "PEN003": {
        "categoria": "path-traversal",
        "titulo": "Caminho de arquivo montado com entrada",
        "severidade": "alta",
        "explicacao": (
            "O caminho aberto/lido parece vir da entrada. Com ../ o "
            "usuário pode sair da pasta prevista (path traversal)."
        ),
        "correcao": (
            "Use basename/secure_filename, junte a uma pasta fixa e "
            "confirme que o caminho resolvido continua dentro dela."
        ),
    },
    "PEN004": {
        "categoria": "validacao-ausente",
        "titulo": "Entrada sem validação visível",
        "severidade": "media",
        "explicacao": (
            "A entrada é lida e nenhuma validação (regex, allowlist, "
            "conversão de tipo) aparece para esta variável no arquivo."
        ),
        "correcao": (
            "Valide formato e tamanho na borda: re.fullmatch, allowlist "
            "ou conversão int()/float() com tratamento de erro."
        ),
    },
    "PEN005": {
        "categoria": "sanitizacao-fraca",
        "titulo": "Sanitização caseira fraca",
        "severidade": "baixa",
        "explicacao": (
            "Remover aspas/sinais na mão quase sempre deixa um desvio "
            "(codificação, caractere esquecido) e ainda estraga dado bom."
        ),
        "correcao": (
            "Troque pela defesa certa do contexto: parâmetro no SQL, "
            "escape no HTML, basename no caminho."
        ),
    },
}

PESOS = {"alta": 12, "media": 6, "baixa": 2}


def _linha_de_comentario(linha: str) -> bool:
    texto = linha.strip()
    return texto.startswith(("#", "//", "/*", "*", "<!--", "--"))


def _trecho(linha: str) -> str:
    texto = linha.strip()
    return texto[:157] + "..." if len(texto) > 160 else texto


def analisar_texto(codigo: str, nome: str = "codigo") -> dict:
    """Analisa um texto de código. Não executa nada dele."""
    if not isinstance(codigo, str):
        raise ValueError("codigo deve ser texto")
    if len(codigo) > MAX_CARACTERES_CODIGO:
        raise ValueError(
            f"codigo acima do limite de {MAX_CARACTERES_CODIGO} caracteres"
        )
    linhas = codigo.splitlines()

    # Pré-varredura: variáveis que passam por validação em algum ponto.
    validadas: set[str] = set()
    for linha in linhas:
        if VALIDACAO.search(linha) and not _linha_de_comentario(linha):
            validadas.update(IDENTIFICADOR.findall(linha))

    achados: list[dict] = []
    contaminadas: set[str] = set()   # variáveis vindas da entrada
    sql_montado: set[str] = set()    # variáveis com SQL já montado
    fontes_pendentes: list[tuple[int, str, str]] = []
    defesas = 0

    def registrar(regra: str, numero: int, linha: str, confianca: str) -> None:
        info = REGRAS[regra]
        achados.append(
            {
                "arquivo": nome,
                "linha": numero,
                "regra": regra,
                "categoria": info["categoria"],
                "titulo": info["titulo"],
                "severidade": info["severidade"],
                "confianca": confianca,
                "trecho": _trecho(linha),
                "explicacao": info["explicacao"],
                "correcao": info["correcao"],
            }
        )

    for numero, linha in enumerate(linhas, start=1):
        if not linha.strip() or _linha_de_comentario(linha):
            continue
        if DEFESA.search(linha):
            defesas += 1

        tem_fonte = bool(FONTE.search(linha))
        nomes_na_linha = set(IDENTIFICADOR.findall(linha))
        usa_contaminada = bool(nomes_na_linha & contaminadas)
        entrada_na_linha = tem_fonte or usa_contaminada
        confianca = "alta" if entrada_na_linha else "media"
        monta = bool(MONTAGEM.search(linha))

        # ---- PEN001 SQL -------------------------------------------------
        sql_na_linha = bool(SQL_PALAVRA.search(linha))
        destino_sql = bool(SQL_DESTINO.search(linha))
        usa_sql_montado = bool(nomes_na_linha & sql_montado)
        if (sql_na_linha and monta) or (destino_sql and monta) or (
            destino_sql and usa_sql_montado
        ):
            registrar("PEN001", numero, linha, confianca)

        # ---- PEN002 XSS -------------------------------------------------
        destino_xss = bool(XSS_DESTINO.search(linha))
        html_montado = bool(HTML_LITERAL.search(linha)) and monta
        so_echo_print = bool(re.search(r"\becho\b|\bprint\s*\(", linha)) and not re.search(
            r"innerHTML|outerHTML|document\.write|insertAdjacentHTML|"
            r"dangerouslySetInnerHTML|v-html|\|\s*safe|mark_safe|"
            r"render_template_string|res\.send|response\.write", linha)
        if destino_xss and (entrada_na_linha or (monta and not so_echo_print)
                            or "safe" in linha
                            or "mark_safe" in linha or "v-html" in linha
                            or "dangerouslySetInnerHTML" in linha):
            # innerHTML com literal puro, sem variável, não é achado.
            if not (re.search(r"innerHTML\s*=\s*[\"'`][^\"'`$+]*[\"'`]\s*;?$",
                              linha.strip())):
                registrar("PEN002", numero, linha, confianca)
        elif html_montado and entrada_na_linha:
            registrar("PEN002", numero, linha, confianca)

        # ---- PEN003 path traversal --------------------------------------
        if CAMINHO_DESTINO.search(linha) and entrada_na_linha:
            if not re.search(r"basename|secure_filename", linha):
                registrar("PEN003", numero, linha, confianca)

        # ---- PEN005 sanitização fraca -----------------------------------
        if FRACA.search(linha):
            registrar("PEN005", numero, linha, "media")

        # ---- contaminação / fontes (para as linhas seguintes) -----------
        atribuicao = ATRIBUICAO.match(linha)
        if atribuicao:
            variavel, direita = atribuicao.group(1), atribuicao.group(2)
            direita_nomes = set(IDENTIFICADOR.findall(direita))
            if SANITIZADOR.search(direita):
                contaminadas.discard(variavel)
            elif FONTE.search(direita) or (direita_nomes & contaminadas):
                contaminadas.add(variavel)
                if FONTE.search(direita) and not SANITIZADOR.search(direita):
                    fontes_pendentes.append((numero, variavel, linha))
            if SQL_PALAVRA.search(direita) and MONTAGEM.search(direita):
                sql_montado.add(variavel)

    # ---- PEN004 validação ausente (decidida com o arquivo inteiro) -------
    for numero, variavel, linha in fontes_pendentes:
        if variavel not in validadas:
            registrar("PEN004", numero, linha, "media")

    achados.sort(key=lambda a: (a["arquivo"], a["linha"], a["regra"]))
    return _resumir(achados, arquivos=1, linhas=len(linhas), defesas=defesas)


def _resumir(achados: list[dict], arquivos: int, linhas: int,
             defesas: int) -> dict:
    por_categoria: dict[str, int] = {}
    por_severidade = {"alta": 0, "media": 0, "baixa": 0}
    for achado in achados:
        por_categoria[achado["categoria"]] = (
            por_categoria.get(achado["categoria"], 0) + 1
        )
        por_severidade[achado["severidade"]] += 1
    desconto = sum(PESOS[s] * n for s, n in por_severidade.items())
    nota = max(0, 100 - desconto)
    if nota >= 90:
        veredito = "rio limpo"
    elif nota >= 70:
        veredito = "água clara, com pedras"
    elif nota >= 40:
        veredito = "rio turvo"
    else:
        veredito = "rio barrento — pare e peneire de novo"
    return {
        "ferramenta": "ARA 454 Peneira",
        "versao": VERSAO,
        "arquivos_analisados": arquivos,
        "linhas_analisadas": linhas,
        "total_achados": len(achados),
        "por_categoria": dict(sorted(por_categoria.items())),
        "por_severidade": por_severidade,
        "defesas_encontradas": defesas,
        "nota": nota,
        "veredito": veredito,
        "achados": achados,
        "aviso": (
            "Heurística sobre texto: sinal para revisar, não prova de "
            "vulnerabilidade nem de segurança. Nenhum código foi executado."
        ),
    }


def analisar_caminho(caminho: str | Path) -> dict:
    """Analisa um arquivo ou pasta local, somente leitura, sem seguir links."""
    alvo = Path(caminho).expanduser()
    if not alvo.exists():
        raise FileNotFoundError(f"caminho não encontrado: {caminho}")
    if alvo.is_symlink():
        raise ValueError("link simbólico não é seguido, por segurança")

    arquivos: list[Path] = []
    if alvo.is_file():
        arquivos = [alvo]  # arquivo apontado à mão: qualquer extensão
        base = alvo.parent
    else:
        base = alvo
        for raiz, pastas, nomes in os.walk(alvo, followlinks=False):
            pastas[:] = sorted(
                p for p in pastas
                if p not in PASTAS_IGNORADAS
                and not (Path(raiz) / p).is_symlink()
            )
            for nome in sorted(nomes):
                candidato = Path(raiz) / nome
                if candidato.suffix.lower() in EXTENSOES_CODIGO \
                        and not candidato.is_symlink():
                    arquivos.append(candidato)
            if len(arquivos) >= MAX_ARQUIVOS:
                break
        arquivos = arquivos[:MAX_ARQUIVOS]

    todos: list[dict] = []
    total_linhas = 0
    total_defesas = 0
    analisados = 0
    for arquivo in arquivos:
        try:
            if arquivo.stat().st_size > MAX_BYTES_ARQUIVO:
                continue
            bruto = arquivo.read_bytes()
        except OSError:
            continue
        if b"\x00" in bruto[:4096]:
            continue  # binário: fora da peneira
        texto = bruto.decode("utf-8", errors="replace")
        try:
            rotulo = str(arquivo.relative_to(base))
        except ValueError:
            rotulo = arquivo.name
        resultado = analisar_texto(texto[:MAX_CARACTERES_CODIGO], rotulo)
        todos.extend(resultado["achados"])
        total_linhas += resultado["linhas_analisadas"]
        total_defesas += resultado["defesas_encontradas"]
        analisados += 1

    todos.sort(key=lambda a: (a["arquivo"], a["linha"], a["regra"]))
    resumo = _resumir(todos, arquivos=analisados, linhas=total_linhas,
                      defesas=total_defesas)
    resumo["caminho"] = str(alvo)
    return resumo


# ------------------------------------------------------------ exemplo ------
# Amostra determinística da demonstração: uma lojinha propositalmente
# vulnerável. É texto para peneirar — nunca é executada.
AMOSTRA_LOJA = '''from flask import request, send_file
import sqlite3

def produto():
    nome = request.args.get("nome")
    db = sqlite3.connect("loja.db")
    linhas = db.execute("SELECT * FROM produtos WHERE nome = '" + nome + "'").fetchall()
    return "<h1>" + nome + "</h1>"

def baixar():
    arquivo = request.args.get("arquivo")
    return send_file("uploads/" + arquivo)

def limpar(texto):
    return texto.replace("'", "")
'''

AMOSTRA_BUSCA = '''const termo = req.query.termo;
document.getElementById("resultado").innerHTML = termo;
const seguro = document.getElementById("seguro");
seguro.textContent = termo;
db.query(`SELECT * FROM itens WHERE nome = '${termo}'`);
'''


def exemplo() -> dict:
    """Resultado determinístico da demonstração (loja.py + busca.js)."""
    partes = [
        analisar_texto(AMOSTRA_LOJA, "loja.py"),
        analisar_texto(AMOSTRA_BUSCA, "busca.js"),
    ]
    achados = [a for parte in partes for a in parte["achados"]]
    achados.sort(key=lambda a: (a["arquivo"], a["linha"], a["regra"]))
    resumo = _resumir(
        achados,
        arquivos=2,
        linhas=sum(p["linhas_analisadas"] for p in partes),
        defesas=sum(p["defesas_encontradas"] for p in partes),
    )
    resumo["amostra"] = {"nome": "loja.py", "codigo": AMOSTRA_LOJA}
    return resumo
