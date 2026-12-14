<p align="center">
  <img src="assets/demo.gif" alt="Demo do ARA 454 Peneira: a peneira de madeira sacode na margem do rio, as pepitas douradas dos achados surgem na malha uma a uma, a tábua de contagem enche as barras por categoria e a bateia mostra a nota 20/100" width="820">
</p>

<p align="center">
  <img src="assets/logo.svg" alt="Logo do ARA 454 Peneira" width="620">
</p>

<h1 align="center">ARA 454 · Peneira</h1>

<p align="center"><em>O que passa, o que fica.</em></p>

A **Peneira** é um validador **heurístico e 100% local** de inputs e
sanitização em código. Ela lê o seu código como **texto** — nunca executa,
importa ou compila nada — e separa as pepitas: sinais de **SQL injection**,
**XSS**, **path traversal**, **validação ausente** e **sanitização caseira
fraca**, com arquivo, linha, trecho, explicação e a correção certa de cada
contexto. De quebra, conta as defesas que já existem (parâmetros no SQL,
`escape()`, `textContent`, `basename`…) e dá uma nota de 0 a 100.

É a ferramenta de dev da família ARA 4xx para a pergunta: *"onde a entrada
do usuário encosta no meu código sem passar por validação?"* — respondida
na sua máquina, sem mandar código privado para nuvem nenhuma.

![Interface da Peneira: garimpo de rio com peneira de madeira cheia de pepitas, placa, tábua de contagem, balde, pá e bateia com a nota](assets/print.png)

## O que ela procura

| Regra | Sinal | Severidade |
|---|---|---|
| `PEN001` | SQL montado por concatenação/interpolação (`"SELECT ..." + nome`, f-string, template literal, `.format()`, `%`) chegando a `execute`/`query`/`raw` | alta |
| `PEN002` | Entrada escrita no HTML sem escape (`innerHTML =`, `document.write`, `echo $_GET`, `\|safe`, `mark_safe`, `dangerouslySetInnerHTML`, `"<h1>" + nome`) | alta |
| `PEN003` | Caminho de arquivo montado com entrada (`send_file("uploads/" + arq)`, `open(join(base, nome))`, `include $_GET`) sem `basename`/`secure_filename` | alta |
| `PEN004` | Entrada lida (`request.args`, `req.query`, `$_POST`, `input()`, `argv`…) sem validação visível para a variável no arquivo (regex, allowlist, `isdigit`, conversão de tipo) | média |
| `PEN005` | Sanitização caseira fraca (`replace("'", "")`, remover `<`/`>` na mão) | baixa |

Como ela pensa, sem mistério:

- **Rastreio simples de contaminação**: variável que recebe da entrada
  continua "suja" ao ser usada nas linhas seguintes; se passar por
  `escape()`, `int()`, `basename()`, `secure_filename()` e afins, limpa.
  Achado com entrada rastreada tem **confiança alta**; padrão sem entrada
  visível, **confiança média**.
- **Defesas contadas**: parâmetros `?`/`%s` com tupla, `escape()`,
  `textContent`, `basename`, `secure_filename`, `DOMPurify`,
  `htmlspecialchars`, `fullmatch`… aparecem como "defesas encontradas".
- **Nota**: 100 − 12×altos − 6×médios − 2×baixos (mínimo 0), com veredito
  de rio: *rio limpo*, *água clara, com pedras*, *rio turvo* ou
  *rio barrento — pare e peneire de novo*.
- **Varredura de pasta**: extensões de código comuns (`.py`, `.js`, `.ts`,
  `.php`, `.rb`, `.go`, `.java`, `.html`…), ignorando `.git`,
  `node_modules`, `__pycache__`, `venv`, `dist` e afins; não segue links
  simbólicos, pula binários e limita arquivo (512 KB), total de arquivos
  (2.000) e tamanho do código colado (200 mil caracteres).

## Como rodar

Requer apenas **Python 3.10+** (biblioteca padrão). Nada para instalar.

```bash
# demonstração determinística: lojinha vulnerável (loja.py + busca.js)
./bin/ara454 demo
./bin/ara454 demo --json

# peneirar um arquivo ou uma pasta do seu disco
./bin/ara454 scan exemplo/loja_vulneravel.txt
./bin/ara454 scan exemplo/loja_segura.txt
./bin/ara454 scan ~/meu-projeto --json
# código de saída: 1 se houver achado alto, 0 se não, 2 em erro de uso

# garimpo web (só nesta máquina)
./bin/ara454 serve            # http://127.0.0.1:4540
./bin/ara454 serve --porta 4541

# regenerar o gráfico do exemplo (byte a byte)
./bin/ara454 grafico
./bin/ara454 help
```

Também há `make demo`, `make test`, `make serve`, `make grafico`,
`make assets` e `make check` (testes + gráfico conferido com `diff`).

## O exemplo, em números

A demonstração peneira dois arquivos virtuais — `loja.py` e `busca.js` —
de uma lojinha propositalmente vulnerável. Resultado determinístico,
sempre o mesmo:

- **9 achados**: 5 altos, 3 médios, 1 baixo
- SQL injection ×2, XSS ×2, path traversal ×1, validação ausente ×3,
  sanitização fraca ×1
- **1 defesa** reconhecida (o `textContent` do `busca.js`)
- **nota 20/100** — *rio barrento — pare e peneire de novo*

![Gráfico do exemplo: barras por categoria e a peneira com as 9 pepitas](assets/grafico.svg)

O `assets/grafico.svg` é gerado pelo próprio código a partir desse
exemplo, sem relógio nem sorte: `./bin/ara454 grafico /tmp/g.svg` seguido
de `diff assets/grafico.svg /tmp/g.svg` não mostra diferença — byte a
byte. Os arquivos em `exemplo/` são a mesma lojinha em versão vulnerável
e segura, como texto para peneirar (não execute: são amostras).

## Interface e API

A página é um **garimpo de rio**: placa de madeira, correnteza animada,
peneira de madeira com malha que sacode ao analisar, **uma pepita dourada
por achado** (com ponto na cor da severidade), pedras, balde, pá e a
**bateia** com a nota. Você cola o código na tábua do garimpeiro, clica
em *Peneirar* e lê cada achado com trecho, explicação e correção. Sem
CDN, sem fonte externa, sem imagem remota — e todo texto da análise entra
na página via `textContent`, nunca `innerHTML`: a ferramenta pratica o
que prega.

API JSON local (servidor preso a `127.0.0.1`, porta 4540):

| Rota | Método | Resposta |
|---|---|---|
| `/` | GET | interface do garimpo (HTML) |
| `/api/saude` | GET | `{"ok": true, ...}` |
| `/api/exemplo` | GET | análise determinística da amostra |
| `/api/analisar` | POST | `{"codigo": "...", "nome": "app.py"}` **ou** `{"caminho": "/pasta/local"}` |

Erros sempre em JSON (`{"erro": "..."}`): **400** entrada inválida
(JSON quebrado, código vazio, `codigo` e `caminho` juntos, caminho
inexistente, corpo acima do limite), **404** rota desconhecida e
**405** método não permitido na rota.

## Privacidade

- **100% local**: sem rede, sem conta, sem telemetria. O servidor escuta
  só em `127.0.0.1` e não há opção para mudar isso.
- **Nada é executado**: o código analisado é lido como texto, linha a
  linha. Sem `eval`, sem import, sem compilar, sem abrir o que ele abriria.
- **Somente leitura**: `scan` não escreve nos arquivos analisados e não
  segue links simbólicos.
- **O relatório contém trechos do seu código** (a linha de cada achado,
  cortada em 160 caracteres). Pense antes de colar o resultado em issue
  pública — a pepita pode revelar o veio.

## Limitações honestas

Isto é **heurística sobre texto**, não análise de fluxo de dados de
verdade nem substituto de revisão de segurança:

- **Falso positivo existe**: concatenar uma tabela fixa, `innerHTML` com
  constante montada, caminho vindo de configuração confiável — a Peneira
  sinaliza e você julga. Por isso cada achado traz confiança e explicação.
- **Falso negativo também**: entrada que atravessa funções, arquivos ou
  frameworks com outros nomes de fonte/destino pode passar despercebida;
  o rastreio é por arquivo e por nome de variável, sem entender escopo.
- Ela **não prova** vulnerabilidade nem segurança: nota 100 é "nenhum
  sinal visível", não certificado. Para o veredito final, revisão humana
  e, quando fizer sentido, um scanner SAST completo.
- A nota é uma régua simples e declarada (pesos acima), útil para
  comparar o antes/depois da mesma base — não uma métrica universal.

## Estrutura

```
bin/ara454               lançador (sem instalar nada)
src/peneira/core.py      regras PEN001–PEN005, contaminação, nota, exemplo
src/peneira/report.py    relatório em texto e grafico.svg determinístico
src/peneira/web.py       o garimpo (HTML/CSS/JS inline, sem CDN)
src/peneira/server.py    HTTP local 127.0.0.1:4540 e API JSON
src/peneira/cli.py       demo / scan / serve / grafico / help
tests/test_peneira.py    29 testes (unittest)
tools/make_assets.py     gera print.png e demo.gif (820×460, PIL)
exemplo/                 lojinha vulnerável e segura (texto, não execute)
assets/                  logo.svg, demo.gif, print.png, grafico.svg
```

## Testes

```bash
make test    # 29 testes: regras, exemplo, CLI, servidor 200/400/404/405
make check   # testes + grafico.svg byte a byte + demo
```

## Licença

MIT — veja [LICENSE](LICENSE). Feito por allyxzs, na família ARA 4xx de
ferramentas de dev locais e privadas.
