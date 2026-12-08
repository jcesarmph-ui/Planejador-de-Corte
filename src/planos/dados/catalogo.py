"""Leitura do catálogo de bobinas mãe e itens (filhas), gerado pelo script R `gerar_maes_filhas.R`."""

from pathlib import Path

import pandas as pd

COLUNAS_MAES = ["mae", "descricao", "classificacao", "espessura_mm", "largura_mm", "especificacao"]
COLUNAS_FILHAS = [
    "cod_cliente", "nno", "espessura_mm", "esp_min", "esp_max", "largura_mm", "larg_min",
    "larg_max", "tipo", "mae", "material", "cliente", "peso_max_rolo_kg",
]


class CatalogoInvalido(Exception):
    """O CSV do catálogo não existe ou não tem o formato esperado."""


def _ler(caminho: Path, colunas: list[str]) -> pd.DataFrame:
    try:
        tabela = pd.read_csv(caminho, dtype=str, keep_default_na=False)
    except FileNotFoundError as erro:
        raise CatalogoInvalido(f"Arquivo não encontrado: {caminho}") from erro
    faltando = [c for c in colunas if c not in tabela.columns]
    if faltando:
        raise CatalogoInvalido(f"Colunas ausentes em {caminho.name}: " + ", ".join(faltando))
    return tabela[colunas]


def carregar_maes(caminho: Path) -> pd.DataFrame:
    tabela = _ler(caminho, COLUNAS_MAES)
    for c in ("espessura_mm", "largura_mm"):
        tabela[c] = pd.to_numeric(tabela[c], errors="coerce")
    return tabela


def carregar_filhas(caminho: Path) -> pd.DataFrame:
    tabela = _ler(caminho, COLUNAS_FILHAS)
    for c in ("espessura_mm", "esp_min", "esp_max", "largura_mm", "larg_min", "larg_max",
              "peso_max_rolo_kg"):
        tabela[c] = pd.to_numeric(tabela[c], errors="coerce")
    return tabela
