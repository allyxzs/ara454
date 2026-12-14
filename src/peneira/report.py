"""Relatório em texto e gráfico SVG determinístico da Peneira."""

from __future__ import annotations

from xml.sax.saxutils import escape as escapar_xml

ROTULOS = {
    "sql-injection": "SQL injection",
    "xss": "XSS",
    "path-traversal": "Path traversal",
    "validacao-ausente": "Validação ausente",
    "sanitizacao-fraca": "Sanitização fraca",
}
ORDEM = list(ROTULOS)


def relatorio_texto(resultado: dict) -> str:
    linhas = [
        "ARA 454 · PENEIRA — o que passa, o que fica",
        "=" * 52,
        f"arquivos analisados : {resultado['arquivos_analisados']}",
        f"linhas lidas        : {resultado['linhas_analisadas']}",
        f"achados (pepitas)   : {resultado['total_achados']}",
        f"defesas encontradas : {resultado['defesas_encontradas']}",
        f"nota                : {resultado['nota']}/100 — {resultado['veredito']}",
        "",
    ]
    if not resultado["achados"]:
        linhas.append("Nenhum sinal na peneira. (Heurística: ausência de")
        linhas.append("sinal não é certificado de segurança.)")
    for achado in resultado["achados"]:
        linhas.append(
            f"[{achado['severidade'].upper():5}] {achado['regra']} "
            f"{achado['arquivo']}:{achado['linha']} — {achado['titulo']} "
            f"(confiança {achado['confianca']})"
        )
        linhas.append(f"        {achado['trecho']}")
        linhas.append(f"        correção: {achado['correcao']}")
    linhas.append("")
    linhas.append(resultado["aviso"])
    return "\n".join(linhas) + "\n"


def grafico_svg(resultado: dict) -> str:
    """SVG do exemplo: barras por categoria + nota. Sem relógio, sem sorte:
    a mesma entrada gera os mesmos bytes."""
    por_categoria = resultado["por_categoria"]
    maior = max([por_categoria.get(c, 0) for c in ORDEM] + [1])
    nota = resultado["nota"]
    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="460" '
        'viewBox="0 0 820 460" role="img" '
        'aria-label="Gráfico do ARA 454 Peneira">',
        "<title>ARA 454 Peneira — achados do exemplo por categoria</title>",
        '<rect width="820" height="460" fill="#f4e8cf"/>',
        '<rect y="330" width="820" height="130" fill="#2e7d8c"/>',
        '<path d="M0 352 Q 60 338 120 352 T 240 352 T 360 352 T 480 352 '
        'T 600 352 T 720 352 T 840 352" fill="none" stroke="#bfe6ea" '
        'stroke-width="4"/>',
        '<path d="M0 392 Q 60 378 120 392 T 240 392 T 360 392 T 480 392 '
        'T 600 392 T 720 392 T 840 392" fill="none" stroke="#8fc9d2" '
        'stroke-width="4"/>',
        '<text x="36" y="52" font-family="Georgia, serif" font-size="30" '
        'font-weight="bold" fill="#4a3319">ARA 454 · Peneira</text>',
        '<text x="36" y="80" font-family="Georgia, serif" font-size="16" '
        'font-style="italic" fill="#7a5a2e">o que passa, o que fica — '
        "achados do exemplo</text>",
    ]
    # Peneira: aro de madeira + malha, com uma pepita por achado.
    cx, cy, raio = 688, 168, 92
    partes.append(
        f'<circle cx="{cx}" cy="{cy}" r="{raio}" fill="#e9dcc0" '
        'stroke="#8a5a2b" stroke-width="14"/>'
    )
    for desloc in range(-60, 61, 20):
        partes.append(
            f'<line x1="{cx + desloc}" y1="{cy - 78}" x2="{cx + desloc}" '
            f'y2="{cy + 78}" stroke="#b99b62" stroke-width="2"/>'
        )
        partes.append(
            f'<line x1="{cx - 78}" y1="{cy + desloc}" x2="{cx + 78}" '
            f'y2="{cy + desloc}" stroke="#b99b62" stroke-width="2"/>'
        )
    posicoes = [(-42, -30), (8, -48), (44, -18), (-18, 2), (30, 22),
                (-48, 34), (2, 48), (52, 44), (-6, -8), (18, -2)]
    for indice in range(min(resultado["total_achados"], len(posicoes))):
        dx, dy = posicoes[indice]
        partes.append(
            f'<polygon points="{cx + dx},{cy + dy - 11} {cx + dx + 10},'
            f'{cy + dy + 4} {cx + dx - 2},{cy + dy + 12} {cx + dx - 12},'
            f'{cy + dy - 2}" fill="#e8a81c" stroke="#9c6a08" '
            'stroke-width="2"/>'
        )
    partes.append(
        f'<text x="{cx}" y="{cy + raio + 34}" text-anchor="middle" '
        'font-family="Georgia, serif" font-size="17" fill="#4a3319">'
        f'nota {nota}/100 · {escapar_xml(resultado["veredito"])}</text>'
    )
    # Barras por categoria.
    y = 118
    for categoria in ORDEM:
        valor = por_categoria.get(categoria, 0)
        largura = int(300 * valor / maior) if valor else 0
        partes.append(
            f'<text x="36" y="{y + 16}" font-family="Verdana, sans-serif" '
            f'font-size="14" fill="#4a3319">{ROTULOS[categoria]}</text>'
        )
        partes.append(
            f'<rect x="216" y="{y}" width="300" height="20" rx="4" '
            'fill="#e2d2ae"/>'
        )
        if largura:
            partes.append(
                f'<rect x="216" y="{y}" width="{largura}" height="20" '
                'rx="4" fill="#c47b12"/>'
            )
        partes.append(
            f'<text x="528" y="{y + 16}" font-family="Verdana, sans-serif" '
            f'font-size="14" font-weight="bold" fill="#4a3319">{valor}</text>'
        )
        y += 40
    partes.append(
        '<text x="36" y="436" font-family="Verdana, sans-serif" '
        'font-size="13" fill="#eaf7f8">heurística local sobre texto — '
        "nenhum código foi executado</text>"
    )
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
