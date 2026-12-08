"""Cutting stock de uma preparação: entre os pedidos em aberto, quais juntar numa bobina.

Objetivo (nesta ordem): usar a maior largura possível da bobina (menor sobra), com o menor número de
faixas e atendendo primeiro os prazos mais curtos. Restrições: refilo mínimo, máximo de facas e, opcionalmente, o excesso máximo de peso da faixa sobre o
pedido (`excesso_max`, 1.0 = até o dobro): sem isso, um pedido pequeno de faixa larga viraria estoque.
Problema da mochila com larguras em décimos de mm (exato, sem heurística).
"""

from dataclasses import dataclass
from datetime import date

import pandas as pd

from planos.regras.premissas import refilo_minimo_mm

ESCALA = 10  # décimos de milímetro


@dataclass
class Pedido:
    nno: str
    cliente: str
    largura_mm: float
    kg: float
    prazo: date | None
    peso_max_rolo_kg: float | None = None


@dataclass
class Combinacao:
    escolhidos: list[Pedido]
    usado_mm: float
    sobra_mm: float
    aproveitamento: float  # 0 a 1, sobre a largura da bobina
    kg_por_pedido: dict[str, float]  # peso estimado de cada faixa no lote

    @property
    def atendidos(self) -> int:
        return sum(1 for p in self.escolhidos if self.kg_por_pedido[p.nno] >= p.kg - 1e-9)


def _urgencia(pedido: Pedido, hoje: date) -> float:
    if pedido.prazo is None:
        return 0.0
    return max(0.0, 60 - (pedido.prazo - hoje).days)  # quanto mais perto o prazo, maior


def melhor_combinacao(pedidos: list[Pedido], largura_mae_mm: float, saldo_kg: float,
                      refilo_min_mm: float | None = None, max_facas: int | None = None,
                      hoje: date | None = None, excesso_max: float | None = None) -> Combinacao | None:
    hoje = hoje or date.today()
    refilo_min_mm = refilo_minimo_mm() if refilo_min_mm is None else refilo_min_mm
    limite = round((largura_mae_mm - refilo_min_mm) * ESCALA)
    uteis = [p for p in pedidos if 0 < p.largura_mm and round(p.largura_mm * ESCALA) <= limite]
    if excesso_max is not None:  # a faixa não pode render muito mais que o pedido (viraria estoque)
        uteis = [p for p in uteis
                 if saldo_kg * p.largura_mm / largura_mae_mm <= p.kg * (1 + excesso_max) + 1e-9]
    if limite <= 0 or not uteis:
        return None
    # dp[w] = (faixas, -urgência, índices) com soma de larguras exatamente w; menor é melhor
    dp: dict[int, tuple[int, float, tuple[int, ...]]] = {0: (0, 0.0, ())}
    for i, p in enumerate(uteis):
        w = round(p.largura_mm * ESCALA)
        for soma, (n, urg, idx) in sorted(dp.items(), reverse=True):  # 0/1: cada pedido uma vez
            novo = soma + w
            if novo > limite or (max_facas is not None and n + 1 > max_facas):
                continue
            cand = (n + 1, urg - _urgencia(p, hoje), (*idx, i))
            atual = dp.get(novo)
            if atual is None or cand[:2] < atual[:2]:
                dp[novo] = cand
    melhor = max((w for w in dp if w > 0), default=None)
    if melhor is None:
        return None
    escolhidos = [uteis[i] for i in dp[melhor][2]]
    usado = sum(p.largura_mm for p in escolhidos)
    kg = {p.nno: saldo_kg * p.largura_mm / largura_mae_mm for p in escolhidos}
    return Combinacao(escolhidos, usado, largura_mae_mm - usado, usado / largura_mae_mm, kg)


def pedidos_da_carteira(carteira: pd.DataFrame, filhas: pd.DataFrame) -> tuple[list[Pedido], list[str]]:
    """Liga cada linha da carteira ao catálogo (pelo N.Nº) para obter a largura.

    Devolve (pedidos com largura conhecida, N.Nº sem cadastro ou sem largura).
    """
    por_nno = filhas.drop_duplicates("nno").set_index("nno")
    pedidos, sem_cadastro = [], []
    for _, linha in carteira.iterrows():
        nno = str(linha["nno"]).strip()
        if nno not in por_nno.index or pd.isna(por_nno.loc[nno, "largura_mm"]):
            sem_cadastro.append(nno)
            continue
        f = por_nno.loc[nno]
        prazo = linha.get("prazo")
        pedidos.append(Pedido(
            nno, str(linha.get("cliente") or f["cliente"]), float(f["largura_mm"]), float(linha["kg"]),
            None if pd.isna(prazo) else pd.Timestamp(prazo).date(),
            None if pd.isna(f["peso_max_rolo_kg"]) else float(f["peso_max_rolo_kg"])))
    return pedidos, sem_cadastro
