import glob
import json
import os
import subprocess
import sys
import time
import traceback
import urllib.request
import webbrowser
from datetime import datetime, timedelta

try:
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos
except ImportError:
    print("Instalando dependencia necessaria (fpdf2) pela primeira vez...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "fpdf2"])
    from fpdf import FPDF
    from fpdf.enums import XPos, YPos

PASTA_SCRIPT = os.path.dirname(os.path.abspath(__file__))
PASTA_SAIDA = os.path.join(PASTA_SCRIPT, "Relatorios_IGPM")
ARQUIVO_LOG = os.path.join(PASTA_SAIDA, "historico_execucoes.json")
ARQUIVO_HTML = os.path.join(PASTA_SAIDA, "calculadora_igpm.html")
ARQUIVO_TEMPLATE_HTML = os.path.join(PASTA_SCRIPT, "calculadora_template.html")

# Placeholders suportados em calculadora_template.html:
# __PERIODO_TXT__, __ULTIMO_DATA__, __NOME_PDF__, __ACUM_12M__,
# __FATOR_REAL_FMT__, __FATOR_CONTR_FMT__, __NOTA_CONTRATUAL__,
# __ULTIMO_VALOR_TXT__, __AVISO_DEFLACAO__, __FATOR_CONTR_RAW__, __SERIE_JSON__
TEMPLATE_HTML_PADRAO = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Calculadora IGP-M - Reajuste Anual</title>
  <style>
    * { box-sizing: border-box; font-family: Arial, Helvetica, sans-serif; }
    body {
      margin: 0;
      padding: 24px;
      background: #f1f5f9;
      color: #0f172a;
    }
    .container {
      max-width: 840px;
      margin: 0 auto;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
    }
    .topo {
      background: #143052;
      color: #ffffff;
      padding: 18px 22px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .topo h1 { margin: 0; font-size: 18px; }
    .topo p { margin: 4px 0 0; font-size: 12px; color: #cbd5e1; }
    .btn-pdf {
      background: #ffffff;
      color: #143052;
      text-decoration: none;
      font-weight: bold;
      font-size: 12px;
      padding: 8px 12px;
      border-radius: 5px;
    }
    .conteudo { padding: 20px 22px; }
    .resumo {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-bottom: 16px;
    }
    .card {
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 12px;
    }
    .card span { font-size: 11px; color: #64748b; font-weight: bold; display: block; }
    .card strong { font-size: 20px; color: #143052; display: block; margin-top: 4px; }
    .card small { font-size: 11px; color: #475569; }
    .abas {
      display: flex;
      gap: 8px;
      margin-bottom: 12px;
    }
    .aba-btn {
      border: 1px solid #cbd5e1;
      background: #f8fafc;
      color: #334155;
      font-weight: bold;
      font-size: 12px;
      padding: 8px 14px;
      border-radius: 6px 6px 0 0;
      cursor: pointer;
    }
    .aba-btn.ativa {
      background: #143052;
      color: #ffffff;
      border-color: #143052;
    }
    .calc-box {
      background: #f8fafc;
      border: 1px solid #94a3b8;
      border-radius: 6px;
      padding: 16px;
    }
    .form-grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      margin-bottom: 12px;
    }
    label { display: block; font-size: 12px; font-weight: bold; margin-bottom: 5px; color: #1e293b; }
    input[type="text"] {
      width: 100%;
      font-size: 18px;
      font-weight: bold;
      padding: 8px 11px;
      border: 2px solid #1e407c;
      border-radius: 6px;
      background: #ffffff;
      color: #0f172a;
    }
    .atalhos {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 10px;
    }
    .atalhos button {
      border: 1px solid #cbd5e1;
      background: #ffffff;
      color: #143052;
      font-weight: bold;
      font-size: 12px;
      padding: 5px 10px;
      border-radius: 4px;
      cursor: pointer;
    }
    .atalhos button:hover { background: #e2e8f0; }
    .resultado-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 12px;
      margin-top: 16px;
    }
    .res-item {
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 12px;
    }
    .res-item span { font-size: 11px; color: #64748b; font-weight: bold; display: block; }
    .res-item strong { font-size: 20px; color: #15803d; display: block; margin-top: 4px; }
    .res-item small { font-size: 11px; color: #475569; display: block; margin-top: 3px; }
    .nota { margin-top: 12px; font-size: 12px; color: #334155; }
    .alerta-campo { margin-top: 6px; font-size: 11px; color: #b45309; font-weight: bold; }
    .oculto { display: none; }
  </style>
</head>
<body>
  <div class="container">
    <div class="topo">
      <div>
        <h1>Calculadora de Reajuste Anual - IGP-M</h1>
        <p>BCB SGS Série 189 | Período 12m: __PERIODO_TXT__ | Último fechamento: __ULTIMO_DATA__</p>
      </div>
      <a class="btn-pdf" href="__NOME_PDF__">Abrir PDF do Dia</a>
    </div>
    <div class="conteudo">
      <div class="resumo">
        <div class="card">
          <span>ACUMULADO 12 MESES</span>
          <strong>__ACUM_12M__</strong>
          <small>Fator real: __FATOR_REAL_FMT__</small>
        </div>
        <div class="card">
          <span>FATOR CONTRATUAL</span>
          <strong>__FATOR_CONTR_FMT__</strong>
          <small>__NOTA_CONTRATUAL__</small>
        </div>
        <div class="card">
          <span>ÚLTIMO MÊS</span>
          <strong>__ULTIMO_VALOR_TXT__</strong>
          <small>Referência __ULTIMO_DATA__</small>
        </div>
      </div>

      <div class="abas">
        <button type="button" id="tab12m" class="aba-btn ativa" onclick="trocarAba('12m')">Reajuste 12 Meses (Padrão)</button>
        <button type="button" id="tabVigencia" class="aba-btn" onclick="trocarAba('vigencia')">Contrato / Vigência (Pós-Término)</button>
      </div>

      <!-- ABA 1: PADRÃO 12 MESES -->
      <div id="painel12m" class="calc-box">
        <label for="valorAtual">Digite o valor atual do contrato (R$) — calcula na hora:</label>
        <input id="valorAtual" type="text" value="5000,00" oninput="calcular12m()" autofocus />
        <div class="atalhos">
          <button type="button" onclick="setValor12m(1000)">R$ 1.000</button>
          <button type="button" onclick="setValor12m(1500)">R$ 1.500</button>
          <button type="button" onclick="setValor12m(2000)">R$ 2.000</button>
          <button type="button" onclick="setValor12m(2500)">R$ 2.500</button>
          <button type="button" onclick="setValor12m(3000)">R$ 3.000</button>
          <button type="button" onclick="setValor12m(5000)">R$ 5.000</button>
        </div>

        <div class="resultado-grid">
          <div class="res-item">
            <span>NOVO VALOR REAJUSTADO</span>
            <strong id="novoValor">R$ 0,00</strong>
            <small>Fator 12m: __FATOR_CONTR_FMT__</small>
          </div>
          <div class="res-item">
            <span>DIFERENÇA NO REAJUSTE</span>
            <strong id="diferenca">+ R$ 0,00</strong>
            <small>Sobre valor informado</small>
          </div>
          <div class="res-item">
            <span>ÍNDICE APLICADO</span>
            <strong>__ACUM_12M__</strong>
            <small>Últimos 12 fechamentos</small>
          </div>
        </div>
        <p class="nota">__AVISO_DEFLACAO__</p>
      </div>

      <!-- ABA 2: CONTRATO / VIGÊNCIA (INCLUINDO PÓS-TÉRMINO) -->
      <div id="painelVigencia" class="calc-box oculto">
        <div class="form-grid-2">
          <div>
            <label for="valorVigente">Valor do contrato / aluguel vigente (R$):</label>
            <input id="valorVigente" type="text" value="5000,00" oninput="calcularVigencia()" />
          </div>
          <div>
            <label for="dataBaseReajuste">Data base do reajuste / vigência (dd/mm/aaaa):</label>
            <input id="dataBaseReajuste" type="text" value="11/11/2029" placeholder="dd/mm/aaaa" oninput="calcularVigencia()" />
            <div id="alertaDataBase" class="alerta-campo oculto"></div>
          </div>
        </div>

        <div class="form-grid-2">
          <div>
            <label for="dataInicioContrato">Início da locação (dd/mm/aaaa):</label>
            <input id="dataInicioContrato" type="text" value="12/11/2026" placeholder="dd/mm/aaaa" oninput="calcularVigencia()" />
          </div>
          <div>
            <label for="dataTerminoContrato">Término da locação (dd/mm/aaaa):</label>
            <input id="dataTerminoContrato" type="text" value="11/05/2029" placeholder="dd/mm/aaaa" oninput="calcularVigencia()" />
            <div id="alertaDatasOrdem" class="alerta-campo oculto"></div>
          </div>
        </div>

        <div class="resultado-grid">
          <div class="res-item">
            <span>NOVO VALOR CALCULADO</span>
            <strong id="novoValorVig">R$ 0,00</strong>
            <small id="fatorVigDetalhe">Fator: -</small>
          </div>
          <div class="res-item">
            <span>DIFERENÇA (R$)</span>
            <strong id="diferencaVig">+ R$ 0,00</strong>
            <small id="situacaoContrato">Situação: -</small>
          </div>
          <div class="res-item">
            <span>ACUMULADO DO PERÍODO</span>
            <strong id="pctVigDetalhe">__ACUM_12M__</strong>
            <small id="mesesVigDetalhe">Meses no recorte: -</small>
          </div>
        </div>
        <p class="nota" id="notaVigencia">
          Mesmo após o término da locação, quando o contrato continua rodando sem renovação formal, o valor permanece ativo e o reajuste segue calculado.
        </p>
      </div>
    </div>
  </div>

  <script>
    const FATOR_12M = __FATOR_CONTR_RAW__;
    const PCT_12M_TXT = "__ACUM_12M__";
    const SERIE_IGPM = __SERIE_JSON__;

    function trocarAba(aba) {
      const is12m = aba === "12m";
      document.getElementById("tab12m").classList.toggle("ativa", is12m);
      document.getElementById("tabVigencia").classList.toggle("ativa", !is12m);
      document.getElementById("painel12m").classList.toggle("oculto", !is12m);
      document.getElementById("painelVigencia").classList.toggle("oculto", is12m);
      if (!is12m) {
        calcularVigencia();
      }
    }

    function parseBR(txt) {
      if (!txt) return 0;
      let limpo = txt.replace(/R\\$/g, "").replace(/\\s+/g, "").trim();
      if (!limpo) return 0;
      if (limpo.indexOf(",") !== -1 && limpo.indexOf(".") !== -1) {
        limpo = limpo.replace(/\\./g, "").replace(",", ".");
      } else if (limpo.indexOf(",") !== -1) {
        limpo = limpo.replace(",", ".");
      }
      const n = parseFloat(limpo);
      return isNaN(n) ? 0 : n;
    }

    function parseDataBR(txt) {
      if (!txt) return null;
      const m = txt.trim().match(/^(\\d{1,2})[/\\-.](\\d{1,2})[/\\-.](\\d{4})$/);
      if (!m) return null;
      const dia = parseInt(m[1], 10);
      const mes = parseInt(m[2], 10);
      const ano = parseInt(m[3], 10);
      const dt = new Date(ano, mes - 1, dia);
      if (dt.getFullYear() !== ano || dt.getMonth() !== mes - 1 || dt.getDate() !== dia) {
        return null;
      }
      return dt;
    }

    function fmtBRL(n) {
      return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
    }

    function calcular12m() {
      const base = parseBR(document.getElementById("valorAtual").value);
      const novo = base * FATOR_12M;
      const diff = novo - base;
      document.getElementById("novoValor").textContent = fmtBRL(novo);
      document.getElementById("diferenca").textContent = (diff >= 0 ? "+ " : "- ") + fmtBRL(Math.abs(diff));
    }

    function setValor12m(v) {
      document.getElementById("valorAtual").value = v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      calcular12m();
    }

    function calcularVigencia() {
      const base = parseBR(document.getElementById("valorVigente").value);
      const rawDataBase = document.getElementById("dataBaseReajuste").value.trim();
      const rawInicio = document.getElementById("dataInicioContrato").value.trim();
      const rawTermino = document.getElementById("dataTerminoContrato").value.trim();

      const dtBase = parseDataBR(rawDataBase);
      const dtInicio = parseDataBR(rawInicio);
      const dtTermino = parseDataBR(rawTermino);

      const notaEl = document.getElementById("notaVigencia");
      const alertaBaseEl = document.getElementById("alertaDataBase");
      const alertaOrdemEl = document.getElementById("alertaDatasOrdem");

      if (rawInicio && rawTermino && dtInicio && dtTermino && dtTermino < dtInicio) {
        alertaOrdemEl.textContent = "Atenção: data de término anterior ao início da locação.";
        alertaOrdemEl.classList.remove("oculto");
      } else {
        alertaOrdemEl.classList.add("oculto");
      }

      let situacao = "Sem data de término";
      if (dtTermino && dtBase) {
        const diffMeses = (dtBase.getFullYear() - dtTermino.getFullYear()) * 12 + (dtBase.getMonth() - dtTermino.getMonth());
        if (dtBase > dtTermino) {
          situacao = `Pós-término (${Math.max(0, diffMeses)} meses após encerrar)`;
        } else if (dtInicio && dtBase < dtInicio) {
          situacao = "Anterior ao início da locação";
        } else {
          situacao = "Dentro do prazo contratual";
        }
      }
      document.getElementById("situacaoContrato").textContent = "Situação: " + situacao;

      if (!rawDataBase) {
        alertaBaseEl.classList.add("oculto");
      } else if (!dtBase) {
        alertaBaseEl.textContent = "Data base inválida; aplicado reajuste padrão de 12 meses.";
        alertaBaseEl.classList.remove("oculto");
      } else {
        alertaBaseEl.classList.add("oculto");
      }

      if (!dtBase) {
        const novoPadrao = base * FATOR_12M;
        const diffPadrao = novoPadrao - base;
        document.getElementById("novoValorVig").textContent = fmtBRL(novoPadrao);
        document.getElementById("diferencaVig").textContent = (diffPadrao >= 0 ? "+ " : "- ") + fmtBRL(Math.abs(diffPadrao));
        document.getElementById("pctVigDetalhe").textContent = PCT_12M_TXT;
        document.getElementById("fatorVigDetalhe").textContent = "Fator 12m: " + FATOR_12M.toFixed(6).replace(".", ",");
        document.getElementById("mesesVigDetalhe").textContent = "Base: 12 meses vigentes";
        notaEl.textContent = "Como o contrato continua rodando mesmo após o término, o cálculo padrão aplica o reajuste anual de 12 meses sobre o valor vigente.";
        return;
      }

      const filtrados = SERIE_IGPM.filter((item) => {
        const dtItem = parseDataBR(item.data);
        return dtItem && dtItem >= dtBase;
      });

      let fatorAplicado = FATOR_12M;
      let pctTexto = PCT_12M_TXT;
      let detalheMeses = "Sem fechamentos >= data base (usando 12m)";

      if (filtrados.length > 0) {
        let fatorRealRecorte = 1.0;
        for (const item of filtrados) {
          fatorRealRecorte *= (1.0 + parseFloat(item.valor) / 100.0);
        }
        const pctRecorte = (fatorRealRecorte - 1.0) * 100.0;
        fatorAplicado = Math.max(1.0, fatorRealRecorte);
        pctTexto = (pctRecorte >= 0 ? "+" : "") + pctRecorte.toFixed(2).replace(".", ",") + "%";
        detalheMeses = `Fechamentos desde a data: ${filtrados.length}`;
      } else {
        alertaBaseEl.textContent = "Nenhum fechamento na série a partir dessa data; exibindo 12m.";
        alertaBaseEl.classList.remove("oculto");
      }

      const novo = base * fatorAplicado;
      const diff = novo - base;

      document.getElementById("novoValorVig").textContent = fmtBRL(novo);
      document.getElementById("diferencaVig").textContent = (diff >= 0 ? "+ " : "- ") + fmtBRL(Math.abs(diff));
      document.getElementById("pctVigDetalhe").textContent = pctTexto;
      document.getElementById("fatorVigDetalhe").textContent = "Fator aplicado: " + fatorAplicado.toFixed(6).replace(".", ",");
      document.getElementById("mesesVigDetalhe").textContent = detalheMeses;
      notaEl.textContent = "Contrato encerrado sem aditivo segue com valor vigente e reajuste contínuo sobre o valor informado.";
    }

    calcular12m();
    calcularVigencia();
  </script>
</body>
</html>
"""


def abrir_caminho(caminho):
    if hasattr(os, "startfile"):
        try:
            os.startfile(caminho)
            return
        except OSError:
            pass
    webbrowser.open(caminho)


def garantir_template_html():
    if not os.path.exists(ARQUIVO_TEMPLATE_HTML):
        with open(ARQUIVO_TEMPLATE_HTML, "w", encoding="utf-8") as f:
            f.write(TEMPLATE_HTML_PADRAO)
    with open(ARQUIVO_TEMPLATE_HTML, "r", encoding="utf-8") as f:
        return f.read()


def formatar_moeda_br(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def buscar_dados_igpm(tentativas=5, espera_segundos=4):
    hoje = datetime.now()
    inicio = hoje - timedelta(days=420)
    url = (
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.189/dados"
        f"?formato=json&dataInicial={inicio.strftime('%d/%m/%Y')}&dataFinal={hoje.strftime('%d/%m/%Y')}"
    )

    ultimo_erro = None
    for tentativa in range(1, tentativas + 1):
        try:
            print(f"Consultando Banco Central (tentativa {tentativa}/{tentativas})...", flush=True)
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Accept": "application/json, text/plain, */*",
                    "Referer": "https://www3.bcb.gov.br/",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))

            if not raw or not isinstance(raw, list):
                raise ValueError(f"Resposta inesperada da API do BCB: {raw}")

            registros = []
            for item in raw[-12:]:
                val_float = float(str(item["valor"]).replace(",", "."))
                registros.append({
                    "data": item["data"],
                    "valor": val_float,
                    "texto_valor": f"{val_float:+.2f}%".replace(".", ","),
                })
            return registros

        except Exception as e:
            ultimo_erro = e
            print(f"Falha na tentativa {tentativa}: {e}", flush=True)
            if tentativa < tentativas:
                time.sleep(espera_segundos)

    raise RuntimeError(f"Não foi possível obter dados do BCB após {tentativas} tentativas.") from ultimo_erro


def carregar_e_atualizar_log(ultimo_reg):
    agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    log = []
    if os.path.exists(ARQUIVO_LOG):
        with open(ARQUIVO_LOG, "r", encoding="utf-8") as f:
            try:
                log = json.load(f)
            except json.JSONDecodeError:
                log = []

    ultimo_ref_anterior = log[-1]["referencia_bcb"] if log else None
    houve_atualizacao = ultimo_ref_anterior != ultimo_reg["data"]

    entrada = {
        "executado_em": agora,
        "referencia_bcb": ultimo_reg["data"],
        "igpm_mensal": ultimo_reg["texto_valor"],
        "novidade_bcb": "Sim" if houve_atualizacao else "Não",
    }
    log.append(entrada)
    log = log[-25:]

    with open(ARQUIVO_LOG, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)

    return log, houve_atualizacao


def calcular_acumulado_12m(registros):
    fator_real = 1.0
    for r in registros[-12:]:
        fator_real *= 1.0 + r["valor"] / 100.0
    acum_pct = (fator_real - 1.0) * 100.0
    texto_acum = f"{acum_pct:+.2f}%".replace(".", ",")
    fator_contratual = max(1.0, fator_real)
    return fator_real, fator_contratual, texto_acum


def limpar_pdfs_antigos(manter=10):
    arquivos = sorted(
        glob.glob(os.path.join(PASTA_SAIDA, "Ultimo IGPM dia *.pdf")),
        key=os.path.getmtime,
        reverse=True,
    )
    for antigo in arquivos[manter:]:
        try:
            os.remove(antigo)
        except OSError:
            pass


def gerar_calculadora_html(registros, fator_real, fator_contratual, acum_12m, caminho_pdf):
    ultimo = registros[-1]
    periodo_txt = f"{registros[0]['data'][3:]} a {ultimo['data'][3:]}"
    nome_pdf = os.path.basename(caminho_pdf)
    deflacao = fator_real < 1.0
    fator_real_fmt = f"{fator_real:.6f}".replace(".", ",")
    fator_contr_fmt = f"{fator_contratual:.6f}".replace(".", ",")
    serie_json = json.dumps(registros, ensure_ascii=False)
    aviso_deflacao = (
        "Acumulado anual negativo: em contratos, o reajuste aplicado é 0,00% (mantém o valor atual)."
        if deflacao
        else "Reajuste anual composto acumulado nos últimos 12 fechamentos do IGP-M."
    )
    nota_contratual = "Piso 0,00% aplicado" if deflacao else "Multiplicador direto"

    template = garantir_template_html()
    substituicoes = {
        "__PERIODO_TXT__": periodo_txt,
        "__ULTIMO_DATA__": ultimo["data"],
        "__NOME_PDF__": nome_pdf,
        "__ACUM_12M__": acum_12m,
        "__FATOR_REAL_FMT__": fator_real_fmt,
        "__FATOR_CONTR_FMT__": fator_contr_fmt,
        "__NOTA_CONTRATUAL__": nota_contratual,
        "__ULTIMO_VALOR_TXT__": ultimo["texto_valor"],
        "__AVISO_DEFLACAO__": aviso_deflacao,
        "__FATOR_CONTR_RAW__": f"{fator_contratual:.8f}",
        "__SERIE_JSON__": serie_json,
    }

    html = template
    for chave, valor in substituicoes.items():
        html = html.replace(chave, valor)

    with open(ARQUIVO_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    return ARQUIVO_HTML


def desenhar_grafico_12m(pdf, registros):
    pdf.set_font("Helvetica", style="B", size=9.2)
    pdf.set_text_color(20, 48, 82)
    pdf.cell(
        182,
        4.8,
        "Composição Mensal do Período Anual (Últimos 12 Meses)",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    x_box = 14.0
    larg_box = 182.0
    y_box = pdf.get_y()
    altura_box = 28.0
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(x_box, y_box, larg_box, altura_box, style="DF")

    dados = registros[-12:]
    max_abs = max((abs(r["valor"]) for r in dados), default=1.0) or 1.0

    y_zero = y_box + 15.5
    pdf.set_draw_color(148, 163, 184)
    pdf.line(x_box + 4.0, y_zero, x_box + larg_box - 4.0, y_zero)

    margem_interna = 6.0
    larg_area = larg_box - (2 * margem_interna)
    larg_slot = larg_area / len(dados)
    larg_barra = larg_slot * 0.56
    escala_max = 8.5

    for i, r in enumerate(dados):
        x_centro = x_box + margem_interna + i * larg_slot + (larg_slot / 2.0)
        x_barra = x_centro - (larg_barra / 2.0)
        h = (abs(r["valor"]) / max_abs) * escala_max
        if h < 0.8 and r["valor"] != 0:
            h = 0.8

        if r["valor"] >= 0:
            pdf.set_fill_color(30, 64, 124)
            y_barra = y_zero - h
            y_val = y_barra - 3.0
        else:
            pdf.set_fill_color(185, 28, 28)
            y_barra = y_zero
            y_val = y_zero + h + 0.3

        pdf.rect(x_barra, y_barra, larg_barra, h, style="F")

        pdf.set_font("Helvetica", size=6.1)
        pdf.set_text_color(30, 41, 59)
        pdf.set_xy(x_centro - 7, y_val)
        pdf.cell(14, 2.7, f"{r['valor']:+.2f}".replace(".", ","), align="C")

        partes = r["data"].split("/")
        mes_ano = f"{partes[1]}/{partes[2][2:]}" if len(partes) == 3 else r["data"]
        pdf.set_font("Helvetica", size=6.1)
        pdf.set_text_color(100, 116, 139)
        pdf.set_xy(x_centro - 7, y_box + altura_box - 3.7)
        pdf.cell(14, 3.0, mes_ano, align="C")

    pdf.set_y(y_box + altura_box + 3)


def desenhar_quadro_fator_pdf(pdf, fator_real, fator_contratual, acum_pct_txt):
    pdf.set_font("Helvetica", style="B", size=9.2)
    pdf.set_text_color(20, 48, 82)
    titulo = f"Referência de Reajuste Anual ({acum_pct_txt})"
    if fator_real < 1.0:
        titulo += "  |  Deflação: mantém valor atual"
    pdf.cell(182, 4.8, titulo, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    bases = [1000.0, 1500.0, 2000.0, 2500.0, 3000.0, 5000.0]
    larg_col = 182 / len(bases)

    pdf.set_fill_color(241, 245, 249)
    pdf.set_text_color(71, 85, 105)
    pdf.set_font("Helvetica", style="B", size=7.3)
    for idx, b in enumerate(bases):
        ultimo_col = idx == len(bases) - 1
        pdf.cell(
            larg_col,
            4.8,
            f"Base {formatar_moeda_br(b)}",
            border=1,
            fill=True,
            align="C",
            new_x=XPos.LMARGIN if ultimo_col else XPos.RIGHT,
            new_y=YPos.NEXT if ultimo_col else YPos.TOP,
        )

    pdf.set_fill_color(255, 255, 255)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", style="B", size=7.8)
    for idx, b in enumerate(bases):
        ultimo_col = idx == len(bases) - 1
        pdf.cell(
            larg_col,
            5.4,
            formatar_moeda_br(b * fator_contratual),
            border=1,
            fill=True,
            align="C",
            new_x=XPos.LMARGIN if ultimo_col else XPos.RIGHT,
            new_y=YPos.NEXT if ultimo_col else YPos.TOP,
        )

    pdf.set_font("Helvetica", size=7.0)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(
        182,
        4.0,
        f"Calculadora editável gerada em calculadora_igpm.html  |  Fator: {fator_contratual:.6f}".replace(".", ","),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(2.2)


class RelatorioPDF(FPDF):
    def header(self):
        self.set_fill_color(20, 48, 82)
        self.rect(0, 0, 210, 24, style="F")
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", style="B", size=14)
        self.set_xy(14, 5.5)
        self.cell(182, 6, "Painel de Reajuste Anual - IGP-M", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Helvetica", size=8)
        self.set_x(14)
        self.cell(
            182,
            4.5,
            "Fonte oficial: Banco Central do Brasil (SGS Série 189 / FGV)",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.ln(5.5)

    def footer(self):
        self.set_y(-10)
        self.set_font("Helvetica", size=7)
        self.set_text_color(110, 118, 129)
        self.cell(0, 5, f"Gerado automaticamente  |  Página {self.page_no()}", align="C")


def gerar_pdf(registros, log, houve_atualizacao, caminho_pdf):
    ultimo = registros[-1]
    penultimo = registros[-2] if len(registros) > 1 else ultimo
    fator_real, fator_contratual, acum_12m = calcular_acumulado_12m(registros)
    gerado_em = datetime.now().strftime("%d/%m/%Y às %H:%M")

    pdf = RelatorioPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(14, 9, 14)
    pdf.set_auto_page_break(auto=True, margin=11)
    pdf.add_page()

    if houve_atualizacao:
        pdf.set_fill_color(220, 245, 230)
        pdf.set_draw_color(34, 139, 84)
        pdf.set_text_color(20, 92, 52)
        status_msg = f"  NOVO FECHAMENTO DETECTADO: Referência {ultimo['data']} ({ultimo['texto_valor']})"
    else:
        pdf.set_fill_color(238, 242, 247)
        pdf.set_draw_color(150, 165, 185)
        pdf.set_text_color(55, 65, 81)
        status_msg = f"  Sem mudança no índice desde a última consulta. Último fechamento: {ultimo['data']}"

    pdf.set_font("Helvetica", style="B", size=8.8)
    pdf.cell(182, 7.0, status_msg, border=1, fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2.5)

    larg_card = 58
    espaco = 4
    y_topo = pdf.get_y()
    cards = [
        ("ÍNDICE ANUAL (12 MESES)", acum_12m, f"Fator: {fator_contratual:.6f}".replace(".", ",")),
        ("R$ 1.000 REAJUSTADO", formatar_moeda_br(1000.0 * fator_contratual), "Referência base 12m"),
        ("ÚLTIMO MÊS DIVULGADO", ultimo["texto_valor"], f"Ref.: {ultimo['data']} (Ant.: {penultimo['texto_valor']})"),
    ]

    for i, (titulo, grande, sub) in enumerate(cards):
        x = 14 + i * (larg_card + espaco)
        pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(x, y_topo, larg_card, 20.5, style="DF")

        pdf.set_xy(x + 3, y_topo + 1.6)
        pdf.set_font("Helvetica", style="B", size=6.9)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(larg_card - 6, 3.2, titulo)

        pdf.set_xy(x + 3, y_topo + 6.2)
        pdf.set_font("Helvetica", style="B", size=13)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(larg_card - 6, 6.2, grande)

        pdf.set_xy(x + 3, y_topo + 13.8)
        pdf.set_font("Helvetica", size=7.1)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(larg_card - 6, 4.0, sub)

    pdf.set_y(y_topo + 22.0)
    pdf.set_font("Helvetica", size=7.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(
        182,
        4.0,
        f"Consulta em: {gerado_em}  |  Período acumulado: {registros[0]['data'][3:]} a {ultimo['data'][3:]}",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(1.5)

    desenhar_grafico_12m(pdf, registros)
    desenhar_quadro_fator_pdf(pdf, fator_real, fator_contratual, acum_12m)

    pdf.set_font("Helvetica", style="B", size=9.2)
    pdf.set_text_color(20, 48, 82)
    pdf.cell(182, 4.8, "Últimos Fechamentos Mensais Divulgados", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_fill_color(20, 48, 82)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", style="B", size=7.6)
    pdf.cell(60, 5.2, "Data de Referência", border=1, fill=True, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(60, 5.2, "Variação Mensal", border=1, fill=True, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(62, 5.2, "Status", border=1, fill=True, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=7.6)
    for idx, r in enumerate(reversed(registros[-8:])):
        zebra = idx % 2 == 1
        pdf.set_fill_color(241, 245, 249) if zebra else pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(30, 41, 59)
        rotulo = "Mais recente" if idx == 0 else "Fechado"
        pdf.cell(60, 4.7, r["data"], border=1, fill=zebra, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(60, 4.7, r["texto_valor"], border=1, fill=zebra, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(62, 4.7, rotulo, border=1, fill=zebra, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(2.5)

    pdf.set_font("Helvetica", style="B", size=9.2)
    pdf.set_text_color(20, 48, 82)
    pdf.cell(182, 4.8, "Registro de Execuções e Atualizações", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_fill_color(51, 65, 85)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", style="B", size=7.6)
    pdf.cell(52, 5.2, "Data/Hora Execução", border=1, fill=True, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(42, 5.2, "Ref. IGP-M", border=1, fill=True, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(44, 5.2, "Índice Mensal", border=1, fill=True, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(44, 5.2, "Novo Fechamento?", border=1, fill=True, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", size=7.6)
    for idx, item in enumerate(reversed(log[-5:])):
        zebra = idx % 2 == 1
        pdf.set_fill_color(241, 245, 249) if zebra else pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(30, 41, 59)
        pdf.cell(52, 4.7, item["executado_em"], border=1, fill=zebra, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(42, 4.7, item["referencia_bcb"], border=1, fill=zebra, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(44, 4.7, item["igpm_mensal"], border=1, fill=zebra, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(
            44,
            4.7,
            item["novidade_bcb"],
            border=1,
            fill=zebra,
            align="C",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

    try:
        pdf.output(caminho_pdf)
        return caminho_pdf
    except PermissionError:
        hora_atual = datetime.now().strftime("%H-%M-%S")
        caminho_alternativo = caminho_pdf.replace(".pdf", f" ({hora_atual}).pdf")
        pdf.output(caminho_alternativo)
        return caminho_alternativo


def main():
    modo_silencioso = "--auto" in sys.argv
    sem_abrir = "--sem-abrir" in sys.argv
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    data_hoje = datetime.now().strftime("%d-%m-%Y")
    caminho_pdf = os.path.join(PASTA_SAIDA, f"Ultimo IGPM dia {data_hoje}.pdf")

    registros = buscar_dados_igpm()
    log, houve_atualizacao = carregar_e_atualizar_log(registros[-1])
    fator_real, fator_contratual, acum_12m = calcular_acumulado_12m(registros)
    arquivo_gerado = gerar_pdf(registros, log, houve_atualizacao, caminho_pdf)
    arquivo_html = gerar_calculadora_html(registros, fator_real, fator_contratual, acum_12m, arquivo_gerado)
    limpar_pdfs_antigos(manter=10)

    print(f"PDF gerado com sucesso: {arquivo_gerado}")
    print(f"Calculadora HTML gerada: {arquivo_html}")

    if not sem_abrir and (not modo_silencioso or houve_atualizacao):
        abrir_caminho(PASTA_SAIDA)
        abrir_caminho(arquivo_gerado)
        abrir_caminho(arquivo_html)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        erro_detalhado = traceback.format_exc()
        print("\n=== OCORREU UM ERRO NA EXECUÇÃO ===")
        print(erro_detalhado)
        try:
            os.makedirs(PASTA_SAIDA, exist_ok=True)
            with open(os.path.join(PASTA_SAIDA, "erro_execucao.txt"), "w", encoding="utf-8") as f:
                f.write(f"{datetime.now()}\n\n{erro_detalhado}")
        except Exception:
            pass
        input("\nPressione ENTER para fechar esta janela...")
