#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena do garimpo desenhada à mão em código: rio com correnteza, peneira
de madeira sacudindo, pedras, pepitas (os 9 achados do exemplo) surgindo
na malha, placa de madeira, bateia com a nota e tábua de contagem.
Determinístico: mesmas posições sempre.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
LARGURA, ALTURA = 820, 460

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_ITALICO = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_NEGRITO = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def fonte(caminho, tamanho):
    return ImageFont.truetype(caminho, tamanho)


PEPITAS = [(150, 218), (212, 190), (268, 224), (178, 272), (242, 282),
           (300, 262), (150, 320), (216, 330), (282, 318)]
CORES_PEPITA = ["#c0392b", "#c0392b", "#c0392b", "#c0392b", "#c0392b",
                "#d98a1c", "#d98a1c", "#d98a1c", "#b3a05a"]


def desenhar(quadro=0, total=1):
    img = Image.new("RGB", (LARGURA, ALTURA), "#cfe8ec")
    d = ImageDraw.Draw(img, "RGBA")
    progresso = quadro / max(total - 1, 1)

    # céu, sol e morros
    d.rectangle([0, 0, LARGURA, 150], fill="#cfe8ec")
    d.ellipse([716, 18, 776, 78], fill="#f6c945")
    d.ellipse([704, 6, 788, 90], outline=(246, 201, 69, 120), width=8)
    d.ellipse([-120, 74, 360, 196], fill="#6d9c5c")
    d.ellipse([240, 92, 700, 210], fill="#7fae6d")
    for x, y in [(508, 108), (596, 118), (664, 104)]:
        d.rectangle([x - 4, y, x + 4, y + 38], fill="#6b4423")
        d.ellipse([x - 27, y - 48, x + 27, y + 6], fill="#4e7d3a")
        d.ellipse([x - 16, y - 58, x + 18, y - 14], fill="#5d8f47")

    # margem de areia e rio
    d.rectangle([0, 150, LARGURA, 292], fill="#f4e8cf")
    d.rectangle([0, 292, LARGURA, ALTURA], fill="#2e7d8c")
    for i in range(46):
        x = (i * 173) % LARGURA
        y = 168 + (i * 37) % 108
        d.ellipse([x, y, x + 5, y + 3], fill="#e2d2ae")
    desloc = int(progresso * 90)
    for linha, y in enumerate((318, 362, 408, 442)):
        for x in range(-90, LARGURA, 90):
            inicio = x + (desloc if linha % 2 == 0 else -desloc)
            d.arc([inicio, y - 9, inicio + 62, y + 9], 0, 180,
                  fill="#bfe6ea", width=4)

    # pedras na margem e no rio
    for x, y, w, h in [(26, 330, 76, 42), (356, 418, 58, 34),
                       (748, 252, 62, 36), (398, 262, 44, 26)]:
        d.ellipse([x, y, x + w, y + h], fill="#9a958c", outline="#6f6a61",
                  width=3)
        d.ellipse([x + 8, y + 6, x + w // 2, y + h // 2], fill="#b3aea4")

    # placa de madeira
    d.rectangle([30, 24, 372, 96], fill="#8a5a2b", outline="#5d3c1a", width=5)
    for y in (48, 72):
        d.line([34, y, 368, y], fill="#7a4e24", width=3)
    d.text((48, 32), "ARA 454 · PENEIRA", font=fonte(SERIF, 27),
           fill="#fff3d6")
    d.text((50, 66), "o que passa, o que fica",
           font=fonte(SERIF_ITALICO, 17), fill="#ffe9b8")
    for x, y in [(42, 36), (356, 36), (42, 84), (356, 84)]:
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill="#d9c491")

    # peneira sacudindo (aro, malha recortada no círculo, pepitas)
    sacudida = int(math.sin(progresso * math.pi * 6) * 7) if total > 1 else 0
    cx, cy, raio = 222 + sacudida, 262, 112
    malha = Image.new("RGBA", (raio * 2, raio * 2), (0, 0, 0, 0))
    md = ImageDraw.Draw(malha)
    md.ellipse([0, 0, raio * 2, raio * 2], fill="#e9dcc0")
    for passo in range(0, raio * 2, 15):
        md.line([passo, 0, passo, raio * 2], fill="#b99b62", width=2)
        md.line([0, passo, raio * 2, passo], fill="#b99b62", width=2)
    mascara = Image.new("L", (raio * 2, raio * 2), 0)
    ImageDraw.Draw(mascara).ellipse([6, 6, raio * 2 - 6, raio * 2 - 6],
                                    fill=255)
    img.paste(malha, (cx - raio, cy - raio), mascara)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - raio, cy - raio, cx + raio, cy + raio],
              outline="#8a5a2b", width=20)
    d.ellipse([cx - raio - 8, cy - raio - 8, cx + raio + 8, cy + raio + 8],
              outline="#5d3c1a", width=4)
    visiveis = 9 if total == 1 else min(9, int(progresso * 11))
    for (x, y), cor in zip(PEPITAS[:visiveis], CORES_PEPITA):
        px, py = x + sacudida, y
        d.polygon([(px, py - 13), (px + 13, py + 3), (px + 3, py + 14),
                   (px - 13, py + 5)], fill="#e8a81c", outline="#9c6a08",
                  width=2)
        d.ellipse([px - 3, py - 8, px + 4, py - 1], fill="#ffd968")
        d.ellipse([px + 8, py + 8, px + 15, py + 15], fill=cor)

    # balde e pá
    d.polygon([(452, 392), (512, 392), (502, 446), (462, 446)],
              fill="#a8a49a", outline="#6f6a61", width=3)
    d.arc([456, 366, 508, 404], 180, 360, fill="#6f6a61", width=4)
    d.line([560, 330, 596, 424], fill="#a9743a", width=13)
    d.polygon([(578, 416), (618, 424), (608, 456), (584, 452)],
              fill="#7d7a72", outline="#55524b", width=3)

    # bateia com a nota
    d.ellipse([606, 376, 786, 442], fill="#8a5a2b", outline="#5d3c1a",
              width=5)
    d.ellipse([626, 386, 766, 430], fill="#c98f45")
    d.text((696, 408), "nota 20/100", font=fonte(SERIF, 21),
           fill="#fff3d6", anchor="mm")

    # tábua de contagem
    d.rounded_rectangle([420, 116, 788, 316], radius=10, fill="#fff8e7",
                        outline="#8a5a2b", width=4)
    d.text((442, 130), "pepitas do exemplo", font=fonte(SERIF, 21),
           fill="#4a3319")
    contagem = visiveis
    d.text((766, 130), f"{contagem}/9", font=fonte(SANS_NEGRITO, 20),
           fill="#c47b12", anchor="ra")
    linhas = [("SQL injection", 2, "#c0392b"), ("XSS", 2, "#c0392b"),
              ("Path traversal", 1, "#c0392b"),
              ("Validação ausente", 3, "#d98a1c"),
              ("Sanitização fraca", 1, "#b3a05a")]
    y = 168
    for rotulo, valor, cor in linhas:
        d.text((442, y), rotulo, font=fonte(SANS, 15), fill="#4a3319")
        d.rounded_rectangle([596, y + 2, 736, y + 17], radius=4,
                            fill="#e2d2ae")
        fator = 1.0 if total == 1 else min(1.0, progresso * 1.4 + 0.2)
        largura = int(140 * valor / 3 * fator)
        if largura > 4:
            d.rounded_rectangle([596, y + 2, 596 + largura, y + 17],
                                radius=4, fill=cor)
        d.text((744, y), str(valor), font=fonte(SANS_NEGRITO, 15),
               fill="#4a3319")
        y += 27
    d.text((442, 306), "heurística local — nada foi executado",
           font=fonte(SERIF_ITALICO, 14), fill="#7a5a2e", anchor="lm")
    return img


def main():
    destino = RAIZ / "assets"
    destino.mkdir(exist_ok=True)
    desenhar().save(destino / "print.png")
    quadros = [desenhar(i, 24) for i in range(24)]
    quadros[0].save(destino / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=110, loop=0)
    print("assets gerados: print.png e demo.gif (820x460)")


if __name__ == "__main__":
    main()
