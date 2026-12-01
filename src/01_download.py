"""
01_download.py - Obtencao dos dados brutos (IBGE / SIDRA, Censo Demografico 2022)

Baixa, via API publica do SIDRA (https://apisidra.ibge.gov.br), tres extracoes
no nivel de MUNICIPIO e grava cada uma em data/raw/*.parquet SEM nenhum
tratamento (todos os campos como texto, exatamente como a API devolve).

  1. Tabela 9848 - domicilios por tipo de esgotamento sanitario x destino do lixo
  2. Tabela 9848 - domicilios por principal forma de abastecimento de agua
  3. Tabela 10295 - rendimento domiciliar per capita (medio e mediano) e moradores

Uso:
    python src/01_download.py            # baixa o que ainda nao existe
    python src/01_download.py --force    # baixa tudo de novo
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

API = "https://apisidra.ibge.gov.br/values"

# Codigos IBGE das 27 UFs (o SIDRA limita o numero de valores por consulta,
# por isso a tabela maior e baixada UF por UF).
UFS = [11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29,
       31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53]

# Categorias "Total" das classificacoes que NAO queremos abrir
TOT_TIPO_DOMICILIO = "c125/2932"
TOT_AGUA = "c301/72053"
TOT_CANALIZACAO = "c1817/72125"
TOT_LOCALIZACAO = "c2661/32776"
TOT_ESGOTO = "c11558/46292"
TOT_LIXO = "c67/10972"


def baixar(caminho: str, tentativas: int = 5) -> pd.DataFrame:
    """Consulta a API do SIDRA e devolve um DataFrame com os campos crus."""
    url = f"{API}/{caminho}"
    for i in range(1, tentativas + 1):
        try:
            r = requests.get(url, timeout=180)
            r.raise_for_status()
            dados = json.loads(r.content.decode("utf-8"))
            if isinstance(dados, str):  # a API devolve mensagem de erro como string
                raise RuntimeError(dados)
            cab, linhas = dados[0], dados[1:]
            df = pd.DataFrame(linhas).rename(columns=cab)
            return df.astype("string")
        except Exception as e:  # noqa: BLE001
            espera = 5 * i
            print(f"   ! falha ({e}); nova tentativa em {espera}s", file=sys.stderr)
            time.sleep(espera)
    raise RuntimeError(f"Nao foi possivel baixar {url}")


def extrair_esgoto_lixo() -> pd.DataFrame:
    partes = []
    for uf in UFS:
        caminho = (f"t/9848/n6/in%20n3%20{uf}/v/381/p/2022/"
                   f"c11558/all/c67/all/{TOT_TIPO_DOMICILIO}/{TOT_AGUA}/"
                   f"{TOT_CANALIZACAO}/{TOT_LOCALIZACAO}")
        df = baixar(caminho)
        print(f"   UF {uf}: {len(df):>6} linhas")
        partes.append(df)
    return pd.concat(partes, ignore_index=True)


def extrair_agua() -> pd.DataFrame:
    partes = []
    for uf in UFS:
        caminho = (f"t/9848/n6/in%20n3%20{uf}/v/381/p/2022/"
                   f"c301/all/{TOT_ESGOTO}/{TOT_LIXO}/{TOT_TIPO_DOMICILIO}/"
                   f"{TOT_CANALIZACAO}/{TOT_LOCALIZACAO}")
        partes.append(baixar(caminho))
    return pd.concat(partes, ignore_index=True)


def extrair_renda() -> pd.DataFrame:
    caminho = ("t/10295/n6/all/v/13431,13534,13604/p/2022/"
               "c2/6794/c86/95251/c58/95253")
    return baixar(caminho)


EXTRACOES = {
    "sidra_9848_esgoto_lixo_municipio.parquet": extrair_esgoto_lixo,
    "sidra_9848_agua_municipio.parquet": extrair_agua,
    "sidra_10295_renda_municipio.parquet": extrair_renda,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="baixar novamente")
    args, _ = ap.parse_known_args()  # ignora argumentos extras (ex.: kernel do Jupyter)

    manifesto = []
    for nome, func in EXTRACOES.items():
        destino = RAW / nome
        if destino.exists() and not args.force:
            print(f"[ok] {nome} ja existe (use --force para baixar de novo)")
            df = pd.read_parquet(destino)
        else:
            print(f"[..] baixando {nome}")
            df = func()
            df.to_parquet(destino, index=False)
        manifesto.append({
            "arquivo": nome,
            "linhas": len(df),
            "colunas": df.shape[1],
            "tamanho_bytes": destino.stat().st_size,
            "data_acesso": dt.date.fromtimestamp(destino.stat().st_mtime).isoformat(),
        })
        print(f"     {len(df):,} linhas x {df.shape[1]} colunas")

    pd.DataFrame(manifesto).to_csv(RAW / "manifesto_download.csv", index=False)
    print("\nManifesto salvo em data/raw/manifesto_download.csv")


if __name__ == "__main__":
    main()
