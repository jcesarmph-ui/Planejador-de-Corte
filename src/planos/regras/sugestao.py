"""Sugestão FIFO: qual lote cortar primeiro e o porquê, com os números da análise de vendas.

Base: análise de 970 vendas (mai-out/2026) com custo de entrada. Os números das faixas ficam
neste arquivo (FAIXAS_DE_RISCO) para serem atualizados quando a análise for refeita.
"""

from dataclasses import dataclass

import pandas as pd

from planos.regras.estoque import LIMITE_AVISO_DIAS

SALDO_MINIMO_KG = 20  # abaixo disso o lote é resíduo, não vale uma preparação
FONTE_ANALISE = "Fonte: análise de 970 vendas, mai-out/2026."
CUIDADO = (
    "O FIFO não explica tudo: preço de entrada alto e cliente de preço fixo também geram margem negativa."
)


@dataclass(frozen=True)
class FaixaRisco:
    nome: str
    ate_dias: int | None  # None = sem limite
    historico: str


FAIXAS_DE_RISCO = [
    FaixaRisco("até 30 dias", 30, "6,8% das vendas negativas · margem 29,6%"),
    FaixaRisco("31 a 90 dias", 90, "18% a 20% das vendas negativas"),
    FaixaRisco("91 a 180 dias", 180, "24% das vendas negativas"),
    FaixaRisco("181 a 365 dias", 365, "31,5% das vendas negativas · margem -3,3%"),
    FaixaRisco("mais de 365 dias", None, "margem volta a 3,0% (lotes antigos, de custo baixo)"),
]


def faixa_de_risco(dias: int) -> FaixaRisco:
    for f in FAIXAS_DE_RISCO:
        if f.ate_dias is None or dias <= f.ate_dias:
            return f
    return FAIXAS_DE_RISCO[-1]


@dataclass
class Sugestao:
    lote: pd.Series
    motivos: list[str]
    parados_lotes: int
    parados_t: float
    recentes_lotes: int
    recentes_t: float


def _br(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _util(lotes: pd.DataFrame, largura_mae: float | None) -> pd.Series:
    util = lotes["saldo_kg"] >= SALDO_MINIMO_KG
    if largura_mae:
        util &= lotes["largura_mm"] >= largura_mae - 0.5  # lote mais estreito não rende o plano da mãe
    return util


def leitura(lote: pd.Series, sugerido: bool, largura_mae: float | None) -> str:
    if lote["saldo_kg"] < SALDO_MINIMO_KG:
        return "Saldo residual"
    if largura_mae and lote["largura_mm"] < largura_mae - 0.5:
        return f"Largura {_br(lote['largura_mm'], 0)} mm"
    if sugerido:
        return "Sugerido: mais antigo com saldo útil"
    if lote["dias_estoque"] > LIMITE_AVISO_DIAS:
        return "Parado há mais de 180 dias"
    return "Mais novo"


def tabela_de_lotes(lotes: pd.DataFrame, largura_mae: float | None, sugerido: str | None) -> pd.DataFrame:
    """Lotes em ordem FIFO com faixa de risco, histórico e a leitura de cada um."""
    t = lotes.sort_values("data", kind="stable").copy()
    t["faixa"] = t["dias_estoque"].map(lambda d: faixa_de_risco(int(d)).nome)
    t["historico"] = t["dias_estoque"].map(lambda d: faixa_de_risco(int(d)).historico)
    t["leitura"] = [leitura(r, r["lote"] == sugerido, largura_mae) for _, r in t.iterrows()]
    return t


def sugerir_lote(lotes: pd.DataFrame, largura_mae: float | None = None) -> Sugestao | None:
    """O lote mais antigo com saldo útil (e largura da mãe, se informada); None se não houver."""
    if lotes.empty:
        return None
    ordenados = lotes.sort_values("data", kind="stable")
    uteis = ordenados[_util(ordenados, largura_mae)]
    if uteis.empty:
        return None
    lote = uteis.iloc[0]
    dias = int(lote["dias_estoque"])
    faixa = faixa_de_risco(dias)
    parados = ordenados[ordenados["dias_estoque"] > LIMITE_AVISO_DIAS]
    mais_novos = uteis.iloc[1:]
    recentes = mais_novos[mais_novos["dias_estoque"] <= LIMITE_AVISO_DIAS]
    motivos = [f"É o mais antigo com saldo útil: {dias} dias em estoque ({faixa.nome})."]
    if dias > LIMITE_AVISO_DIAS:
        motivos.append(f"Nessa faixa: {faixa.historico}.")
    else:
        motivos.append(f"Faixa {faixa.nome}: {faixa.historico}. O lote ainda está dentro do prazo bom.")
    if len(parados):
        motivos.append(
            f"Há {len(parados)} lote(s) parados há mais de {LIMITE_AVISO_DIAS} dias "
            f"({_br(parados['saldo_kg'].sum() / 1000)} t): o mais antigo sai primeiro.")
    if len(recentes):
        motivos.append(
            f"{len(recentes)} lote(s) mais novos somam {_br(recentes['saldo_kg'].sum() / 1000)} t: "
            "podem esperar.")
    return Sugestao(
        lote, motivos, len(parados), float(parados["saldo_kg"].sum()) / 1000,
        len(recentes), float(recentes["saldo_kg"].sum()) / 1000,
    )
