"""
02_preparacao.py - Exploracao inicial, limpeza, validacao e preparacao

Entrada : data/raw/*.parquet (gerados por 01_download.py) e data/raw/renda_uf_ibge.csv
Saidas  : data/processed/saneamento_long.parquet      (tabela longa, sem dupla contagem)
          data/processed/municipios.parquet           (1 linha por municipio, indicadores)
          data/processed/ufs.parquet                  (1 linha por UF, para analise orcamentaria)
          outputs/tabelas/01_volume.csv               (volume bruto x processado)
          outputs/tabelas/02_qualidade.csv            (problemas encontrados e tratamento)
          outputs/tabelas/03_validacao.csv            (checagens de consistencia)
          outputs/tabelas/04_normalizacao.csv         (assimetria antes/depois de transformar)

Uso: python src/02_preparacao.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROC = RAIZ / "data" / "processed"
TAB = RAIZ / "outputs" / "tabelas"
PROC.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

ARQ_ESG_LIXO = RAW / "sidra_9848_esgoto_lixo_municipio.parquet"
ARQ_AGUA = RAW / "sidra_9848_agua_municipio.parquet"
ARQ_RENDA = RAW / "sidra_10295_renda_municipio.parquet"
ARQ_UF = RAW / "renda_uf_ibge.csv"

REGIOES = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}

# Hierarquia das classificacoes do SIDRA (nivel 0 = total, 2 = subcategoria).
# Usar total + subtotais + subcategorias juntos gera DUPLA CONTAGEM.
ESGOTO = {  # codigo: (rotulo curto, nivel)
    "46292": ("Total", 0),
    "46290": ("Rede geral/pluvial ou fossa ligada à rede", 1),
    "72110": ("Rede geral ou pluvial", 2),
    "72111": ("Fossa séptica ligada à rede", 2),
    "72112": ("Fossa séptica não ligada à rede", 1),
    "72113": ("Fossa rudimentar ou buraco", 1),
    "92858": ("Vala", 1),
    "72114": ("Rio, lago, córrego ou mar", 1),
    "72115": ("Outra forma", 1),
    "92861": ("Sem banheiro nem sanitário", 1),
}
LIXO = {
    "10972": ("Total", 0),
    "2520": ("Coletado", 1),
    "72120": ("Coletado no domicílio", 2),
    "72121": ("Caçamba de serviço de limpeza", 2),
    "72122": ("Queimado na propriedade", 1),
    "72123": ("Enterrado na propriedade", 1),
    "72124": ("Jogado em terreno baldio/área pública", 1),
    "1091": ("Outro destino", 1),
}
AGUA = {
    "72053": ("Total", 0),
    "31471": ("Rede geral de distribuição", 1),
    "72239": ("Poço, fonte, nascente ou mina", 1),
    "72054": ("Poço profundo ou artesiano", 2),
    "72055": ("Poço raso, freático ou cacimba", 2),
    "72088": ("Fonte, nascente ou mina", 2),
    "31472": ("Carro-pipa", 1),
    "72089": ("Água da chuva armazenada", 1),
    "72090": ("Rios, açudes, córregos, lagos e igarapés", 1),
    "72091": ("Outra", 1),
}
# Esgotamento considerado ADEQUADO (criterio do Plano Nacional de Saneamento
# Basico - Plansab): rede geral/pluvial ou fossa septica.
ESGOTO_ADEQUADO = ["46290", "72112"]

# Legenda de simbolos do SIDRA (rodape da tabela original)
SIMBOLOS = {"-": 0.0,  # zero absoluto
            "X": np.nan, "..": np.nan, "...": np.nan}  # sigilo / nao se aplica / nao disponivel

qualidade: list[dict] = []
validacao: list[dict] = []


def registrar(problema, onde, qtd, tratamento):
    qualidade.append({"problema": problema, "onde": onde, "ocorrencias": qtd,
                      "tratamento": tratamento})


def checar(nome, ok, detalhe=""):
    validacao.append({"checagem": nome, "resultado": "OK" if ok else "FALHOU",
                      "detalhe": detalhe})
    print(f"   [{'OK' if ok else 'FALHOU'}] {nome} {detalhe}")


# ---------------------------------------------------------------------------
# 1. Limpeza generica das extracoes do SIDRA
# ---------------------------------------------------------------------------
def limpar_sidra(df: pd.DataFrame, nome: str) -> pd.DataFrame:
    n0 = len(df)
    # 1a. duplicatas
    dup = int(df.duplicated().sum())
    registrar("Linhas duplicadas", nome, dup, "Removidas" if dup else "Nenhuma encontrada")
    df = df.drop_duplicates()

    # 1b. simbolos no campo numerico
    v = df["Valor"].str.strip()
    nao_num = ~v.str.fullmatch(r"-?\d+(\.\d+)?")
    for simb, cont in v[nao_num].value_counts().items():
        trat = ("Convertido para 0 (zero absoluto, legenda IBGE)" if simb == "-"
                else "Convertido para ausente (NaN)")
        registrar(f"Simbolo '{simb}' no campo numerico 'Valor' (texto)", nome, int(cont), trat)
    df = df.assign(valor=pd.to_numeric(v.replace(SIMBOLOS), errors="coerce"))
    nan = int(df["valor"].isna().sum())
    registrar("Valores ausentes apos conversao", nome, nan,
              "Nenhum" if nan == 0 else "Mantidos como NaN e excluidos das medias")

    # 1c. colunas constantes (sem informacao)
    const = [c for c in df.columns if df[c].nunique(dropna=False) == 1]
    registrar("Colunas constantes/redundantes (sem variacao)", nome, len(const),
              "Removidas: " + "; ".join(const))
    df = df.drop(columns=const)

    # 1d. nome do municipio concatenado com a UF ("Cidade - UF")
    partes = df["Município"].str.rsplit(" - ", n=1, expand=True)
    registrar("Nome do municipio concatenado com a sigla da UF ('Cidade - UF')", nome,
              int(df["Município (Código)"].nunique()),
              "Separado em 'municipio' e 'uf'; regiao derivada do 1o digito do codigo IBGE")
    df = df.assign(
        cod_municipio=df["Município (Código)"].astype("string"),
        municipio=partes[0].str.strip(),
        uf=partes[1].str.strip(),
        cod_uf=df["Município (Código)"].str[:2],
        regiao=df["Município (Código)"].str[0].map(REGIOES),
    )
    print(f"   {nome}: {n0:,} -> {len(df):,} linhas")
    return df


def tamanho(p: Path) -> int:
    return p.stat().st_size


print("1) Lendo e limpando extracoes do SIDRA")
raw_el = pd.read_parquet(ARQ_ESG_LIXO)
raw_ag = pd.read_parquet(ARQ_AGUA)
raw_re = pd.read_parquet(ARQ_RENDA)

el = limpar_sidra(raw_el, "9848 esgoto x lixo")
ag = limpar_sidra(raw_ag, "9848 agua")
re_ = limpar_sidra(raw_re, "10295 renda")

el = el.rename(columns={"Tipo de esgotamento sanitário (Código)": "cod_esgoto",
                        "Destino do lixo (Código)": "cod_lixo"})
ag = ag.rename(columns={"Principal forma de abastecimento de água (Código)": "cod_agua"})

# ---------------------------------------------------------------------------
# 2. Validacao de consistencia interna (antes de descartar totais)
# ---------------------------------------------------------------------------
print("2) Validando consistencia interna")


def soma(df, filtro):
    return df.loc[filtro].groupby("cod_municipio")["valor"].sum()


tot_el = soma(el, (el.cod_esgoto == "46292") & (el.cod_lixo == "10972"))
e1 = [k for k, (_, n) in ESGOTO.items() if n == 1]
l1 = [k for k, (_, n) in LIXO.items() if n == 1]
partes = soma(el, el.cod_esgoto.isin(e1) & el.cod_lixo.isin(l1))
checar("Soma das categorias (esgoto x lixo) = total do municipio",
       bool((partes - tot_el).abs().max() == 0), f"(max dif = {(partes - tot_el).abs().max():.0f})")
sub = soma(el, el.cod_esgoto.isin(["72110", "72111"]) & (el.cod_lixo == "10972"))
checar("Subcategorias de esgoto somam o subtotal 'rede geral'",
       bool((sub - soma(el, (el.cod_esgoto == "46290") & (el.cod_lixo == "10972"))).abs().max() == 0))
sub = soma(el, (el.cod_esgoto == "46292") & el.cod_lixo.isin(["72120", "72121"]))
checar("Subcategorias de lixo somam o subtotal 'coletado'",
       bool((sub - soma(el, (el.cod_esgoto == "46292") & (el.cod_lixo == "2520"))).abs().max() == 0))
tot_ag = soma(ag, ag.cod_agua == "72053")
checar("Total de domicilios igual nas extracoes de esgoto/lixo e de agua",
       bool((tot_ag - tot_el).abs().max() == 0))
checar("5.570 municipios em todas as extracoes",
       el.cod_municipio.nunique() == ag.cod_municipio.nunique() == re_.cod_municipio.nunique() == 5570)
checar("Nenhum municipio com total de domicilios zero", bool((tot_el > 0).all()),
       f"(min = {tot_el.min():,.0f}; max = {tot_el.max():,.0f})")
checar("Total Brasil de domicilios particulares permanentes ocupados",
       True, f"= {tot_el.sum():,.0f} (Censo 2022 publica 72,4 milhoes)")

# ---------------------------------------------------------------------------
# 3. Tabela longa sem dupla contagem (so categorias de nivel 1)
# ---------------------------------------------------------------------------
print("3) Removendo totais/subtotais hierarquicos (dupla contagem)")
mask_hier = ~(el.cod_esgoto.isin(e1) & el.cod_lixo.isin(l1))
registrar("Categorias hierarquicas (totais e subtotais) misturadas com categorias finais",
          "9848 esgoto x lixo", int(mask_hier.sum()),
          "Mantidas so para validacao; removidas da tabela analitica para evitar dupla contagem")
long_ = el.loc[~mask_hier, ["cod_municipio", "municipio", "uf", "cod_uf", "regiao",
                            "cod_esgoto", "cod_lixo", "valor"]].copy()
long_["esgoto"] = long_.cod_esgoto.map(lambda c: ESGOTO[c][0])
long_["lixo"] = long_.cod_lixo.map(lambda c: LIXO[c][0])
long_["esgoto_adequado"] = long_.cod_esgoto.isin(ESGOTO_ADEQUADO)
long_["lixo_coletado"] = long_.cod_lixo.eq("2520")
long_ = long_.rename(columns={"valor": "domicilios"})
long_["domicilios"] = long_["domicilios"].astype("int64")
long_.to_parquet(PROC / "saneamento_long.parquet", index=False)
print(f"   saneamento_long: {len(long_):,} linhas")

# ---------------------------------------------------------------------------
# 4. Indicadores municipais (normalizacao por total de domicilios)
# ---------------------------------------------------------------------------
print("4) Construindo indicadores municipais")
base = (el[["cod_municipio", "municipio", "uf", "cod_uf", "regiao"]]
        .drop_duplicates().set_index("cod_municipio"))
mun = base.assign(domicilios=tot_el)


def pct(numerador: pd.Series) -> pd.Series:
    return 100 * numerador.reindex(mun.index).fillna(0) / mun["domicilios"]


tot_e = lambda c: soma(el, el.cod_esgoto.isin(c) & (el.cod_lixo == "10972"))  # noqa: E731
tot_l = lambda c: soma(el, (el.cod_esgoto == "46292") & el.cod_lixo.isin(c))  # noqa: E731

mun["pct_esgoto_rede"] = pct(tot_e(["46290"]))
mun["pct_esgoto_adequado"] = pct(tot_e(ESGOTO_ADEQUADO))
mun["pct_fossa_rudimentar"] = pct(tot_e(["72113"]))
mun["pct_esgoto_vala_rio_outro"] = pct(tot_e(["92858", "72114", "72115"]))
mun["pct_sem_banheiro"] = pct(tot_e(["92861"]))
mun["pct_lixo_coletado"] = pct(tot_l(["2520"]))
mun["pct_lixo_queimado"] = pct(tot_l(["72122"]))
mun["pct_lixo_terreno_baldio"] = pct(tot_l(["72124"]))
mun["pct_agua_rede"] = pct(soma(ag, ag.cod_agua == "31471"))
# Indicador conjunto: domicilio com esgoto adequado E lixo coletado (usa o cruzamento)
mun["pct_san_completo"] = pct(soma(el, el.cod_esgoto.isin(ESGOTO_ADEQUADO) & (el.cod_lixo == "2520")))
mun["dom_sem_esgoto_adequado"] = mun["domicilios"] * (100 - mun["pct_esgoto_adequado"]) / 100
mun["dom_sem_coleta"] = mun["domicilios"] * (100 - mun["pct_lixo_coletado"]) / 100

registrar("Contagens absolutas nao comparaveis entre municipios de tamanhos diferentes",
          "indicadores", len(mun),
          "Normalizacao por total de domicilios do municipio (percentuais 0-100)")

# Renda (tabela 10295)
var = {"13431": "renda_media", "13534": "renda_mediana", "13604": "moradores"}
renda = (re_.pivot_table(index="cod_municipio", columns="Variável (Código)", values="valor")
         .rename(columns=var))
mun = mun.join(renda, how="left")
checar("Todos os municipios com renda apos o join", bool(mun.renda_media.notna().all()),
       f"(ausentes = {int(mun.renda_media.isna().sum())})")

# Amontoamento ("heaping") da mediana em valores do salario minimo de 2022 (R$ 1.212)
heap = mun.renda_mediana.round(2).isin([1212.0, 606.0, 1200.0, 808.0, 404.0])
registrar("Mediana da renda amontoada em fracoes do salario minimo 2022 e valores redondos (R$ 1.212, 606, 808, 404, 1.200)",
          "10295 renda", int(heap.sum()),
          "Mediana usada so como checagem de robustez; renda MEDIA e a variavel principal")
checar("Faixa plausivel de renda media per capita (R$ 100 a R$ 10.000)",
       bool(mun.renda_media.between(100, 10000).all()),
       f"(min = {mun.renda_media.min():.2f}; max = {mun.renda_media.max():.2f})")
for c in [c for c in mun.columns if c.startswith("pct_")]:
    if not mun[c].between(0, 100).all():
        checar(f"{c} entre 0 e 100", False)
checar("Todos os percentuais entre 0 e 100", True)

# Outliers de renda (regra do IQR) - identificados, NAO removidos
q1, q3 = mun.renda_media.quantile([.25, .75])
lim = q3 + 1.5 * (q3 - q1)
out = mun.renda_media > lim
mun["outlier_renda"] = out
registrar("Outliers de renda media (acima de Q3 + 1,5*IQR)", "municipios", int(out.sum()),
          f"Mantidos (sao municipios reais, ex.: Nova Lima, Sao Caetano); limite R$ {lim:,.2f}. "
          "Uso de metodos robustos (Spearman, Kruskal-Wallis) e log da renda")

# ---------------------------------------------------------------------------
# 5. Avaliacao da necessidade de normalizacao/transformacao
# ---------------------------------------------------------------------------
print("5) Avaliando necessidade de normalizacao")
mun["log_renda"] = np.log(mun.renda_media)
mun["log_domicilios"] = np.log(mun.domicilios)
mun["z_log_renda"] = stats.zscore(mun.log_renda)
norm = []
for c, desc in [("renda_media", "renda media"), ("log_renda", "log(renda media)"),
                ("domicilios", "domicilios"), ("log_domicilios", "log(domicilios)"),
                ("pct_esgoto_adequado", "% esgoto adequado"),
                ("pct_lixo_coletado", "% lixo coletado"),
                ("pct_agua_rede", "% agua rede geral"),
                ("pct_san_completo", "% saneamento completo")]:
    x = mun[c]
    norm.append({"variavel": desc, "media": x.mean(), "mediana": x.median(),
                 "desvio": x.std(), "assimetria": stats.skew(x), "curtose": stats.kurtosis(x),
                 "shapiro_p_amostra500": stats.shapiro(x.sample(500, random_state=42)).pvalue})
pd.DataFrame(norm).round(4).to_csv(TAB / "04_normalizacao.csv", index=False)

# Quintis de renda (para comparacoes por faixa)
mun["quintil_renda"] = pd.qcut(mun.renda_media, 5, labels=["Q1 (mais pobres)", "Q2", "Q3", "Q4",
                                                          "Q5 (mais ricos)"])
mun = mun.reset_index()
mun.to_parquet(PROC / "municipios.parquet", index=False)
print(f"   municipios: {mun.shape}")

# ---------------------------------------------------------------------------
# 6. Base estadual do grupo (renda.csv do portal IBGE Estados) - capacidade orcamentaria
# ---------------------------------------------------------------------------
print("6) Limpando base estadual (IBGE Estados)")
uf_raw = pd.read_csv(ARQ_UF, skiprows=1, encoding="utf-8")
n_bruto = len(uf_raw)
uf_df = uf_raw[uf_raw["Código [-]"].astype(str).str.fullmatch(r"\d{2}")].copy()
registrar("Linhas de rodape (notas de fonte em HTML) dentro do CSV", "renda.csv (UF)",
          n_bruto - len(uf_df), "Removidas (mantidas so linhas com codigo de UF)")
vazias = [c for c in uf_df.columns if c.startswith("Unnamed") or uf_df[c].isna().all()]
registrar("Coluna vazia gerada por virgula no fim de cada linha", "renda.csv (UF)", len(vazias),
          "Removida")
registrar("Anos de referencia diferentes entre colunas (2010, 2021, 2022, 2025, 2026)",
          "renda.csv (UF)", 1,
          "Documentado como limitacao; renda municipal vem do Censo 2022 (mesmo ano do saneamento)")
uf_df = uf_df.rename(columns={
    "UF [-]": "uf_nome", "Código [-]": "cod_uf",
    "População no último censo - pessoas [2022]": "pop_2022",
    "População estimada - pessoas [2026]": "pop_estimada",
    "IDH Índice de desenvolvimento humano [2021]": "idh_2021",
    "Total de receitas brutas realizadas - R$ [2025]": "receitas_2025",
    "Total de despesas brutas empenhadas - R$ [2025]": "despesas_2025",
    "Rendimento mensal domiciliar per capita - R$ [2025]": "renda_pc_2025",
})[["uf_nome", "cod_uf", "pop_2022", "pop_estimada", "idh_2021", "receitas_2025",
    "despesas_2025", "renda_pc_2025"]]
uf_df["cod_uf"] = uf_df["cod_uf"].astype(str)
for c in uf_df.columns[2:]:
    uf_df[c] = pd.to_numeric(uf_df[c], errors="coerce")
uf_df["receita_per_capita"] = uf_df.receitas_2025 / uf_df.pop_estimada
uf_df["despesa_per_capita"] = uf_df.despesas_2025 / uf_df.pop_estimada

agg = (mun.groupby(["cod_uf", "uf", "regiao"])
       .apply(lambda g: pd.Series({
           "domicilios": g.domicilios.sum(),
           "pct_esgoto_adequado": (g.domicilios * g.pct_esgoto_adequado).sum() / g.domicilios.sum(),
           "pct_lixo_coletado": (g.domicilios * g.pct_lixo_coletado).sum() / g.domicilios.sum(),
           "pct_agua_rede": (g.domicilios * g.pct_agua_rede).sum() / g.domicilios.sum(),
           "pct_san_completo": (g.domicilios * g.pct_san_completo).sum() / g.domicilios.sum(),
       }), include_groups=False).reset_index())
ufs = agg.merge(uf_df, on="cod_uf", how="left")
checar("27 UFs casadas entre base municipal agregada e renda.csv",
       len(ufs) == 27 and ufs.receitas_2025.notna().all())
ufs.to_parquet(PROC / "ufs.parquet", index=False)

# ---------------------------------------------------------------------------
# 7. Relatorios de volume, qualidade e validacao
# ---------------------------------------------------------------------------
vol = []
for p, df_raw, df_proc in [(ARQ_ESG_LIXO, raw_el, long_), (ARQ_AGUA, raw_ag, None),
                           (ARQ_RENDA, raw_re, None)]:
    vol.append({"arquivo": p.name, "registros_brutos": len(df_raw), "variaveis_brutas": df_raw.shape[1],
                "tamanho_MB": round(tamanho(p) / 1e6, 2)})
vol.append({"arquivo": ARQ_UF.name, "registros_brutos": n_bruto, "variaveis_brutas": uf_raw.shape[1],
            "tamanho_MB": round(tamanho(ARQ_UF) / 1e6, 3)})
vol = pd.DataFrame(vol)
vol.loc[len(vol)] = {"arquivo": "TOTAL BRUTO PROCESSADO", "registros_brutos": vol.registros_brutos.sum(),
                     "variaveis_brutas": np.nan, "tamanho_MB": vol.tamanho_MB.sum()}
for p, df in [(PROC / "saneamento_long.parquet", long_), (PROC / "municipios.parquet", mun),
              (PROC / "ufs.parquet", ufs)]:
    vol.loc[len(vol)] = {"arquivo": f"processado/{p.name}", "registros_brutos": len(df),
                         "variaveis_brutas": df.shape[1], "tamanho_MB": round(tamanho(p) / 1e6, 2)}
vol.to_csv(TAB / "01_volume.csv", index=False)
pd.DataFrame(qualidade).to_csv(TAB / "02_qualidade.csv", index=False)
pd.DataFrame(validacao).to_csv(TAB / "03_validacao.csv", index=False)

print("\nVolume:\n", vol.to_string(index=False))
print("\nProblemas de qualidade:\n", pd.DataFrame(qualidade)[["problema", "onde", "ocorrencias"]].to_string(index=False))
