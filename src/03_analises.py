"""
03_analises.py - Analises estatisticas, tabelas e graficos

Entrada : data/processed/municipios.parquet, saneamento_long.parquet, ufs.parquet
Saidas  : outputs/tabelas/1x_*.csv e outputs/figuras/fig*.png

Pergunta central: a renda domiciliar per capita do municipio esta associada ao
acesso a saneamento basico (esgoto adequado, coleta de lixo, agua da rede)?
Se sim, o deficit esta concentrado nos municipios mais pobres (o que justifica
investimento focalizado em vez de homogeneo)?

Uso: python src/03_analises.py
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402
from scipy import stats  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "data" / "processed"
TAB = RAIZ / "outputs" / "tabelas"
FIG = RAIZ / "outputs" / "figuras"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"figure.dpi": 120, "savefig.dpi": 150, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.alpha": .3,
                     "font.size": 10})
COR_REG = {"Norte": "#2a9d8f", "Nordeste": "#e76f51", "Centro-Oeste": "#e9c46a",
           "Sudeste": "#264653", "Sul": "#8ab17d"}
ORDEM_REG = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
IND = {"pct_esgoto_adequado": "% esgoto adequado",
       "pct_lixo_coletado": "% lixo coletado",
       "pct_agua_rede": "% água da rede geral",
       "pct_san_completo": "% esgoto adequado + lixo coletado"}

mun = pd.read_parquet(PROC / "municipios.parquet")
lon = pd.read_parquet(PROC / "saneamento_long.parquet")
ufs = pd.read_parquet(PROC / "ufs.parquet")
mun["regiao"] = pd.Categorical(mun.regiao, ORDEM_REG)
QUINTIS = list(mun.quintil_renda.cat.categories)


def br(x, d=2):
    """Numero no padrao brasileiro (1.234,56)."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(FIG / nome, bbox_inches="tight")
    plt.close(fig)
    print(f"   figura: outputs/figuras/{nome}")


def pond(g, col):
    """Media ponderada pelo numero de domicilios (= percentual de domicilios do grupo)."""
    return (g.domicilios * g[col]).sum() / g.domicilios.sum()


# ---------------------------------------------------------------------------
# A. Estatistica descritiva
# ---------------------------------------------------------------------------
print("A) Descritiva")
desc = mun[["renda_media", "renda_mediana", "domicilios", *IND]].describe(
    percentiles=[.1, .25, .5, .75, .9]).T.round(2)
desc.to_csv(TAB / "10_descritiva_municipios.csv")

linhas = []
for nome, g in [("Brasil", mun), *[(r, mun[mun.regiao == r]) for r in ORDEM_REG]]:
    linhas.append({"recorte": nome, "municipios": len(g), "domicilios": int(g.domicilios.sum()),
                   "renda_media_mediana_mun": g.renda_media.median(),
                   **{v: pond(g, k) for k, v in IND.items()},
                   "dom_sem_esgoto_adequado": int(g.dom_sem_esgoto_adequado.sum()),
                   "dom_sem_coleta_lixo": int(g.dom_sem_coleta.sum())})
reg = pd.DataFrame(linhas).round(2)
reg.to_csv(TAB / "11_resumo_regioes.csv", index=False)
print(reg.to_string(index=False))

# Composicao nacional esgoto x lixo (tabela cruzada, % dos domicilios)
ORD_ESG = ["Rede geral/pluvial ou fossa ligada à rede", "Fossa séptica não ligada à rede",
           "Fossa rudimentar ou buraco", "Vala", "Rio, lago, córrego ou mar", "Outra forma",
           "Sem banheiro nem sanitário"]
ORD_LIX = ["Coletado", "Queimado na propriedade", "Enterrado na propriedade",
           "Jogado em terreno baldio/área pública", "Outro destino"]
cruz = (lon.pivot_table(index="esgoto", columns="lixo", values="domicilios", aggfunc="sum")
        .reindex(index=ORD_ESG, columns=ORD_LIX))
cruz_pct = (100 * cruz / cruz.values.sum()).round(2)
cruz_pct.to_csv(TAB / "12_cruzamento_esgoto_lixo_brasil_pct.csv")

# Fig 1: distribuicao da renda (bruta x log) -> justificativa da transformacao
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].hist(mun.renda_media, bins=60, color="#264653")
ax[0].set(title=f"Renda média per capita (assimetria = {br(stats.skew(mun.renda_media))})",
          xlabel="R$ por mês", ylabel="Municípios")
ax[1].hist(mun.log_renda, bins=60, color="#2a9d8f")
ax[1].set(title=f"log(renda) (assimetria = {br(stats.skew(mun.log_renda))})",
          xlabel="log(R$)", ylabel="Municípios")
salvar(fig, "fig01_distribuicao_renda.png")

# Fig 2: boxplots por regiao
fig, axs = plt.subplots(1, 3, figsize=(14, 4.5))
for ax, col in zip(axs, ["renda_media", "pct_esgoto_adequado", "pct_lixo_coletado"]):
    dados = [mun.loc[mun.regiao == r, col] for r in ORDEM_REG]
    b = ax.boxplot(dados, patch_artist=True, showfliers=False, widths=.6)
    for p, r in zip(b["boxes"], ORDEM_REG):
        p.set_facecolor(COR_REG[r])
    ax.set_xticks(range(1, 6), ORDEM_REG, rotation=20)
    ax.set_title({"renda_media": "Renda média per capita (R$)", **IND}[col])
salvar(fig, "fig02_boxplot_regioes.png")

# Fig 3: composicao esgoto x lixo
fig, ax = plt.subplots(figsize=(11, 5.5))
im = ax.imshow(cruz_pct.values, cmap="Blues", aspect="auto")
ax.set_xticks(range(cruz_pct.shape[1]), cruz_pct.columns, rotation=30, ha="right")
ax.set_yticks(range(cruz_pct.shape[0]), cruz_pct.index)
for i in range(cruz_pct.shape[0]):
    for j in range(cruz_pct.shape[1]):
        v = cruz_pct.values[i, j]
        ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8,
                color="white" if v > 20 else "black")
ax.set_title("Brasil 2022 - % dos domicílios por tipo de esgoto x destino do lixo")
ax.grid(False)
fig.colorbar(im, ax=ax, label="% dos domicílios")
salvar(fig, "fig03_cruzamento_esgoto_lixo.png")

# ---------------------------------------------------------------------------
# B. Correlacao renda x saneamento
# ---------------------------------------------------------------------------
print("B) Correlacoes")
cor = []
for k, v in IND.items():
    rs, ps = stats.spearmanr(mun.renda_media, mun[k])
    rp, pp = stats.pearsonr(mun.log_renda, mun[k])
    rm, _ = stats.spearmanr(mun.renda_mediana, mun[k])
    cor.append({"indicador": v, "spearman_rho": rs, "spearman_p": ps,
                "pearson_r_log_renda": rp, "pearson_p": pp,
                "spearman_rho_renda_mediana(robustez)": rm})
    for r in ORDEM_REG:
        g = mun[mun.regiao == r]
        rr, pr = stats.spearmanr(g.renda_media, g[k])
        cor.append({"indicador": f"{v} | {r}", "spearman_rho": rr, "spearman_p": pr})
cor = pd.DataFrame(cor)
cor.to_csv(TAB / "13_correlacoes.csv", index=False)
print(cor.round(3).to_string(index=False))

# Fig 4: dispersao renda x esgoto adequado
fig, axs = plt.subplots(1, 2, figsize=(13, 5))
for ax, k in zip(axs, ["pct_esgoto_adequado", "pct_lixo_coletado"]):
    for r in ORDEM_REG:
        g = mun[mun.regiao == r]
        ax.scatter(g.renda_media, g[k], s=6, alpha=.45, color=COR_REG[r], label=r)
    xs = np.linspace(mun.log_renda.min(), mun.log_renda.max(), 100)
    m, b = np.polyfit(mun.log_renda, mun[k], 1)
    ax.plot(np.exp(xs), np.clip(m * xs + b, 0, 100), "k--", lw=1.5, label="tendência linear em log(renda)")
    ax.set_ylim(-3, 103)
    rho = stats.spearmanr(mun.renda_media, mun[k])[0]
    ax.set_xscale("log")
    ax.set(xlabel="Renda média domiciliar per capita (R$, escala log)", ylabel=IND[k],
           title=f"{IND[k]} x renda - Spearman ρ = {br(rho)} (n = {br(len(mun), 0)})")
axs[0].legend(markerscale=3, fontsize=8)
salvar(fig, "fig04_dispersao_renda_saneamento.png")

# ---------------------------------------------------------------------------
# C. Comparacao por quintis de renda + Kruskal-Wallis
# ---------------------------------------------------------------------------
print("C) Quintis de renda e testes de diferenca")
qt = []
for q in QUINTIS:
    g = mun[mun.quintil_renda == q]
    qt.append({"quintil": q, "municipios": len(g),
               "renda_min": g.renda_media.min(), "renda_max": g.renda_media.max(),
               "domicilios": int(g.domicilios.sum()),
               **{v: pond(g, k) for k, v in IND.items()},
               "dom_sem_esgoto_adequado": int(g.dom_sem_esgoto_adequado.sum())})
qt = pd.DataFrame(qt)
qt["participacao_no_deficit_esgoto_%"] = 100 * qt.dom_sem_esgoto_adequado / qt.dom_sem_esgoto_adequado.sum()
qt["participacao_nos_domicilios_%"] = 100 * qt.domicilios / qt.domicilios.sum()
qt.round(2).to_csv(TAB / "14_quintis_renda.csv", index=False)
print(qt.round(1).to_string(index=False))


def kruskal(grupo):
    res = []
    for k, v in IND.items():
        amostras = [mun.loc[mun[grupo] == c, k] for c in mun[grupo].cat.categories]
        h, p = stats.kruskal(*amostras)
        n, kk = len(mun), len(amostras)
        eps2 = (h - kk + 1) / (n - kk)  # epsilon^2 (tamanho de efeito)
        res.append({"fator": grupo, "indicador": v, "H": h, "p_valor": p, "epsilon2": eps2})
    return res


kw = pd.DataFrame(kruskal("quintil_renda") + kruskal("regiao"))
kw.to_csv(TAB / "15_kruskal_wallis.csv", index=False)
print(kw.round(4).to_string(index=False))

# Pos-teste: Mann-Whitney par a par com correcao de Bonferroni (esgoto adequado, quintis)
pares = []
comb = list(combinations(QUINTIS, 2))
for a, b in comb:
    xa = mun.loc[mun.quintil_renda == a, "pct_esgoto_adequado"]
    xb = mun.loc[mun.quintil_renda == b, "pct_esgoto_adequado"]
    u, p = stats.mannwhitneyu(xa, xb)
    pares.append({"grupo_a": a, "grupo_b": b, "mediana_a": xa.median(), "mediana_b": xb.median(),
                  "U": u, "p_bonferroni": min(1, p * len(comb))})
pd.DataFrame(pares).round(4).to_csv(TAB / "16_posteste_quintis_esgoto.csv", index=False)

# Fig 5: indicadores por quintil
fig, ax = plt.subplots(figsize=(10, 5))
w = .2
x = np.arange(5)
for i, (k, v) in enumerate(IND.items()):
    ax.bar(x + (i - 1.5) * w, qt[v], w, label=v)
ax.set_xticks(x, QUINTIS)
ax.set(ylabel="% dos domicílios", ylim=(0, 105),
       title="Acesso a saneamento por quintil de renda municipal (ponderado por domicílios)")
ax.legend(fontsize=8, loc="lower right")
salvar(fig, "fig05_quintis_renda.png")

# Fig 6: concentracao do deficit (curva de concentracao)
o = mun.sort_values("renda_media")
x_c = np.r_[0, o.domicilios.cumsum() / o.domicilios.sum()]
y_c = np.r_[0, o.dom_sem_esgoto_adequado.cumsum() / o.dom_sem_esgoto_adequado.sum()]
y_l = np.r_[0, o.dom_sem_coleta.cumsum() / o.dom_sem_coleta.sum()]


def area(y, x):
    """Area sob a curva pela regra do trapezio."""
    return float(np.sum((x[1:] - x[:-1]) * (y[1:] + y[:-1]) / 2))


ic_esg = 1 - 2 * area(y_c, x_c)
ic_lix = 1 - 2 * area(y_l, x_c)
fig, ax = plt.subplots(figsize=(6, 6))
ax.plot(x_c, y_c, label=f"Sem esgoto adequado (IC = {br(ic_esg)})", color="#e76f51")
ax.plot(x_c, y_l, label=f"Sem coleta de lixo (IC = {br(ic_lix)})", color="#2a9d8f")
ax.plot([0, 1], [0, 1], "k:", label="Igualdade")
ax.set(xlabel="% acumulado de domicílios (municípios do mais pobre ao mais rico)",
       ylabel="% acumulado do déficit", title="Curva de concentração do déficit")
ax.legend(fontsize=8)
salvar(fig, "fig06_curva_concentracao.png")
pd.DataFrame({"deficit": ["esgoto adequado", "coleta de lixo"],
              "indice_concentracao": [ic_esg, ic_lix]}).round(4).to_csv(
    TAB / "17_indice_concentracao.csv", index=False)

# ---------------------------------------------------------------------------
# D. Regressao: a renda continua relevante dentro de cada regiao?
# ---------------------------------------------------------------------------
print("D) Regressao linear (OLS, erros robustos HC3)")
mods = {}
for k in ["pct_esgoto_adequado", "pct_lixo_coletado", "pct_agua_rede"]:
    m1 = smf.ols(f"{k} ~ log_renda", mun).fit(cov_type="HC3")
    m2 = smf.ols(f"{k} ~ log_renda + C(regiao, Treatment('Sudeste')) + log_domicilios",
                 mun).fit(cov_type="HC3")
    mods[k] = (m1, m2)
reg_tab = []
for k, (m1, m2) in mods.items():
    for nome, m in [("simples", m1), ("com regiao e porte", m2)]:
        reg_tab.append({"indicador": IND[k], "modelo": nome, "n": int(m.nobs),
                        "coef_log_renda": m.params["log_renda"],
                        "ic95_inf": m.conf_int().loc["log_renda", 0],
                        "ic95_sup": m.conf_int().loc["log_renda", 1],
                        "p_valor": m.pvalues["log_renda"], "r2": m.rsquared,
                        "efeito_+10%_renda_pp": m.params["log_renda"] * np.log(1.1)})
reg_tab = pd.DataFrame(reg_tab)
reg_tab.to_csv(TAB / "18_regressao.csv", index=False)
print(reg_tab.round(3).to_string(index=False))
with open(TAB / "18_regressao_resumo_completo.txt", "w", encoding="utf-8") as f:
    for k, (m1, m2) in mods.items():
        f.write(f"===== {IND[k]} =====\n{m2.summary()}\n\n")

# ---------------------------------------------------------------------------
# E. Priorizacao: municipios pobres E com deficit + residuos do modelo
# ---------------------------------------------------------------------------
print("E) Priorizacao")
m2 = mods["pct_esgoto_adequado"][1]
mun["residuo_esgoto"] = m2.resid
lim_r = mun.renda_media.quantile(.2)
lim_s = mun.pct_esgoto_adequado.quantile(.2)
mun["prioritario"] = (mun.renda_media <= lim_r) & (mun.pct_esgoto_adequado <= lim_s)
pri = mun[mun.prioritario]
resumo_pri = pd.DataFrame([{
    "criterio": f"renda <= P20 (R$ {lim_r:,.2f}) e esgoto adequado <= P20 ({lim_s:.1f}%)",
    "municipios": len(pri), "domicilios": int(pri.domicilios.sum()),
    "dom_sem_esgoto_adequado": int(pri.dom_sem_esgoto_adequado.sum()),
    "pct_do_deficit_nacional": 100 * pri.dom_sem_esgoto_adequado.sum() / mun.dom_sem_esgoto_adequado.sum(),
    "pct_dos_domicilios_nacionais": 100 * pri.domicilios.sum() / mun.domicilios.sum()}])
resumo_pri.round(2).to_csv(TAB / "19_prioritarios_resumo.csv", index=False)
pri.groupby(["regiao", "uf"], observed=True).agg(
    municipios=("cod_municipio", "size"), domicilios=("domicilios", "sum"),
    dom_sem_esgoto=("dom_sem_esgoto_adequado", "sum")).reset_index().sort_values(
    "dom_sem_esgoto", ascending=False).round(0).to_csv(TAB / "19_prioritarios_por_uf.csv", index=False)
cols = ["cod_municipio", "municipio", "uf", "regiao", "renda_media", "domicilios",
        "pct_esgoto_adequado", "pct_lixo_coletado", "pct_agua_rede", "dom_sem_esgoto_adequado",
        "residuo_esgoto"]
pri.sort_values("dom_sem_esgoto_adequado", ascending=False)[cols].round(2).to_csv(
    TAB / "19_prioritarios_lista.csv", index=False)
# Casos atipicos: renda alta (Q5) mas esgoto muito abaixo do esperado
mun[mun.quintil_renda == QUINTIS[-1]].nsmallest(20, "residuo_esgoto")[cols].round(2).to_csv(
    TAB / "20_atipicos_ricos_sem_esgoto.csv", index=False)
print(resumo_pri.round(2).to_string(index=False))

# Fig 7: quadrantes
fig, ax = plt.subplots(figsize=(9, 6))
ax.scatter(mun.renda_media, mun.pct_esgoto_adequado, s=np.clip(mun.domicilios / 2000, 3, 200),
           c=np.where(mun.prioritario, "#e76f51", "#9aa5b1"), alpha=.5, edgecolor="none")
ax.axvline(lim_r, color="k", ls=":")
ax.axhline(lim_s, color="k", ls=":")
ax.set_xscale("log")
ax.set(xlabel="Renda média per capita (R$, log)", ylabel="% esgoto adequado",
       title=f"Municípios prioritários (vermelho): {len(pri)} municípios, "
             f"{br(pri.dom_sem_esgoto_adequado.sum() / 1e6)} mi domicílios sem esgoto adequado")
salvar(fig, "fig07_prioritarios.png")

# ---------------------------------------------------------------------------
# F. Nivel UF: capacidade orcamentaria (n = 27, analise complementar)
# ---------------------------------------------------------------------------
print("F) Capacidade orcamentaria (UF)")
uf_c = []
for x, nx in [("receita_per_capita", "receita estadual per capita 2025"),
              ("despesa_per_capita", "despesa estadual per capita 2025"),
              ("renda_pc_2025", "renda per capita 2025 (PNAD)"), ("idh_2021", "IDH 2021")]:
    for k, v in IND.items():
        r, p = stats.spearmanr(ufs[x], ufs[k])
        uf_c.append({"variavel_uf": nx, "indicador": v, "spearman_rho": r, "p_valor": p, "n": len(ufs)})
uf_c = pd.DataFrame(uf_c)
uf_c.round(4).to_csv(TAB / "21_correlacoes_uf_orcamento.csv", index=False)
print(uf_c.round(3).to_string(index=False))

fig, ax = plt.subplots(figsize=(8, 5.5))
for _, r in ufs.iterrows():
    ax.scatter(r.receita_per_capita, r.pct_esgoto_adequado, color=COR_REG[r.regiao], s=50)
    ax.annotate(r.uf, (r.receita_per_capita, r.pct_esgoto_adequado), xytext=(3, 3),
                textcoords="offset points", fontsize=8)
rho = uf_c.query("variavel_uf.str.startswith('receita') and indicador == '% esgoto adequado'").spearman_rho.iloc[0]
ax.set(xlabel="Receita estadual bruta per capita 2025 (R$)", ylabel="% esgoto adequado (2022)",
       title=f"UFs: receita per capita x esgoto adequado (Spearman ρ = {br(rho)}, n = 27)")
for r in ORDEM_REG:
    ax.scatter([], [], color=COR_REG[r], label=r)
ax.legend(fontsize=8)
salvar(fig, "fig08_uf_receita_esgoto.png")

mun.to_parquet(PROC / "municipios_com_resultados.parquet", index=False)
print("\nConcluido.")
