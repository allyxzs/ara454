"""Interface web da Peneira: um garimpo de rio, sem CDN nem fonte externa.

Cena: margem de areia, rio com correnteza, peneira de madeira com malha,
pedras, bateia, pá, balde e placa de madeira. As pepitas douradas que
aparecem na peneira são os achados — uma por sinal, na cor da severidade.
Todo texto vindo da análise entra no DOM via textContent (nunca innerHTML):
a ferramenta pratica o que prega.
"""

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 454 · Peneira — o que passa, o que fica</title>
<style>
  :root{
    --areia:#f4e8cf; --areia-escura:#e2d2ae; --madeira:#8a5a2b;
    --madeira-escura:#5d3c1a; --tinta:#4a3319; --rio:#2e7d8c;
    --rio-claro:#8fc9d2; --ouro:#e8a81c; --papel:#fff8e7;
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:Georgia,'Times New Roman',serif;color:var(--tinta);
       background:linear-gradient(#cfe8ec 0 180px,var(--areia) 180px)}
  header{max-width:1080px;margin:0 auto;padding:18px 20px 0}
  .placa{display:inline-block;background:repeating-linear-gradient(
      0deg,#9c6a35 0 26px,#8a5a2b 26px 28px);
    color:#fff3d6;border:4px solid var(--madeira-escura);border-radius:6px;
    padding:10px 22px;box-shadow:0 4px 0 rgba(74,51,25,.35)}
  .placa h1{margin:0;font-size:30px;letter-spacing:1px}
  .placa p{margin:2px 0 0;font-style:italic}
  main{max-width:1080px;margin:0 auto;padding:16px 20px 40px}
  .cena{position:relative;height:340px;border:3px solid var(--madeira-escura);
    border-radius:10px;overflow:hidden;background:linear-gradient(
      #bfe0e6 0 34%,#7fae6d 34% 46%,var(--areia) 46% 62%,var(--rio) 62%)}
  .sol{position:absolute;top:22px;right:44px;width:56px;height:56px;
    border-radius:50%;background:#f6c945;box-shadow:0 0 0 10px rgba(246,201,69,.35)}
  .morro{position:absolute;top:78px;left:-40px;width:420px;height:90px;
    border-radius:50%;background:#6d9c5c}
  .morro.dois{left:300px;top:92px;width:360px;background:#7fae6d}
  .arvore{position:absolute;top:96px;width:10px;height:44px;background:#6b4423}
  .arvore::before{content:"";position:absolute;left:-22px;top:-44px;
    width:54px;height:54px;border-radius:50%;background:#4e7d3a}
  .corrente{position:absolute;left:0;right:0;height:14px;border-radius:7px;
    background:repeating-linear-gradient(90deg,transparent 0 46px,
      rgba(255,255,255,.55) 46px 84px,transparent 84px 130px);
    animation:fluir 3.2s linear infinite}
  @keyframes fluir{from{background-position:0 0}to{background-position:130px 0}}
  .peneira{position:absolute;left:70px;top:118px;width:236px;height:236px;
    border-radius:50%;border:18px solid var(--madeira);
    box-shadow:inset 0 0 0 4px var(--madeira-escura),0 10px 18px rgba(0,0,0,.25);
    background:
      repeating-linear-gradient(0deg,rgba(140,110,60,.55) 0 2px,transparent 2px 16px),
      repeating-linear-gradient(90deg,rgba(140,110,60,.55) 0 2px,transparent 2px 16px),
      radial-gradient(circle at 40% 35%,#efe3c2,#d9c491)}
  .peneira.sacudindo{animation:sacudir .45s ease-in-out 3}
  @keyframes sacudir{0%,100%{transform:rotate(0)}25%{transform:rotate(-3deg)
    translateX(-5px)}75%{transform:rotate(3deg) translateX(5px)}}
  .pepita{position:absolute;width:22px;height:18px;background:var(--ouro);
    border:2px solid #9c6a08;clip-path:polygon(50% 0,100% 55%,70% 100%,15% 90%,0 40%)}
  .pepita.media{background:#d9b84a}.pepita.baixa{background:#cbb26a}
  .pedra{position:absolute;border-radius:46% 54% 52% 48%;background:#9a958c;
    border:2px solid #6f6a61}
  .bateia{position:absolute;right:120px;bottom:26px;width:150px;height:52px;
    background:radial-gradient(ellipse at 50% 30%,#c98f45,#8a5a2b 70%);
    border-radius:50%;border:4px solid var(--madeira-escura);
    display:flex;align-items:center;justify-content:center;
    color:#fff3d6;font-weight:bold;font-size:19px;text-shadow:0 1px 2px #0008}
  .pa{position:absolute;right:52px;bottom:64px;width:14px;height:120px;
    background:#a9743a;transform:rotate(24deg);border-radius:6px}
  .pa::after{content:"";position:absolute;bottom:-34px;left:-13px;width:40px;
    height:42px;background:#7d7a72;border-radius:6px 6px 20px 20px}
  .balde{position:absolute;right:300px;bottom:18px;width:58px;height:52px;
    background:linear-gradient(#b9b4aa,#8d897f);clip-path:polygon(6% 0,94% 0,84% 100%,16% 100%)}
  .legenda{position:absolute;left:340px;top:128px;max-width:330px;
    background:var(--papel);border:2px dashed var(--madeira);border-radius:8px;
    padding:12px 16px;box-shadow:0 3px 8px rgba(74,51,25,.25)}
  .legenda strong{display:block;font-size:18px;margin-bottom:4px}
  .legenda span{font-size:14.5px;line-height:1.45}
  .tabua{margin-top:18px;background:var(--papel);border:3px solid var(--madeira);
    border-radius:10px;padding:18px;box-shadow:0 4px 0 rgba(74,51,25,.25)}
  .tabua h2{margin:0 0 10px;font-size:21px}
  label{font-size:14px;font-weight:bold}
  input[type=text]{width:220px;padding:7px 9px;border:2px solid var(--areia-escura);
    border-radius:6px;font-family:inherit;background:#fff}
  textarea{width:100%;min-height:170px;margin-top:8px;padding:10px;
    border:2px solid var(--areia-escura);border-radius:6px;background:#fffdf4;
    font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13.5px}
  .acoes{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px;align-items:center}
  button{font-family:inherit;font-size:16px;cursor:pointer;border-radius:8px;
    padding:9px 20px;border:3px solid var(--madeira-escura);
    background:var(--ouro);color:#4a2f05;font-weight:bold;
    box-shadow:0 3px 0 var(--madeira-escura)}
  button:active{transform:translateY(2px);box-shadow:none}
  button.secundario{background:var(--areia);color:var(--tinta)}
  .erro{color:#8c2b12;font-weight:bold}
  .resumo{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0 6px}
  .ficha{background:var(--areia);border:2px solid var(--madeira);
    border-radius:20px;padding:5px 14px;font-size:14.5px}
  .achado{border-left:8px solid var(--ouro);background:#fffdf4;
    border-radius:6px;padding:10px 14px;margin:10px 0;
    box-shadow:0 2px 5px rgba(74,51,25,.15)}
  .achado.alta{border-left-color:#c0392b}
  .achado.media{border-left-color:#d98a1c}
  .achado.baixa{border-left-color:#b3a05a}
  .achado h3{margin:0 0 4px;font-size:16.5px}
  .achado code{display:block;background:#f1e6c8;border-radius:4px;
    padding:6px 9px;margin:6px 0;overflow-x:auto;white-space:pre;
    font-size:13px}
  .achado p{margin:4px 0;font-size:14.5px;line-height:1.45}
  footer{max-width:1080px;margin:0 auto;padding:0 20px 34px;font-size:14px}
  @media (max-width:760px){.legenda{display:none}.peneira{left:24px}
    .bateia{right:24px}.balde{display:none}}
  @media (prefers-reduced-motion:reduce){
    .corrente,.peneira.sacudindo{animation:none}}
</style>
</head>
<body>
<header>
  <div class="placa">
    <h1>ARA 454 · PENEIRA</h1>
    <p>o que passa, o que fica</p>
  </div>
</header>
<main>
  <section class="cena" aria-label="Garimpo: rio, peneira de madeira e pepitas">
    <div class="sol"></div>
    <div class="morro"></div><div class="morro dois"></div>
    <div class="arvore" style="left:520px"></div>
    <div class="arvore" style="left:610px;top:106px"></div>
    <div class="corrente" style="bottom:88px"></div>
    <div class="corrente" style="bottom:44px;animation-duration:4.4s"></div>
    <div class="corrente" style="bottom:10px;animation-duration:2.6s"></div>
    <div class="peneira" id="peneira"></div>
    <div class="pedra" style="left:36px;bottom:26px;width:64px;height:38px"></div>
    <div class="pedra" style="left:330px;bottom:14px;width:48px;height:30px"></div>
    <div class="pedra" style="right:36px;bottom:120px;width:54px;height:34px"></div>
    <div class="legenda">
      <strong>Cada pepita é um sinal.</strong>
      <span>A Peneira lê seu código como texto — nunca executa — e separa
      os sinais de SQL injection, XSS, path traversal e validação ausente.
      Heurística honesta: aponta onde olhar, não sentencia.</span>
    </div>
    <div class="balde"></div>
    <div class="pa"></div>
    <div class="bateia" id="bateia">nota —</div>
  </section>

  <section class="tabua">
    <h2>Tábua do garimpeiro</h2>
    <label for="nome">Nome do arquivo</label>
    <input type="text" id="nome" value="loja.py">
    <textarea id="codigo" aria-label="Código para analisar"
      placeholder="Cole aqui o código para peneirar…"></textarea>
    <div class="acoes">
      <button id="peneirar" type="button">Peneirar</button>
      <button id="amostra" type="button" class="secundario">Carregar exemplo</button>
      <span class="erro" id="erro" role="alert"></span>
    </div>
    <div class="resumo" id="resumo"></div>
    <div id="achados"></div>
  </section>
</main>
<footer>
  100% local: esta página e a análise rodam só em 127.0.0.1, sem rede,
  sem conta e sem executar o código colado. O trecho de cada achado aparece
  no relatório — pense antes de compartilhar o resultado.
</footer>
<script>
"use strict";
const $ = (id) => document.getElementById(id);
const POSICOES = [[38,52],[92,30],[150,58],[64,108],[128,116],[180,96],
  [44,162],[108,172],[168,158],[86,76],[146,140],[58,128]];

function mostrarPepitas(achados){
  const peneira = $("peneira");
  peneira.replaceChildren();
  achados.slice(0, POSICOES.length).forEach((achado, i) => {
    const pepita = document.createElement("div");
    pepita.className = "pepita " + achado.severidade;
    pepita.style.left = POSICOES[i][0] + "px";
    pepita.style.top = POSICOES[i][1] + "px";
    pepita.title = achado.regra + " · " + achado.titulo;
    peneira.appendChild(pepita);
  });
}

function ficha(texto){
  const span = document.createElement("span");
  span.className = "ficha";
  span.textContent = texto;
  return span;
}

function renderizar(resultado){
  $("bateia").textContent = "nota " + resultado.nota + "/100";
  mostrarPepitas(resultado.achados);
  const resumo = $("resumo");
  resumo.replaceChildren(
    ficha(resultado.total_achados + " pepita(s)"),
    ficha("altas: " + resultado.por_severidade.alta),
    ficha("médias: " + resultado.por_severidade.media),
    ficha("baixas: " + resultado.por_severidade.baixa),
    ficha("defesas: " + resultado.defesas_encontradas),
    ficha(resultado.veredito)
  );
  const lista = $("achados");
  lista.replaceChildren();
  if (!resultado.achados.length){
    const p = document.createElement("p");
    p.textContent = "Nenhum sinal na peneira. Ausência de sinal não é " +
      "certificado de segurança — é só um rio sem pepita visível.";
    lista.appendChild(p);
  }
  resultado.achados.forEach((achado) => {
    const caixa = document.createElement("article");
    caixa.className = "achado " + achado.severidade;
    const titulo = document.createElement("h3");
    titulo.textContent = achado.regra + " · " + achado.arquivo + ":" +
      achado.linha + " — " + achado.titulo + " (" + achado.severidade +
      ", confiança " + achado.confianca + ")";
    const trecho = document.createElement("code");
    trecho.textContent = achado.trecho;
    const explicacao = document.createElement("p");
    explicacao.textContent = achado.explicacao;
    const correcao = document.createElement("p");
    correcao.textContent = "Correção: " + achado.correcao;
    caixa.append(titulo, trecho, explicacao, correcao);
    lista.appendChild(caixa);
  });
}

async function peneirar(){
  $("erro").textContent = "";
  const peneira = $("peneira");
  peneira.classList.remove("sacudindo");
  void peneira.offsetWidth;
  peneira.classList.add("sacudindo");
  try{
    const resposta = await fetch("/api/analisar", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({nome: $("nome").value, codigo: $("codigo").value})
    });
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "erro na análise");
    renderizar(dados);
  }catch (erro){
    $("erro").textContent = erro.message;
  }
}

async function carregarExemplo(){
  $("erro").textContent = "";
  try{
    const resposta = await fetch("/api/exemplo");
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(dados.erro || "erro no exemplo");
    $("nome").value = dados.amostra.nome;
    $("codigo").value = dados.amostra.codigo;
    renderizar(dados);
  }catch (erro){
    $("erro").textContent = erro.message;
  }
}

$("peneirar").addEventListener("click", peneirar);
$("amostra").addEventListener("click", carregarExemplo);
carregarExemplo();
</script>
</body>
</html>
"""
