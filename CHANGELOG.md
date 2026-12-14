# Changelog

## 1.0.0 — 2026-12-14

- Primeira versão do ARA 454 Peneira.
- Validador heurístico local de inputs/sanitização em Python (só
  biblioteca padrão): sinais de SQL injection (PEN001), XSS (PEN002),
  path traversal (PEN003), validação ausente (PEN004) e sanitização
  caseira fraca (PEN005), com rastreio simples de variáveis vindas da
  entrada e contagem das defesas reconhecidas.
- O código analisado é lido como texto e nunca é executado, importado
  ou compilado.
- CLI `bin/ara454` com `demo`, `scan`, `serve`, `grafico` e `help`;
  `scan` sai com código 1 quando há achado de severidade alta.
- Interface web em forma de garimpo de rio (peneira, pepitas, bateia)
  em `127.0.0.1:4540`, sem CDN, com API JSON
  (`/api/saude`, `/api/exemplo`, `/api/analisar`) e erros 400/404/405.
- Exemplo determinístico: lojinha vulnerável com 9 achados
  (5 altos, 3 médios, 1 baixo), nota 20/100.
- 29 testes, gráfico SVG regenerável byte a byte e assets 820×460.
