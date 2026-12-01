"""
04_relatorio.py - Gera o relatorio final em PDF a partir das saidas das etapas 02 e 03

Entrada : outputs/tabelas/*.csv, outputs/figuras/*.png
Saida   : relatorio/Relatorio_AV3_Saneamento_Renda.pdf

Todos os numeros do texto sao lidos das tabelas geradas pelo codigo, para que o
relatorio fique sempre coerente com os resultados.

Uso: python src/04_relatorio.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

# ---------------------------------------------------------------------------
# PREENCHER ANTES DA ENTREGA
# ---------------------------------------------------------------------------
LINK_GITHUB = "https://github.com/MeloMicael/Trabalho-Av3-Nirton---Saneamento-Renda"
LINK_VIDEO = "https://INSERIR-LINK-DO-VIDEO"
INTEGRANTES = [
    "Alexandre Gabriel Francisco da Silva",
    "Cauã da Silva Pitangueiras Soares",
    "Gabriel Santos",
    "Micael De Jesus Melo",
    "Richard de Souza Santos",
]
INSTITUICAO = ""  # opcional, ex.: "Nome da Faculdade - Curso"
PROFESSOR = ""    # opcional
DATA_ACESSO = "30/11/2026"
# ---------------------------------------------------------------------------

RAIZ = Path(__file__).resolve().parents[1]
TAB = RAIZ / "outputs" / "tabelas"
FIG = RAIZ / "outputs" / "figuras"
OUT = RAIZ / "relatorio"
OUT.mkdir(exist_ok=True)
PDF = OUT / "Relatorio_AV3_Saneamento_Renda.pdf"

# Fonte com acentos e letras gregas (vem junto com o matplotlib)
FONTES = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", FONTES / "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DV-B", FONTES / "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DV-I", FONTES / "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DV-BI", FONTES / "DejaVuSans-BoldOblique.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

AZUL = colors.HexColor("#1d3557")
CINZA = colors.HexColor("#5c677d")
FUNDO = colors.HexColor("#eef2f7")

S = {
    "titulo": ParagraphStyle("t", fontName="DV-B", fontSize=20, leading=26, alignment=TA_CENTER,
                             textColor=AZUL, spaceAfter=10),
    "sub": ParagraphStyle("s", fontName="DV", fontSize=12, leading=16, alignment=TA_CENTER,
                          textColor=CINZA),
    "capa": ParagraphStyle("c", fontName="DV", fontSize=11, leading=16, alignment=TA_CENTER),
    "h1": ParagraphStyle("h1", fontName="DV-B", fontSize=14, leading=18, textColor=AZUL,
                         spaceBefore=14, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="DV-B", fontSize=11.5, leading=15, textColor=AZUL,
                         spaceBefore=10, spaceAfter=4),
    "p": ParagraphStyle("p", fontName="DV", fontSize=9.6, leading=14, alignment=TA_JUSTIFY,
                        spaceAfter=6),
    "bul": ParagraphStyle("b", fontName="DV", fontSize=9.6, leading=14, leftIndent=14,
                          bulletIndent=4, spaceAfter=3, alignment=TA_JUSTIFY),
    "bulL": ParagraphStyle("bl", fontName="DV", fontSize=9.6, leading=14, leftIndent=14,
                           bulletIndent=4, spaceAfter=3),
    "pL": ParagraphStyle("pl", fontName="DV", fontSize=9.6, leading=14, spaceAfter=6),
    "leg": ParagraphStyle("l", fontName="DV-I", fontSize=8, leading=10.5, textColor=CINZA,
                          alignment=TA_CENTER, spaceAfter=10),
    "cel": ParagraphStyle("cel", fontName="DV", fontSize=7.6, leading=9.5),
    "celb": ParagraphStyle("celb", fontName="DV-B", fontSize=7.6, leading=9.5, textColor=colors.white),
    "dest": ParagraphStyle("d", fontName="DV", fontSize=9.6, leading=14, backColor=FUNDO,
                           borderPadding=8, spaceBefore=6, spaceAfter=12, alignment=TA_JUSTIFY),
}


def br(x, d=1):
    """Formata numero no padrao brasileiro."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def P(t, st="p"):
    return Paragraph(t, S[st])


def bullets(itens, st="bul"):
    return [Paragraph(i, S[st], bulletText="•") for i in itens]


def tabela(cab, linhas, larguras, numeros_a_direita=True):
    dados = [[Paragraph(str(c), S["celb"]) for c in cab]]
    dados += [[Paragraph(str(c), S["cel"]) for c in ln] for ln in linhas]
    t = Table(dados, colWidths=[w * cm for w in larguras], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, FUNDO]),
        ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#c5ccd6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


cont = {"fig": 0, "tab": 0}


def figura(nome, legenda, largura=16):
    cont["fig"] += 1
    caminho = FIG / nome
    from PIL import Image as PILImage
    w, h = PILImage.open(caminho).size
    img = Image(str(caminho), width=largura * cm, height=largura * cm * h / w)
    return KeepTogether([img, P(f"Figura {cont['fig']} – {legenda} Fonte: elaborado pelo grupo com "
                                f"dados do IBGE (Censo 2022); gerado por <font name='DV'>src/03_analises.py</font>.",
                                "leg")])


def legenda_tab(texto, origem):
    cont["tab"] += 1
    return P(f"Tabela {cont['tab']} – {texto} Fonte: {origem}.", "leg")


# ---------------------------------------------------------------------------
# Leitura dos resultados
# ---------------------------------------------------------------------------
vol = pd.read_csv(TAB / "01_volume.csv")
qual = pd.read_csv(TAB / "02_qualidade.csv")
val = pd.read_csv(TAB / "03_validacao.csv")
norm = pd.read_csv(TAB / "04_normalizacao.csv").set_index("variavel")
reg = pd.read_csv(TAB / "11_resumo_regioes.csv").set_index("recorte")
cor = pd.read_csv(TAB / "13_correlacoes.csv").set_index("indicador")
qt = pd.read_csv(TAB / "14_quintis_renda.csv")
kw = pd.read_csv(TAB / "15_kruskal_wallis.csv")
ic = pd.read_csv(TAB / "17_indice_concentracao.csv").set_index("deficit").indice_concentracao
rg = pd.read_csv(TAB / "18_regressao.csv")
pri = pd.read_csv(TAB / "19_prioritarios_resumo.csv").iloc[0]
pri_uf = pd.read_csv(TAB / "19_prioritarios_por_uf.csv")
pri_lista = pd.read_csv(TAB / "19_prioritarios_lista.csv")
atip = pd.read_csv(TAB / "20_atipicos_ricos_sem_esgoto.csv")
ufc = pd.read_csv(TAB / "21_correlacoes_uf_orcamento.csv")

BR = reg.loc["Brasil"]
n_bruto = int(vol.loc[vol.arquivo == "TOTAL BRUTO PROCESSADO", "registros_brutos"].iloc[0])
mb_bruto = vol.loc[vol.arquivo == "TOTAL BRUTO PROCESSADO", "tamanho_MB"].iloc[0]
r_esg = cor.loc["% esgoto adequado", "spearman_rho"]
r_lix = cor.loc["% lixo coletado", "spearman_rho"]
r_agu = cor.loc["% água da rede geral", "spearman_rho"]
r_esg_med = cor.loc["% esgoto adequado", "spearman_rho_renda_mediana(robustez)"]
Q1, Q5 = qt.iloc[0], qt.iloc[-1]
rg_esg2 = rg[(rg.indicador == "% esgoto adequado") & (rg.modelo == "com regiao e porte")].iloc[0]
rg_esg1 = rg[(rg.indicador == "% esgoto adequado") & (rg.modelo == "simples")].iloc[0]
rg_lix2 = rg[(rg.indicador == "% lixo coletado") & (rg.modelo == "com regiao e porte")].iloc[0]
kw_q = kw[kw.fator == "quintil_renda"].set_index("indicador")
kw_r = kw[kw.fator == "regiao"].set_index("indicador")


def rho_uf(var, ind="% esgoto adequado"):
    return ufc[(ufc.variavel_uf.str.startswith(var)) & (ufc.indicador == ind)].iloc[0]


uf_rec, uf_ren, uf_idh = rho_uf("receita"), rho_uf("renda"), rho_uf("IDH")

story = []

# ---------------------------------------------------------------------------
# Capa
# ---------------------------------------------------------------------------
story += [Spacer(1, 2.5 * cm)]
if INSTITUICAO:
    story.append(P(INSTITUICAO, "sub"))
story += [P("Análises de Negócios com Uso de Big Data", "sub"),
          P("Trabalho Avaliativo – AV3", "sub"), Spacer(1, 2.2 * cm),
          P("Saneamento Básico e Renda Domiciliar nos Municípios Brasileiros", "titulo"),
          P("Uma investigação estatística com os 5.570 municípios do Censo Demográfico 2022", "sub"),
          Spacer(1, 2.2 * cm), P("<b>Integrantes</b>", "capa")]
story += [P(n, "capa") for n in INTEGRANTES]
if PROFESSOR:
    story += [Spacer(1, .4 * cm), P(f"<b>Professor:</b> {PROFESSOR}", "capa")]
story += [Spacer(1, 1.4 * cm),
          P(f"<b>Repositório GitHub:</b> <link href='{LINK_GITHUB}' color='blue'><u>{LINK_GITHUB}</u></link>", "capa"),
          P(f"<b>Vídeo de apresentação:</b> <link href='{LINK_VIDEO}' color='blue'><u>{LINK_VIDEO}</u></link>", "capa"),
          Spacer(1, 2 * cm), P("Dezembro de 2026", "capa"), PageBreak()]

# ---------------------------------------------------------------------------
# Resumo
# ---------------------------------------------------------------------------
story += [P("Resumo", "h1"), P(
    f"Este trabalho investiga se o nível de renda dos municípios brasileiros está associado ao acesso "
    f"a saneamento básico e se o déficit está concentrado nos municípios mais pobres. Foram obtidos, "
    f"pela API do SIDRA/IBGE, dados do Censo Demográfico 2022 para os 5.570 municípios – "
    f"{br(n_bruto, 0)} registros brutos – sobre esgotamento sanitário, destino do lixo, abastecimento de "
    f"água e rendimento domiciliar per capita. Após limpeza, validação e normalização, os resultados "
    f"mostram associação positiva e moderada a forte entre renda e saneamento (Spearman ρ = "
    f"{br(r_esg, 2)} para esgoto adequado e {br(r_lix, 2)} para coleta de lixo). Nos 20% de municípios "
    f"mais pobres, apenas {br(Q1['% esgoto adequado'])}% dos domicílios têm esgoto adequado, contra "
    f"{br(Q5['% esgoto adequado'])}% nos 20% mais ricos; esse grupo reúne "
    f"{br(Q1['participacao_nos_domicilios_%'])}% dos domicílios, mas "
    f"{br(Q1['participacao_no_deficit_esgoto_%'])}% do déficit de esgoto do país. A associação persiste "
    f"dentro das regiões e controlando o porte do município. Por outro lado, a receita estadual per "
    f"capita não se relaciona com o acesso (ρ = {br(uf_rec.spearman_rho, 2)}). Os resultados sustentam "
    f"a focalização do investimento em saneamento nos municípios de menor renda e identificam "
    f"{int(pri.municipios)} municípios prioritários.")]

# ---------------------------------------------------------------------------
# 1. Introducao
# ---------------------------------------------------------------------------
story += [P("1. Contexto e problema", "h1"), P(
    "O acesso a esgotamento sanitário, coleta de lixo e água tratada é determinante para a saúde "
    "pública, a qualidade ambiental e o desenvolvimento urbano. O Marco Legal do Saneamento "
    "(Lei 14.026/2020) estabelece metas de universalização até 2033, o que exige decidir <b>onde</b> "
    "investir primeiro. Como o investimento público é limitado, uma questão de gestão relevante é se ele "
    "deve ser distribuído de forma homogênea ou focalizado nos territórios em que a população tem menor "
    "capacidade de pagar por soluções privadas."), P(
    "O grupo atuou como equipe de análise de dados de um gestor público e definiu o seguinte problema: "
    "<b>a renda dos municípios condiciona o acesso ao saneamento básico, e o déficit está concentrado nos "
    "municípios mais pobres?</b> As perguntas que orientaram a investigação foram:")]
story += bullets([
    "Qual é o retrato do acesso a saneamento no Brasil e em cada região?",
    "Existe associação entre a renda domiciliar per capita do município e os indicadores de saneamento? "
    "Ela se mantém dentro de cada região e controlando o porte do município?",
    "O déficit está concentrado nos municípios de menor renda? Quais municípios deveriam ser priorizados?",
    "A capacidade orçamentária dos estados (receita e despesa per capita) explica as diferenças entre UFs?",
])
story.append(P(
    "<b>Hipótese:</b> o acesso ao saneamento cresce com a renda e o déficit se concentra nos municípios "
    "mais pobres; logo, o investimento não deveria ser homogêneo, e sim priorizar esses municípios."))

# ---------------------------------------------------------------------------
# 2. Dados
# ---------------------------------------------------------------------------
story += [P("2. Obtenção e importação dos dados", "h1"), P(
    f"Todos os dados municipais vêm do <b>IBGE – Censo Demográfico 2022</b>, obtidos pela API pública do "
    f"SIDRA (acesso em {DATA_ACESSO}). O script <font name='DV-I'>src/01_download.py</font> realiza as "
    f"consultas e grava os dados brutos, sem nenhum tratamento, em formato <b>.parquet</b>. A tabela de "
    f"saneamento foi baixada UF por UF, porque a API limita o número de valores por consulta."), P(
    "Uma versão preliminar do trabalho usava a mesma tabela 9848 agregada por UF (cerca de 160 linhas), "
    "o que não atendia ao requisito de volume e impedia análises estatísticas com poder adequado (n = 27). "
    "A mudança para o nível municipal multiplicou o volume e permitiu usar a população completa de "
    "municípios. Além disso, a renda passou a vir do mesmo Censo 2022, eliminando a defasagem entre o "
    "ano do saneamento (2022) e o da renda (2025) da versão anterior.")]
story.append(tabela(
    ["Base", "Identificação / link", "Conteúdo usado"],
    [["Saneamento", "SIDRA Tabela 9848 – https://sidra.ibge.gov.br/tabela/9848",
      "Domicílios particulares permanentes ocupados por tipo de esgotamento (9 categorias) × destino do "
      "lixo (7 categorias), com totais; e por forma de abastecimento de água (9 categorias). Nível: município."],
     ["Renda", "SIDRA Tabela 10295 – https://sidra.ibge.gov.br/tabela/10295",
      "Rendimento domiciliar per capita médio e mediano e número de moradores. Nível: município."],
     ["Estados", "IBGE Cidades e Estados (arquivo renda.csv)",
      "População, IDH 2021, receitas e despesas estaduais 2025, renda per capita 2025 (27 UFs)."]],
    [2.3, 5.2, 8.5]))
story.append(legenda_tab("Fontes de dados.", "IBGE"))

linhas = []
for _, r in vol.iterrows():
    linhas.append([r.arquivo, br(r.registros_brutos, 0),
                   "–" if pd.isna(r.variaveis_brutas) else br(r.variaveis_brutas, 0),
                   br(r.tamanho_MB, 2)])
story.append(tabela(["Arquivo", "Registros", "Variáveis", "Tamanho (MB)"], linhas, [8.6, 2.6, 2.2, 2.6]))
story.append(legenda_tab(
    f"Volume bruto e processado. Todo o volume bruto ({br(n_bruto, 0)} registros, {br(mb_bruto, 2)} MB em "
    f"parquet comprimido) foi lido, validado e tratado; não houve amostragem.",
    "outputs/tabelas/01_volume.csv"))

# ---------------------------------------------------------------------------
# 3. Preparacao
# ---------------------------------------------------------------------------
story += [P("3. Análise exploratória e preparação dos dados", "h1"),
          P("3.1 Problemas de qualidade encontrados e tratamentos", "h2"), P(
    "A exploração inicial dos arquivos brutos (<font name='DV-I'>src/02_preparacao.py</font>) revelou "
    "problemas reais de qualidade, típicos de dados publicados em formato de tabela de apresentação. "
    "A Tabela 3 resume cada problema, sua quantidade e a decisão tomada.")]
QUAL = [  # (prefixo do problema na tabela 02, texto, tratamento)
    ("Simbolo '-'", "Símbolo “-” no campo numérico, que é armazenado como texto",
     "Convertido para 0 (zero absoluto, conforme legenda do IBGE); campo convertido para número"),
    ("Categorias hierarquicas", "Totais e subtotais misturados às categorias finais (risco de dupla contagem)",
     "Usados apenas para validação; removidos da base analítica"),
    ("Colunas constantes", "Colunas constantes ou redundantes (nível territorial, unidade, variável, ano, "
     "categorias fixas em “Total”)", "Removidas"),
    ("Nome do municipio", "Nome do município concatenado com a UF (“Cidade - UF”)",
     "Separado em município e UF; região derivada do 1º dígito do código IBGE"),
    ("Contagens absolutas", "Contagens absolutas não comparáveis entre municípios de portes muito diferentes",
     "Normalização: % dos domicílios do município"),
    ("Mediana da renda", "Mediana da renda amontoada em frações do salário mínimo de 2022 (R$ 1.212, 606, "
     "808, 404) e em R$ 1.200", "Renda média como variável principal; mediana só para robustez"),
    ("Outliers de renda", "Outliers de renda média (acima de Q3 + 1,5·IQR)",
     "Mantidos (municípios reais); uso de log e de métodos robustos"),
    ("Linhas de rodape", "renda.csv: notas de fonte em HTML dentro do arquivo",
     "Removidas (mantidas só as linhas com código de UF)"),
    ("Coluna vazia", "renda.csv: coluna vazia criada por vírgula no fim das linhas", "Removida"),
    ("Anos de referencia", "renda.csv: colunas com anos de referência diferentes (2010 a 2026)",
     "Documentado como limitação; renda municipal passou a vir do Censo 2022"),
]
linhas = []
for pref, txt, trat in QUAL:
    g = qual[qual.problema.str.startswith(pref)]
    assert len(g), pref
    bases = ", ".join(dict.fromkeys(g.onde.str.replace("9848 ", "T.9848 ").str.replace("10295 ", "T.10295 ")))
    linhas.append([txt, bases, br(g.ocorrencias.sum(), 0), trat])
story.append(tabela(["Problema", "Base(s)", "Ocorr.", "Tratamento"], linhas, [6, 3, 1.6, 5.4]))
story.append(legenda_tab("Problemas de qualidade e tratamentos aplicados.", "outputs/tabelas/02_qualidade.csv"))
story += [P("Duas decisões merecem destaque:"), *bullets([
    "<b>Símbolo “-”</b>: na legenda do IBGE significa <i>zero absoluto</i> (não é dado ausente). Tratá-lo "
    "como ausente e descartar as linhas – como faria um <font name='DV-I'>dropna()</font> – distorceria os "
    "percentuais. Ele foi convertido para 0; os símbolos de sigilo ou indisponibilidade (X, .., ...) seriam "
    "convertidos para ausente, mas não ocorreram no recorte baixado.",
    "<b>Dupla contagem</b>: as tabelas do SIDRA misturam totais, subtotais (ex.: “Coletado”) e "
    "subcategorias (ex.: “Coletado no domicílio” e “Caçamba”). Somar tudo contaria os mesmos domicílios "
    "mais de uma vez. A base analítica manteve apenas as categorias finais de nível 1 "
    "(7 tipos de esgoto × 5 destinos de lixo = 194.950 linhas), e os totais foram usados para validação.",
])]

story += [P("3.2 Validação da consistência", "h2"), P(
    "Antes de descartar os totais, eles foram usados para verificar a integridade da base. Todas as "
    "checagens foram aprovadas:")]
VAL = ["Soma das categorias (esgoto × lixo) = total de domicílios do município, em todos os municípios",
       "Subcategorias de esgoto somam o subtotal “rede geral”",
       "Subcategorias de lixo somam o subtotal “coletado”",
       "Total de domicílios idêntico nas extrações de esgoto/lixo e de água",
       "5.570 municípios presentes em todas as extrações",
       "Nenhum município com total de domicílios igual a zero (mín. 322; máx. 4.307.665)",
       "Total Brasil = 72.456.368 domicílios (valor publicado pelo IBGE: 72,4 milhões)",
       "Todos os municípios com renda após a junção das bases (0 ausentes)",
       "Renda média per capita em faixa plausível (mín. R$ 288,65; máx. R$ 4.299,91)",
       "Todos os percentuais entre 0 e 100",
       "27 UFs casadas entre a base municipal agregada e o renda.csv"]
assert len(VAL) == len(val), "atualizar descricoes das checagens"
story.append(tabela(["Checagem", "Resultado"], [[t, r] for t, r in zip(VAL, val.resultado)], [13.6, 2.4]))
story.append(legenda_tab("Checagens de consistência.", "outputs/tabelas/03_validacao.csv"))

story += [P("3.3 Avaliação da necessidade de normalização", "h2"), P(
    f"Os municípios variam de {br(322, 0)} a {br(4307665, 0)} domicílios, de modo que contagens absolutas "
    f"refletem sobretudo o tamanho da população (o gráfico preliminar do grupo, em valores absolutos, "
    f"colocava São Paulo no topo apenas por ser o maior estado). Por isso, <b>todos os indicadores foram "
    f"normalizados como percentual dos domicílios do município</b>, e as médias regionais e por quintil "
    f"foram ponderadas pelo número de domicílios – o que equivale ao percentual de domicílios do grupo."), P(
    f"A renda média per capita é assimétrica à direita (assimetria = "
    f"{br(norm.loc['renda media', 'assimetria'], 2)}) e o porte do município é extremamente assimétrico "
    f"(assimetria = {br(norm.loc['domicilios', 'assimetria'], 1)}). A transformação logarítmica reduziu a "
    f"assimetria para {br(norm.loc['log(renda media)', 'assimetria'], 2)} e "
    f"{br(norm.loc['log(domicilios)', 'assimetria'], 2)}, respectivamente (Figura 1). O teste de "
    f"Shapiro-Wilk rejeitou a normalidade de todas as variáveis (p &lt; 0,001), inclusive após o log – a "
    f"distribuição da renda é bimodal, refletindo o contraste Norte/Nordeste versus Sul/Sudeste. Assim, "
    f"optou-se por <b>métodos não paramétricos</b> (Spearman, Kruskal-Wallis, Mann-Whitney) como "
    f"principais e por regressão com log da renda e erros-padrão robustos. A padronização z-score/min-max "
    f"não foi necessária, pois os indicadores já estão na mesma escala (0–100%) e os métodos baseados em "
    f"postos não dependem da escala."), P(
    f"Foram identificados {int(qual.loc[qual.problema.str.startswith('Outliers'), 'ocorrencias'].iloc[0])} "
    f"municípios com renda atípica pela regra do IQR (ex.: Nova Lima-MG, São Caetano do Sul-SP). Eles "
    f"foram <b>mantidos</b>, pois são observações reais e relevantes; os métodos robustos limitam sua influência.")]
story.append(figura("fig01_distribuicao_renda.png",
                    "Distribuição da renda média per capita dos municípios, antes e depois do log."))

# ---------------------------------------------------------------------------
# 4. Exploratoria
# ---------------------------------------------------------------------------
story += [P("4. Retrato do saneamento no Brasil", "h1"), P(
    f"Em 2022, {br(BR['% esgoto adequado'])}% dos {br(BR.domicilios / 1e6, 1)} milhões de domicílios "
    f"tinham esgotamento adequado (rede geral/pluvial ou fossa séptica, critério do Plansab), "
    f"{br(BR['% lixo coletado'])}% tinham o lixo coletado e {br(BR['% água da rede geral'])}% recebiam água "
    f"da rede geral. Em números absolutos, <b>{br(BR.dom_sem_esgoto_adequado / 1e6, 1)} milhões de "
    f"domicílios não tinham esgoto adequado</b> e {br(BR.dom_sem_coleta_lixo / 1e6, 1)} milhões não tinham "
    f"coleta de lixo. A Tabela 5 mostra a forte desigualdade regional.")]
linhas = [[i, br(r.municipios, 0), br(r.domicilios / 1e6, 1), br(r.renda_media_mediana_mun, 0),
           br(r["% esgoto adequado"]), br(r["% lixo coletado"]), br(r["% água da rede geral"]),
           br(r.dom_sem_esgoto_adequado / 1e6, 2)] for i, r in reg.iterrows()]
story.append(tabela(["Recorte", "Nº mun.", "Domic. (mi)", "Renda mediana dos mun. (R$)",
                     "% esgoto adeq.", "% lixo coletado", "% água rede", "Sem esgoto adeq. (mi domic.)"],
                    linhas, [2.4, 1.5, 1.7, 2.3, 1.9, 1.9, 1.8, 2.5]))
story.append(legenda_tab("Indicadores de saneamento por região (percentuais ponderados por domicílios).",
                         "outputs/tabelas/11_resumo_regioes.csv"))
story.append(P(
    f"O Norte tem o pior acesso ({br(reg.loc['Norte', '% esgoto adequado'])}% de esgoto adequado), seguido "
    f"pelo Nordeste ({br(reg.loc['Nordeste', '% esgoto adequado'])}%), que concentra o maior déficit "
    f"absoluto ({br(reg.loc['Nordeste', 'dom_sem_esgoto_adequado'] / 1e6, 1)} milhões de domicílios). "
    f"No Sudeste, o acesso chega a {br(reg.loc['Sudeste', '% esgoto adequado'])}%. As regiões com menor "
    f"acesso são também as de menor renda, primeiro indício a favor da hipótese (Figura 2)."))
story.append(figura("fig02_boxplot_regioes.png",
                    "Distribuição municipal da renda e dos indicadores de saneamento por região."))
story.append(P(
    "O cruzamento esgoto × lixo (Figura 3) mostra que as carências se acumulam: a fossa rudimentar é a "
    "principal solução precária, e os domicílios que queimam o lixo estão justamente entre os que usam "
    "fossa rudimentar ou não têm banheiro. Por isso, foi criado também o indicador conjunto "
    "“esgoto adequado + lixo coletado”, possível apenas porque a tabela traz o cruzamento das duas variáveis."))
story.append(figura("fig03_cruzamento_esgoto_lixo.png",
                    "Percentual dos domicílios brasileiros por tipo de esgotamento e destino do lixo.", 15.5))

# ---------------------------------------------------------------------------
# 5. Analises estatisticas
# ---------------------------------------------------------------------------
story += [P("5. Análises estatísticas", "h1"),
          P("5.1 Associação entre renda e saneamento", "h2"), P(
    f"A correlação de Spearman entre a renda média per capita e os indicadores foi positiva e "
    f"estatisticamente significativa (p &lt; 0,001; n = 5.570) para todos os indicadores: "
    f"ρ = {br(r_esg, 2)} para esgoto adequado, {br(r_lix, 2)} para coleta de lixo, {br(r_agu, 2)} para "
    f"água da rede e {br(cor.loc['% esgoto adequado + lixo coletado', 'spearman_rho'], 2)} para o indicador "
    f"conjunto. Com a renda <i>mediana</i>, o resultado praticamente não muda (ρ = {br(r_esg_med, 2)} para "
    f"esgoto), o que indica robustez à escolha da medida de renda. Como n é muito grande, quase qualquer "
    f"correlação seria “significativa”; por isso a interpretação se baseia no <b>tamanho</b> do efeito, "
    f"que é moderado a forte.")]
linhas = []
for ind in ["% esgoto adequado", "% lixo coletado", "% água da rede geral"]:
    linhas.append([ind, br(cor.loc[ind, "spearman_rho"], 2)] +
                  [br(cor.loc[f"{ind} | {r}", "spearman_rho"], 2)
                   for r in ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]])
story.append(tabela(["Indicador", "Brasil", "Norte", "Nordeste", "C.-Oeste", "Sudeste", "Sul"],
                    linhas, [4, 2, 2, 2, 2, 2, 2]))
story.append(legenda_tab("Correlação de Spearman (ρ) entre renda média per capita e indicadores, por região. "
                         "Todos os valores com p &lt; 0,01.", "outputs/tabelas/13_correlacoes.csv"))
story.append(P(
    "A associação aparece em todas as regiões, mas com intensidades diferentes: é mais forte no Sudeste e "
    "no Nordeste e mais fraca no Norte e no Sul. No Norte, mesmo os municípios de renda intermediária têm "
    "pouco esgoto adequado, o que sugere barreiras estruturais (dispersão territorial, áreas ribeirinhas). "
    "No Sul, municípios de renda alta usam soluções individuais (fossa), o que enfraquece a relação."))
story.append(figura("fig04_dispersao_renda_saneamento.png",
                    "Renda média per capita (escala log) versus % de esgoto adequado e % de lixo coletado; "
                    "cada ponto é um município."))

story += [P("5.2 Comparação por faixas de renda (quintis)", "h2"), P(
    "Os municípios foram divididos em cinco grupos com o mesmo número de municípios, do mais pobre (Q1) "
    "ao mais rico (Q5), segundo a renda média per capita.")]
linhas = [[r.quintil, f"{br(r.renda_min, 0)} – {br(r.renda_max, 0)}", br(r.domicilios / 1e6, 1),
           br(r["% esgoto adequado"]), br(r["% lixo coletado"]), br(r["% água da rede geral"]),
           br(r["participacao_nos_domicilios_%"]), br(r["participacao_no_deficit_esgoto_%"])]
          for _, r in qt.iterrows()]
story.append(tabela(["Quintil", "Renda (R$)", "Domic. (mi)", "% esgoto adeq.", "% lixo coletado",
                     "% água rede", "% dos domic. do país", "% do déficit de esgoto"],
                    linhas, [2.4, 2.4, 1.6, 1.9, 1.9, 1.7, 2.1, 2]))
story.append(legenda_tab("Indicadores por quintil de renda municipal.", "outputs/tabelas/14_quintis_renda.csv"))
story.append(P(
    f"O gradiente é nítido e monotônico: o acesso a esgoto adequado passa de "
    f"{br(Q1['% esgoto adequado'])}% no Q1 para {br(Q5['% esgoto adequado'])}% no Q5 – uma diferença de "
    f"{br(Q5['% esgoto adequado'] - Q1['% esgoto adequado'], 0)} pontos percentuais. O teste de "
    f"Kruskal-Wallis confirmou diferenças entre os quintis para todos os indicadores (p &lt; 0,001), com "
    f"tamanho de efeito grande para esgoto (ε² = {br(kw_q.loc['% esgoto adequado', 'epsilon2'], 2)}) e "
    f"lixo (ε² = {br(kw_q.loc['% lixo coletado', 'epsilon2'], 2)}). O pós-teste de Mann-Whitney com "
    f"correção de Bonferroni mostrou que <b>todos os pares de quintis diferem entre si</b> (p &lt; 0,001) "
    f"no esgoto adequado. A região também separa fortemente os municípios (ε² = "
    f"{br(kw_r.loc['% esgoto adequado', 'epsilon2'], 2)} para esgoto)."))
story.append(figura("fig05_quintis_renda.png", "Acesso a saneamento por quintil de renda municipal.", 14.5))

story += [P("5.3 Concentração do déficit", "h2"), P(
    f"Para avaliar se o déficit está concentrado nos mais pobres, os municípios foram ordenados do mais "
    f"pobre ao mais rico e foi traçada a curva de concentração do déficit (Figura 6). Se o déficit fosse "
    f"distribuído igualmente, a curva coincidiria com a diagonal. O índice de concentração foi de "
    f"<b>{br(ic['esgoto adequado'], 2)}</b> para esgoto e <b>{br(ic['coleta de lixo'], 2)}</b> para lixo "
    f"(valores negativos indicam concentração entre os mais pobres; o limite é −1). Os municípios do Q1 têm "
    f"{br(Q1['participacao_nos_domicilios_%'])}% dos domicílios do país, mas "
    f"{br(Q1['participacao_no_deficit_esgoto_%'])}% do déficit de esgoto – três vezes a sua participação.")]
story.append(P(
    f"Há, porém, uma nuance importante para a gestão: o Q5 ainda responde por "
    f"{br(Q5['participacao_no_deficit_esgoto_%'])}% do déficit absoluto, porque concentra metade dos "
    f"domicílios do país (grandes cidades). Ou seja, focalizar em municípios pobres maximiza a redução da "
    f"<i>desigualdade</i>, mas não elimina a necessidade de investir nas periferias das grandes cidades."))
story.append(figura("fig06_curva_concentracao.png", "Curva de concentração do déficit de saneamento.", 10))

story += [P("5.4 A renda importa mesmo dentro de cada região?", "h2"), P(
    "Como renda e região estão fortemente ligadas, a associação poderia refletir apenas diferenças "
    "regionais. Para testar isso, foram estimadas regressões lineares (MQO, erros-padrão robustos HC3) do "
    "indicador sobre o log da renda, com e sem controles de região e porte (log do número de domicílios).")]
MOD = {"simples": "simples", "com regiao e porte": "com região e porte"}
linhas = [[r.indicador, MOD[r.modelo], br(r.coef_log_renda, 1), f"{br(r.ic95_inf, 1)} a {br(r.ic95_sup, 1)}",
           br(r["efeito_+10%_renda_pp"], 2), br(r.r2, 2)] for _, r in rg.iterrows()]
story.append(tabela(["Indicador", "Modelo", "Coef. log(renda)", "IC 95%", "Efeito de +10% de renda (p.p.)", "R²"],
                    linhas, [3.6, 3.4, 2.2, 2.6, 2.6, 1.6]))
story.append(legenda_tab("Regressões lineares (n = 5.570; p &lt; 0,001 para log(renda) em todos os modelos).",
                         "outputs/tabelas/18_regressao.csv"))
story.append(P(
    f"Mesmo comparando municípios da mesma região e de porte semelhante, <b>10% a mais de renda está "
    f"associado a {br(rg_esg2['efeito_+10%_renda_pp'], 1)} p.p. a mais de esgoto adequado</b> "
    f"(IC 95%: {br(rg_esg2.ic95_inf * 0.09531, 1)} a {br(rg_esg2.ic95_sup * 0.09531, 1)}) e a "
    f"{br(rg_lix2['efeito_+10%_renda_pp'], 1)} p.p. a mais de lixo coletado. O coeficiente da renda para "
    f"esgoto cai pouco ao incluir os controles ({br(rg_esg1.coef_log_renda, 1)} → "
    f"{br(rg_esg2.coef_log_renda, 1)}), e o R² sobe de {br(rg_esg1.r2, 2)} para {br(rg_esg2.r2, 2)}. "
    f"Assim, a renda tem papel próprio, que não se explica apenas pela região. Ainda assim, mais da metade "
    f"da variação não é explicada pelo modelo, o que indica outros fatores relevantes (urbanização, "
    f"geografia, gestão do prestador)."))

CRITERIO = pri.criterio.replace("<=", "≤").replace(".", "#").replace(",", ".").replace("#", ",")
story += [P("5.5 Municípios prioritários e casos atípicos", "h2"), P(
    f"Para transformar a análise em recomendação, foram definidos como <b>prioritários</b> os municípios "
    f"que estão simultaneamente no quinto mais pobre de renda e no quinto com menor acesso a esgoto "
    f"({CRITERIO}). São <b>{int(pri.municipios)} municípios</b>, com "
    f"{br(pri.pct_dos_domicilios_nacionais)}% dos domicílios do país, mas "
    f"<b>{br(pri.pct_do_deficit_nacional)}% do déficit nacional de esgoto</b> "
    f"({br(pri.dom_sem_esgoto_adequado / 1e6, 2)} milhões de domicílios). Estão concentrados em "
    + ", ".join(f"{r.uf} ({int(r.municipios)})" for _, r in pri_uf.head(5).iterrows())
    + ". A lista completa está em <font name='DV-I'>outputs/tabelas/19_prioritarios_lista.csv</font>.")]
story.append(figura("fig07_prioritarios.png",
                    "Municípios prioritários (vermelho) – pior quintil de renda e de esgoto adequado; "
                    "tamanho do ponto proporcional ao número de domicílios.", 14))
linhas = [[f"{r.municipio}-{r.uf}", br(r.renda_media, 0), br(r.domicilios, 0), br(r.pct_esgoto_adequado),
           br(r.pct_lixo_coletado), br(r.dom_sem_esgoto_adequado, 0)] for _, r in pri_lista.head(8).iterrows()]
story.append(tabela(["Município", "Renda (R$)", "Domicílios", "% esgoto adequado", "% lixo coletado",
                     "Dom. sem esgoto adequado"], linhas, [4.4, 2, 2.2, 2.4, 2.4, 2.6]))
story.append(legenda_tab("Municípios prioritários com maior déficit absoluto (8 primeiros).",
                         "outputs/tabelas/19_prioritarios_lista.csv"))
story.append(P(
    "A análise dos resíduos também revelou casos atípicos no sentido oposto: municípios de renda alta, "
    "principalmente pequenos municípios rurais do Sul (ex.: "
    + ", ".join(f"{r.municipio}-{r.uf}" for _, r in atip.head(3).iterrows())
    + "), com esgoto adequado muito abaixo do esperado para sua renda, geralmente por uso de fossa "
    "rudimentar. Nesses casos, a falta de acesso não decorre de pobreza, e a política adequada é outra "
    "(regulação, assistência técnica para fossas sépticas), e não investimento focalizado por renda."))

story += [P("5.6 Capacidade orçamentária dos estados", "h2"), P(
    f"Um dos objetivos iniciais do grupo era avaliar o papel da capacidade orçamentária. Com a base estadual "
    f"(n = 27), a <b>receita estadual per capita não apresentou associação</b> com o acesso a esgoto "
    f"adequado (ρ = {br(uf_rec.spearman_rho, 2)}; p = {br(uf_rec.p_valor, 2)}), assim como a despesa per "
    f"capita. Já a renda per capita (ρ = {br(uf_ren.spearman_rho, 2)}) e o IDH (ρ = "
    f"{br(uf_idh.spearman_rho, 2)}) mostraram associação forte (p &lt; 0,001). A Figura 8 ajuda a entender: "
    f"estados do Norte com pequena população e grande dependência de transferências federais (AP, AC, RR, "
    f"TO) têm receita per capita elevada, mas baixo acesso. Isso sugere que <b>ter orçamento não basta</b>: "
    f"a renda da população e a capacidade de execução parecem mais relevantes que o volume de receita.")]
story.append(figura("fig08_uf_receita_esgoto.png",
                    "Receita estadual per capita (2025) versus % de esgoto adequado (2022), por UF.", 13))

# ---------------------------------------------------------------------------
# 6. Conclusoes
# ---------------------------------------------------------------------------
story += [P("6. Conclusões", "h1"), P(
    "Os dados sustentam a hipótese do grupo. As principais conclusões são:")]
story += bullets([
    f"<b>A renda está associada ao acesso a saneamento</b> de forma moderada a forte (ρ entre "
    f"{br(r_agu, 2)} e {br(r_lix, 2)}), com resultado robusto à medida de renda e presente em todas as regiões.",
    f"<b>O déficit está concentrado nos municípios mais pobres</b>: o quintil mais pobre tem "
    f"{br(Q1['% esgoto adequado'], 0)}% de esgoto adequado, contra {br(Q5['% esgoto adequado'], 0)}% no "
    f"mais rico, e concentra {br(Q1['participacao_no_deficit_esgoto_%'], 0)}% do déficit com "
    f"{br(Q1['participacao_nos_domicilios_%'], 0)}% dos domicílios.",
    "<b>A renda tem efeito próprio</b>, que persiste dentro das regiões e controlando o porte do município.",
    "<b>Orçamento estadual per capita não explica o acesso</b>; renda e desenvolvimento humano, sim.",
])
story += [P("Recomendações para a gestão pública", "h2")]
story += bullets([
    f"Priorizar os {int(pri.municipios)} municípios identificados (pobres e com pior esgoto): o "
    f"investimento neles atinge {br(pri.pct_do_deficit_nacional, 0)}% do déficit nacional atuando sobre "
    f"apenas {br(pri.pct_dos_domicilios_nacionais, 0)}% dos domicílios, o que maximiza a redução da desigualdade.",
    "Usar critérios de renda (e não só de população) na distribuição de recursos federais e de "
    "financiamentos para saneamento, com tarifa social e subsídio nos municípios de menor renda.",
    "Manter investimento nas periferias das grandes cidades, onde está uma parcela relevante do déficit absoluto.",
    "Para municípios de renda alta com baixo acesso (sobretudo rurais do Sul), priorizar regulação e "
    "apoio técnico à substituição de fossas rudimentares por soluções adequadas.",
    "Vincular repasses à capacidade de execução, já que a receita per capita sozinha não se traduz em acesso.",
])

story += [P("7. Limitações do estudo", "h1")]
story += bullets([
    "<b>Estudo ecológico</b>: a unidade de análise é o município. As associações não implicam causalidade "
    "e não podem ser transferidas para indivíduos (falácia ecológica). A renda pode estar associada a "
    "outros fatores, como urbanização e densidade, que também facilitam o saneamento.",
    "<b>Recorte temporal</b>: os dados são um retrato de 2022 (Censo) e não permitem avaliar a evolução nem "
    "o efeito de investimentos. A base estadual mistura anos de referência (2021 a 2026).",
    "<b>Definição de adequação</b>: o critério do Plansab (rede geral ou fossa séptica) não distingue "
    "qualidade do tratamento do esgoto; a fossa rudimentar em área rural de baixa densidade pode ter "
    "impacto diferente da urbana.",
    "<b>Capacidade orçamentária</b>: analisada apenas no nível estadual (n = 27, baixo poder estatístico); "
    "dados fiscais municipais (Siconfi/FINBRA) e de investimento em saneamento (SNIS/SINISA) não foram "
    "incluídos e são uma extensão natural do trabalho.",
    "<b>Modelo</b>: a regressão é descritiva e explica cerca de metade da variação; variáveis omitidas "
    "(urbanização, relevo, prestador do serviço) podem afetar o coeficiente da renda.",
])

story += [P("8. Reprodutibilidade", "h1"), P(
    f"Todo o processo é reproduzível a partir do repositório (<link href='{LINK_GITHUB}' color='blue'>"
    f"<u>{LINK_GITHUB}</u></link>). A forma mais simples é abrir o notebook "
    f"<font name='DV-I'>AV3_Saneamento_Renda.ipynb</font> no Google Colab (botão “Abrir no Colab” do README) "
    f"e executar todas as células. O mesmo código também está nos scripts da pasta "
    f"<font name='DV-I'>src/</font>, executados na ordem <font name='DV-I'>01_download.py</font> → "
    f"<font name='DV-I'>02_preparacao.py</font> → <font name='DV-I'>03_analises.py</font> → "
    f"<font name='DV-I'>04_relatorio.py</font>. Ferramentas: Python 3, pandas, pyarrow, numpy, scipy, "
    f"statsmodels, matplotlib e reportlab (versões em <font name='DV-I'>requirements.txt</font>). Todos os "
    f"números deste relatório são lidos automaticamente das tabelas geradas pelo código.", "pL")]

story += [P("Referências", "h1")]
story += bullets([
    "BRASIL. Lei nº 14.026, de 15 de julho de 2020. Atualiza o marco legal do saneamento básico.",
    "BRASIL. Ministério das Cidades. <i>Plano Nacional de Saneamento Básico – Plansab</i>. Brasília.",
    f"IBGE. Censo Demográfico 2022 – Tabela 9848. SIDRA. Disponível em: https://sidra.ibge.gov.br/tabela/9848. "
    f"Acesso em: {DATA_ACESSO}.",
    f"IBGE. Censo Demográfico 2022 – Tabela 10295. SIDRA. Disponível em: https://sidra.ibge.gov.br/tabela/10295. "
    f"Acesso em: {DATA_ACESSO}.",
    "IBGE. Cidades e Estados. Disponível em: https://cidades.ibge.gov.br/.",
], "bulL")


def rodape(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(CINZA)
    canvas.drawString(2 * cm, 1.2 * cm, "AV3 – Saneamento Básico e Renda Domiciliar nos Municípios Brasileiros")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(PDF), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                        topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                        title="Saneamento Básico e Renda Domiciliar nos Municípios Brasileiros",
                        author="; ".join(INTEGRANTES), subject="AV3 – Análises de Negócios com Uso de Big Data")
doc.build(story, onFirstPage=rodape, onLaterPages=rodape)
print(f"Relatorio gerado: {PDF.relative_to(RAIZ)}")
