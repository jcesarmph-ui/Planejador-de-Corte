"""Regras sobre o estoque: filtros e faixa de risco por dias parado."""

import unicodedata

import pandas as pd

from planos.regras.premissas import limite_aviso_dias


def _simples(texto: str) -> str:
    """Minúsculas e sem acento, para a busca não ligar para isso."""
    base = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def filtrar(tabela: pd.DataFrame, tipo: str | None = None, busca: str = "") -> pd.DataFrame:
    """Filtra por tipo (None = todos) e por texto em lote, código, local ou fornecedor."""
    resultado = tabela
    if tipo:
        resultado = resultado[resultado["tipo"] == tipo]
    termo = _simples(busca).strip()
    if termo:
        alvo = resultado[["lote", "codigo", "local", "fornecedor"]].astype(str).agg(" ".join, axis=1)
        resultado = resultado[alvo.map(_simples).str.contains(termo, regex=False)]
    return resultado


def esta_parado(dias: int | None) -> bool:
    return dias is not None and not pd.isna(dias) and dias > limite_aviso_dias()


def resumo(tabela: pd.DataFrame) -> dict:
    """Números do topo da tela: lotes, saldo em toneladas e quanto está parado há mais de `limite_aviso_dias` dias."""
    parados = tabela[tabela["dias_estoque"] > limite_aviso_dias()]
    return {
        "lotes": len(tabela),
        "saldo_t": float(tabela["saldo_kg"].sum()) / 1000,
        "parados_lotes": len(parados),
        "parados_t": float(parados["saldo_kg"].sum()) / 1000,
    }
