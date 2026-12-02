# Saneamento Básico e Renda Domiciliar nos Municípios Brasileiros (Censo 2022)

**Disciplina:** Análises de Negócios com Uso de Big Data — Trabalho Avaliativo AV3

[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MeloMicael/Trabalho-Av3-Nirton---Saneamento-Renda/blob/main/AV3_Saneamento_Renda.ipynb)

**Vídeo de apresentação:** https://youtu.be/bT-KL_KfhnU · **Relatório:** [`relatorio/Relatorio_AV3_Saneamento_Renda.pdf`](relatorio/Relatorio_AV3_Saneamento_Renda.pdf)

## Objetivo

Investigar, com dados de todos os **5.570 municípios brasileiros**, se a renda domiciliar per capita está associada ao acesso a saneamento básico (esgotamento sanitário adequado, coleta de lixo e água da rede geral) e se o déficit de saneamento está concentrado nos municípios mais pobres — hipótese que, se confirmada, justifica que o investimento público em saneamento seja **focalizado** (priorizando municípios de menor renda) em vez de homogêneo.

Perguntas de pesquisa:

1. Qual é o retrato do acesso a saneamento no Brasil e nas regiões?
2. Existe associação entre renda municipal e acesso a saneamento? Ela se mantém dentro de cada região e controlando pelo porte do município?
3. O déficit está concentrado nos municípios mais pobres? Quais municípios devem ser priorizados?
4. A capacidade orçamentária estadual (receita/despesa per capita) explica as diferenças entre UFs?

## Integrantes

- Alexandre Gabriel Francisco da Silva
- Cauã da Silva Pitangueiras Soares
- Gabriel Santos
- Micael De Jesus Melo
- Richard de Souza Santos

## Fonte dos dados

Todos os dados municipais vêm do **IBGE — Censo Demográfico 2022**, obtidos pela API pública do SIDRA. **Data de acesso: 30/11/2026.**

| Base | Identificação | Link específico | Recorte utilizado |
|---|---|---|---|
| Saneamento | SIDRA **Tabela 9848** — Domicílios particulares permanentes ocupados por tipo de domicílio, abastecimento de água, canalização, esgotamento sanitário, destino do lixo e localização | https://sidra.ibge.gov.br/tabela/9848 | Nível município (N6), ano 2022, variável 381 (domicílios), todas as categorias de esgotamento (c11558) × destino do lixo (c67); e, separadamente, todas as categorias de abastecimento de água (c301) |
| Renda | SIDRA **Tabela 10295** — Valor do rendimento domiciliar per capita, médio e mediano | https://sidra.ibge.gov.br/tabela/10295 | Nível município (N6), ano 2022, variáveis 13431 (renda média), 13534 (renda mediana), 13604 (moradores); sexo, cor/raça e idade = Total |
| Estados (complementar) | IBGE Cidades e Estados — painel de indicadores das UFs (arquivo `renda.csv` exportado pelo grupo) | https://cidades.ibge.gov.br/ *(substituir pelo link exato da exportação usada)* | 27 UFs: população, IDH 2021, receitas e despesas estaduais 2025, renda per capita 2025 |

As consultas exatas à API estão em [`src/01_download.py`](src/01_download.py). Exemplo (Rondônia):
`https://apisidra.ibge.gov.br/values/t/9848/n6/in%20n3%2011/v/381/p/2022/c11558/all/c67/all/c125/2932/c301/72053/c1817/72125/c2661/32776`

## Volume de dados

| Arquivo | Registros | Variáveis | Tamanho |
|---|---:|---:|---:|
| `data/raw/sidra_9848_esgoto_lixo_municipio.parquet` | 445.600 | 23 | 0,82 MB |
| `data/raw/sidra_9848_agua_municipio.parquet` | 55.700 | 23 | 0,27 MB |
| `data/raw/sidra_10295_renda_municipio.parquet` | 16.710 | 17 | 0,24 MB |
| `data/raw/renda_uf_ibge.csv` | 28 | 16 | 0,01 MB |
| **Total bruto processado** | **518.038** | — | **1,34 MB** |
| `data/processed/saneamento_long.parquet` | 194.950 | 12 | 0,39 MB |
| `data/processed/municipios.parquet` | 5.570 | 26 | 0,95 MB |

Todo o volume bruto é lido, validado e tratado (nenhuma amostragem). As análises estatísticas usam a população completa de municípios (n = 5.570). O único recorte é a análise estadual (n = 27), complementar. Detalhes em `outputs/tabelas/01_volume.csv`.

## Organização dos arquivos

```
projeto-av3/
├── README.md
├── AV3_Saneamento_Renda.ipynb   # notebook completo (Google Colab), mesmo código dos scripts
├── requirements.txt
├── src/
│   ├── 01_download.py      # obtenção dos dados (API SIDRA) -> data/raw/*.parquet
│   ├── 02_preparacao.py    # exploração, limpeza, validação, normalização -> data/processed/
│   ├── 03_analises.py      # estatística descritiva e inferencial, gráficos -> outputs/
│   └── 04_relatorio.py     # gera o relatório PDF a partir das saídas -> relatorio/
├── data/
│   ├── raw/                # dados brutos, sem tratamento
│   └── processed/          # dados tratados (parquet)
├── outputs/
│   ├── tabelas/            # CSVs com os resultados
│   └── figuras/            # gráficos PNG
└── relatorio/              # relatório final em PDF
```

## Ambiente de execução

- Google Colab (Python 3 e bibliotecas pré-instaladas; a célula 0 do notebook imprime as versões usadas)
- Localmente: Python 3.14.5 (Windows 11). O código também foi testado com Python 3.13, pandas 2.2 e numpy 2.1.
- Bibliotecas e versões em [`requirements.txt`](requirements.txt): pandas, pyarrow, numpy, scipy, statsmodels, matplotlib, requests, reportlab, pillow

## Como executar

### Opção 1 — Google Colab (recomendado)

1. Clique no botão **Abrir no Colab** no topo deste README (ou abra `AV3_Saneamento_Renda.ipynb` pelo Colab).
2. Menu **Ambiente de execução → Executar tudo**.

A primeira célula clona este repositório (os dados brutos já estão em `data/raw/`) e instala o `reportlab`. As demais bibliotecas já vêm no Colab. O notebook executa, em ordem, o mesmo código dos scripts `src/01` a `src/04`, com os gráficos e as tabelas exibidos nas células.

### Opção 2 — Localmente, com os scripts

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

python src/01_download.py    # 1) baixa os dados do IBGE (~2-5 min); pula arquivos já baixados
python src/02_preparacao.py  # 2) limpa, valida e gera as bases tratadas
python src/03_analises.py    # 3) gera tabelas e figuras
python src/04_relatorio.py   # 4) gera o relatório PDF (números lidos das tabelas)
```

A ordem é obrigatória: cada etapa lê as saídas da anterior. Os dados brutos já estão em `data/raw/`; para baixá-los novamente use `python src/01_download.py --force`.

## Preparação dos dados (resumo)

Problemas reais encontrados e tratamentos (lista completa em `outputs/tabelas/02_qualidade.csv`):

| Problema | Ocorrências | Tratamento |
|---|---:|---|
| Símbolo `-` no campo numérico (zero absoluto, legenda IBGE) | 147.711 + 7.059 | Convertido para 0 |
| Campo `Valor` armazenado como texto | 100% | Conversão numérica |
| Totais e subtotais hierárquicos misturados às categorias finais (dupla contagem) | 250.650 linhas | Usados só para validação; removidos da base analítica |
| Colunas constantes/redundantes | 16 a 18 por arquivo | Removidas |
| Nome do município concatenado com UF (`"Cidade - UF"`) | 5.570 | Separado em município e UF; região derivada do código IBGE |
| Contagens absolutas não comparáveis (municípios de 322 a 4,3 milhões de domicílios) | 5.570 | **Normalização** em % dos domicílios do município |
| Renda assimétrica (assimetria 0,86) e porte extremamente assimétrico (37,9) | — | Transformação log; métodos não paramétricos |
| Mediana da renda amontoada em frações do salário mínimo de 2022 | 990 municípios | Renda média como variável principal; mediana só para robustez |
| Outliers de renda (regra do IQR) | 50 municípios | Mantidos (são reais); métodos robustos |
| `renda.csv`: rodapé HTML dentro do CSV, coluna vazia, anos de referência diferentes | — | Linhas/colunas removidas; limitação documentada |

Checagens de consistência (todas OK, `outputs/tabelas/03_validacao.csv`): soma das categorias = total do município; subcategorias = subtotais; total de domicílios idêntico entre extrações; 5.570 municípios em todas as bases; total Brasil = 72.456.368 domicílios.

## Resultados (tabelas e figuras ↔ código)

| Saída | Gerada por | Conteúdo |
|---|---|---|
| `tabelas/01_volume.csv` … `04_normalizacao.csv` | `02_preparacao.py` | Volume, qualidade, validação, assimetria antes/depois do log |
| `tabelas/10_descritiva_municipios.csv`, `11_resumo_regioes.csv`, `12_cruzamento_esgoto_lixo_brasil_pct.csv` | `03_analises.py` (seção A) | Estatística descritiva, Brasil e regiões |
| `tabelas/13_correlacoes.csv` | seção B | Spearman e Pearson (log renda), geral e por região |
| `tabelas/14_quintis_renda.csv`, `15_kruskal_wallis.csv`, `16_posteste_quintis_esgoto.csv`, `17_indice_concentracao.csv` | seção C | Comparação por quintis, testes, concentração do déficit |
| `tabelas/18_regressao.csv`, `18_regressao_resumo_completo.txt` | seção D | OLS com erros robustos (HC3) |
| `tabelas/19_prioritarios_*.csv`, `20_atipicos_ricos_sem_esgoto.csv` | seção E | Municípios prioritários e casos atípicos |
| `tabelas/21_correlacoes_uf_orcamento.csv` | seção F | Capacidade orçamentária estadual (n = 27) |
| `figuras/fig01` … `fig08` | `03_analises.py` | Distribuição da renda, boxplots, cruzamento esgoto×lixo, dispersão, quintis, curva de concentração, prioritários, UFs |

### Principais achados

- **Brasil:** 77,4% dos domicílios têm esgoto adequado, 91,7% têm lixo coletado e 83,9% recebem água da rede geral — mas 16,4 milhões de domicílios ainda não têm esgoto adequado.
- **Associação forte com a renda:** Spearman ρ = 0,54 (esgoto) e 0,64 (lixo), n = 5.570. O resultado se repete com a renda mediana (robustez).
- **Gradiente por quintil:** esgoto adequado vai de 31% (Q1, mais pobres) a 92% (Q5). Kruskal-Wallis p < 0,001, com efeito grande (ε² = 0,29 para esgoto e 0,41 para lixo).
- **Déficit concentrado:** os 20% de municípios mais pobres têm 8% dos domicílios, mas 25% do déficit de esgoto. Índice de concentração = −0,45 (esgoto) e −0,60 (lixo).
- **Renda importa mesmo dentro da região:** controlando região e porte, +10% de renda está associado a +3,2 p.p. de esgoto adequado (IC 95% 2,9–3,5).
- **Prioritários:** 468 municípios (renda e esgoto no pior quintil) concentram 12% do déficit nacional com só 3% dos domicílios — sobretudo MA, BA, PA, AM e PI.
- **Capacidade orçamentária estadual não explica** o acesso (ρ ≈ 0, n = 27): UFs do Norte com receita per capita alta (AP, AC, RR) têm pouco esgoto adequado. Renda e IDH, sim (ρ = 0,78 e 0,85).

### Limitações

- Estudo **ecológico** (unidade = município): associações não implicam causalidade nem valem para indivíduos.
- Dados de 2022 (Censo); a base estadual mistura anos (2021–2026).
- "Esgoto adequado" segue o critério do Plansab (rede geral ou fossa séptica); fossa rudimentar em áreas rurais pode ter impacto diferente da urbana.
- A análise orçamentária é estadual e com n = 27 — baixo poder estatístico; finanças municipais não foram incluídas.
