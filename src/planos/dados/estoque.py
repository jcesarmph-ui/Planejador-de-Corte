"""Leitura do estoque tratado (CSV gerado pelo script R `gerar_csv.R`)."""

from datetime import date
from pathlib import Path

import pandas as pd

COLUNAS = [
    "lote", "codigo", "tipo", "espessura_mm", "largura_mm",
    "entrada_kg", "saldo_kg", "data", "local", "fornecedor",
]


class EstoqueInvalido(Exception):
    """O CSV não tem o formato esperado."""


def carregar_estoque(caminho: Path, hoje: date | None = None) -> pd.DataFrame:
    """Lê o CSV limpo e acrescenta `dias_estoque` (calculado na hora, não vem do arquivo)."""
    try:
        tabela = pd.read_csv(caminho, dtype={"lote": str, "codigo": str}, keep_default_na=False)
    except FileNotFoundError as erro:
        raise EstoqueInvalido(f"Arquivo não encontrado: {caminho}") from erro
    faltando = [c for c in COLUNAS if c not in tabela.columns]
    if faltando:
        raise EstoqueInvalido("Colunas ausentes no estoque: " + ", ".join(faltando))
    tabela["data"] = pd.to_datetime(tabela["data"], errors="coerce")
    hoje_ts = pd.Timestamp(hoje or date.today())
    tabela["dias_estoque"] = (hoje_ts - tabela["data"]).dt.days.astype("Int64")
    return tabela[[*COLUNAS, "dias_estoque"]].sort_values("data", kind="stable").reset_index(drop=True)
