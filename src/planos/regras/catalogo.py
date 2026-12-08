"""Regras do catálogo: quais itens (filhas) saem de uma bobina e quais lotes dela há em estoque."""

import pandas as pd

from planos.regras.premissas import limite_aviso_dias


def itens_da_mae(codigo_mae: str, maes: pd.DataFrame, filhas: pd.DataFrame) -> pd.DataFrame:
    """Itens ligados à bobina pela coluna `mae` da planilha, com `cabe` e `motivo`.

    Cabe = largura nominal do item <= largura da bobina **e** espessura da bobina dentro da faixa do item
    (esp_min a esp_max; se faltar, nominal +-0,05). Sem dado da bobina, não dá para afirmar: não cabe.
    """
    linha = maes[maes["mae"] == codigo_mae]
    itens = filhas[filhas["mae"] == codigo_mae].copy()
    if linha.empty or pd.isna(linha.iloc[0]["largura_mm"]) or pd.isna(linha.iloc[0]["espessura_mm"]):
        itens["cabe"] = False
        itens["motivo"] = "Bobina sem largura/espessura cadastrada"
        return itens
    larg_mae = linha.iloc[0]["largura_mm"]
    esp_mae = linha.iloc[0]["espessura_mm"]
    esp_ini = itens["esp_min"].fillna(itens["espessura_mm"] - 0.05)
    esp_fim = itens["esp_max"].fillna(itens["espessura_mm"] + 0.05)
    largura_ok = itens["largura_mm"] <= larg_mae
    espessura_ok = (esp_ini <= esp_mae + 1e-9) & (esp_mae <= esp_fim + 1e-9)
    itens["cabe"] = largura_ok & espessura_ok
    itens["motivo"] = ""
    itens.loc[~espessura_ok, "motivo"] = "Espessura diferente da bobina"
    itens.loc[~largura_ok, "motivo"] = "Mais largo que a bobina"
    itens.loc[~largura_ok & ~espessura_ok, "motivo"] = "Mais largo e espessura diferente"
    return itens.sort_values(["cabe", "largura_mm"], ascending=[False, False]).reset_index(drop=True)


def lotes_da_mae(codigo_mae: str, estoque: pd.DataFrame) -> pd.DataFrame:
    """Lotes em estoque cujo código é o da bobina, do mais antigo para o mais novo (FIFO)."""
    return estoque[estoque["codigo"] == codigo_mae].sort_values("data", kind="stable")


def resumo_da_mae(lotes: pd.DataFrame) -> dict:
    parados = lotes[lotes["dias_estoque"] > limite_aviso_dias()]
    return {
        "lotes": len(lotes),
        "saldo_t": float(lotes["saldo_kg"].sum()) / 1000,
        "parados_lotes": len(parados),
        "parados_t": float(parados["saldo_kg"].sum()) / 1000,
    }
