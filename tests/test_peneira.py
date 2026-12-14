"""Testes do ARA 454 Peneira (unittest, só biblioteca padrão)."""

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from peneira import core
from peneira.cli import main as cli_main
from peneira.report import grafico_svg, relatorio_texto
from peneira.server import criar_servidor
from peneira.web import PAGINA

SEGURO = '''
import re
from markupsafe import escape
from werkzeug.utils import secure_filename

def produto():
    nome = request.args.get("nome", "")
    if not re.fullmatch(r"[A-Za-z ]+", nome):
        raise ValueError("nome inválido")
    linhas = db.execute("SELECT * FROM produtos WHERE nome = ?", (nome,))
    return escape(nome)

def baixar():
    arquivo = secure_filename(request.args.get("arquivo", ""))
    return send_file(os.path.join("uploads", arquivo))
'''


def regras(resultado):
    return [a["regra"] for a in resultado["achados"]]


class TestExemplo(unittest.TestCase):
    def test_demo_deterministica(self):
        um, dois = core.exemplo(), core.exemplo()
        self.assertEqual(um, dois)
        self.assertEqual(um["total_achados"], 9)
        self.assertEqual(um["por_severidade"],
                         {"alta": 5, "media": 3, "baixa": 1})
        self.assertEqual(um["por_categoria"], {
            "path-traversal": 1, "sanitizacao-fraca": 1,
            "sql-injection": 2, "validacao-ausente": 3, "xss": 2,
        })
        self.assertEqual(um["nota"], 20)
        self.assertEqual(um["defesas_encontradas"], 1)
        self.assertEqual(um["arquivos_analisados"], 2)
        self.assertEqual(um["linhas_analisadas"], 20)

    def test_relatorio_texto(self):
        texto = relatorio_texto(core.exemplo())
        self.assertIn("nota                : 20/100", texto)
        self.assertIn("PEN001 loja.py:7", texto)
        self.assertIn("Nenhum código foi executado", texto)

    def test_grafico_deterministico(self):
        svg = grafico_svg(core.exemplo())
        self.assertEqual(svg, grafico_svg(core.exemplo()))
        self.assertIn('width="820" height="460"', svg)
        self.assertIn("nota 20/100", svg)


class TestRegras(unittest.TestCase):
    def test_sql_concatenado_com_entrada(self):
        codigo = 'nome = request.args.get("n")\ndb.execute("SELECT " + nome)\n'
        resultado = core.analisar_texto(codigo, "a.py")
        sql = [a for a in resultado["achados"] if a["regra"] == "PEN001"]
        self.assertEqual(len(sql), 1)
        self.assertEqual(sql[0]["confianca"], "alta")
        self.assertEqual(sql[0]["linha"], 2)

    def test_sql_parametrizado_nao_flagra(self):
        codigo = ('nome = request.args.get("n", "")\n'
                  'if nome.isalpha():\n'
                  '    db.execute("SELECT * FROM t WHERE n = ?", (nome,))\n')
        resultado = core.analisar_texto(codigo, "a.py")
        self.assertNotIn("PEN001", regras(resultado))
        self.assertGreaterEqual(resultado["defesas_encontradas"], 1)

    def test_sql_montado_em_variavel(self):
        codigo = ('q = f"SELECT * FROM t WHERE id = {ident}"\n'
                  'db.execute(q)\n')
        resultado = core.analisar_texto(codigo, "a.py")
        self.assertEqual(regras(resultado).count("PEN001"), 2)

    def test_xss_innerhtml_e_textcontent(self):
        codigo = ('const t = req.query.t;\n'
                  'el.innerHTML = t;\n'
                  'el2.textContent = t;\n'
                  'el3.innerHTML = "<b>fixo</b>";\n')
        resultado = core.analisar_texto(codigo, "a.js")
        xss = [a for a in resultado["achados"] if a["regra"] == "PEN002"]
        self.assertEqual(len(xss), 1)
        self.assertEqual(xss[0]["linha"], 2)

    def test_xss_php_echo(self):
        resultado = core.analisar_texto("echo $_GET['nome'];\n", "a.php")
        self.assertIn("PEN002", regras(resultado))

    def test_path_traversal_e_basename(self):
        codigo = ('arq = request.args.get("a")\n'
                  'open("uploads/" + arq)\n'
                  'open("uploads/" + os.path.basename(arq))\n')
        resultado = core.analisar_texto(codigo, "a.py")
        caminhos = [a for a in resultado["achados"]
                    if a["regra"] == "PEN003"]
        self.assertEqual(len(caminhos), 1)
        self.assertEqual(caminhos[0]["linha"], 2)

    def test_validacao_ausente_e_presente(self):
        sem = core.analisar_texto('x = input("nome: ")\nprint(x)\n', "a.py")
        self.assertIn("PEN004", regras(sem))
        com = core.analisar_texto(
            'x = input("idade: ")\nif x.isdigit():\n    print(x)\n', "a.py")
        self.assertNotIn("PEN004", regras(com))

    def test_conversao_de_tipo_sanitiza(self):
        codigo = ('idade = int(request.args.get("idade", "0"))\n'
                  'db.execute("SELECT * FROM t WHERE idade = " + str(idade))\n')
        resultado = core.analisar_texto(codigo, "a.py")
        self.assertNotIn("PEN004", regras(resultado))
        sql = [a for a in resultado["achados"] if a["regra"] == "PEN001"]
        self.assertEqual(sql[0]["confianca"], "media")  # monta, mas convertido

    def test_sanitizacao_fraca(self):
        codigo = 'limpo = texto.replace("<", "").replace(">", "")\n'
        resultado = core.analisar_texto(codigo, "a.py")
        self.assertEqual(regras(resultado).count("PEN005"), 1)

    def test_codigo_seguro_sem_achados(self):
        resultado = core.analisar_texto(SEGURO, "seguro.py")
        self.assertEqual(resultado["total_achados"], 0)
        self.assertEqual(resultado["nota"], 100)
        self.assertEqual(resultado["veredito"], "rio limpo")
        self.assertGreaterEqual(resultado["defesas_encontradas"], 3)

    def test_comentario_nao_flagra(self):
        codigo = '# db.execute("SELECT " + nome)  # exemplo ruim\nx = 1\n'
        resultado = core.analisar_texto(codigo, "a.py")
        self.assertEqual(resultado["total_achados"], 0)

    def test_nunca_executa_o_codigo(self):
        # Se executasse, isto levantaria/criaria arquivo. Só pode ler texto.
        codigo = 'raise SystemExit("executou!")\nimport os; os._exit(9)\n'
        resultado = core.analisar_texto(codigo, "perigoso.py")
        self.assertEqual(resultado["arquivos_analisados"], 1)

    def test_limite_de_tamanho(self):
        with self.assertRaises(ValueError):
            core.analisar_texto("x" * (core.MAX_CARACTERES_CODIGO + 1))


class TestCaminho(unittest.TestCase):
    def test_pasta_ignora_lixo_e_binario(self):
        with tempfile.TemporaryDirectory() as pasta:
            base = Path(pasta)
            (base / "app.py").write_text(core.AMOSTRA_LOJA, encoding="utf-8")
            (base / "nota.txt").write_text("SELECT " + "x", encoding="utf-8")
            (base / "binario.py").write_bytes(b"\x00\x01SELECT")
            (base / "node_modules").mkdir()
            (base / "node_modules" / "lib.js").write_text(
                "el.innerHTML = req.query.x;\n", encoding="utf-8")
            resultado = core.analisar_caminho(base)
            self.assertEqual(resultado["arquivos_analisados"], 1)
            self.assertEqual(resultado["total_achados"], 6)

    def test_arquivo_explicito_qualquer_extensao(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "amostra.txt"
            arquivo.write_text(core.AMOSTRA_BUSCA, encoding="utf-8")
            resultado = core.analisar_caminho(arquivo)
            self.assertEqual(resultado["total_achados"], 3)

    def test_caminho_inexistente(self):
        with self.assertRaises(FileNotFoundError):
            core.analisar_caminho("/nao/existe/mesmo-454")


class TestCli(unittest.TestCase):
    def test_help_e_demo(self):
        self.assertEqual(cli_main(["help"]), 0)
        self.assertEqual(cli_main([]), 0)
        self.assertEqual(cli_main(["demo"]), 0)
        self.assertEqual(cli_main(["demo", "--json"]), 0)

    def test_comando_desconhecido(self):
        self.assertEqual(cli_main(["voar"]), 2)
        self.assertEqual(cli_main(["scan"]), 2)
        self.assertEqual(cli_main(["scan", "/nao/existe-454"]), 2)
        self.assertEqual(cli_main(["serve", "--porta", "abc"]), 2)

    def test_scan_saida_1_com_achado_alto(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "app.py"
            arquivo.write_text(core.AMOSTRA_LOJA, encoding="utf-8")
            self.assertEqual(cli_main(["scan", str(arquivo)]), 1)
            arquivo.write_text(SEGURO, encoding="utf-8")
            self.assertEqual(cli_main(["scan", str(arquivo)]), 0)

    def test_grafico_escreve_svg(self):
        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / "g.svg"
            self.assertEqual(cli_main(["grafico", str(destino)]), 0)
            self.assertEqual(destino.read_text(encoding="utf-8"),
                             grafico_svg(core.exemplo()))


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)  # porta livre, só loopback
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _pedir(self, rota, metodo="GET", corpo=None):
        dados = None
        cabecalhos = {}
        if corpo is not None:
            dados = corpo if isinstance(corpo, bytes) else json.dumps(
                corpo).encode("utf-8")
            cabecalhos["Content-Type"] = "application/json"
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}", data=dados,
            headers=cabecalhos, method=metodo)
        try:
            with urllib.request.urlopen(pedido, timeout=5) as resposta:
                return resposta.status, resposta.read().decode("utf-8")
        except urllib.error.HTTPError as erro:
            return erro.code, erro.read().decode("utf-8")

    def test_pagina_sem_cdn(self):
        status, corpo = self._pedir("/")
        self.assertEqual(status, 200)
        self.assertIn("PENEIRA", corpo)
        self.assertNotIn("http://", corpo)
        self.assertNotIn("https://", corpo)
        self.assertIn("textContent", corpo)

    def test_saude_e_exemplo(self):
        status, corpo = self._pedir("/api/saude")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        status, corpo = self._pedir("/api/exemplo")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["total_achados"], 9)

    def test_analisar_codigo(self):
        status, corpo = self._pedir(
            "/api/analisar", "POST",
            {"nome": "x.py", "codigo": core.AMOSTRA_LOJA})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["total_achados"], 6)

    def test_analisar_erros_400(self):
        for corpo in (b"nao-json", {}, {"codigo": ""},
                      {"codigo": "x=1", "caminho": "/tmp"},
                      {"caminho": "/nao/existe-454"}, {"codigo": 42}):
            status, texto = self._pedir("/api/analisar", "POST", corpo)
            self.assertEqual(status, 400, corpo)
            self.assertIn("erro", json.loads(texto))

    def test_404_e_405(self):
        self.assertEqual(self._pedir("/nada")[0], 404)
        self.assertEqual(self._pedir("/api/analisar")[0], 405)
        self.assertEqual(self._pedir("/", "POST", {})[0], 405)
        self.assertEqual(self._pedir("/api/saude", "DELETE")[0], 405)
        self.assertEqual(self._pedir("/nada", "PUT")[0], 404)


class TestPagina(unittest.TestCase):
    def test_objeto_garimpo(self):
        for marca in ("peneira", "pepita", "bateia", "corrente", "placa",
                      "o que passa, o que fica"):
            self.assertIn(marca, PAGINA)


if __name__ == "__main__":
    unittest.main()
