"""Cálculo do plano de corte: pesos por faixa, passadas e refilo.

Hipótese de trabalho (ainda a confirmar com o PCP): todas as faixas de uma passada têm o mesmo
comprimento, então o peso de cada faixa é proporcional à sua largura em relação à largura da
bobina mãe; passadas = ceil(peso da faixa / kg máx. do rolo).
"""

import math
from dataclasses import dataclass, field


@dataclass
class Faixa:
    largura_mm: float
    kg_max_rolo: float | None = None  # None = sem limite (1 passada)
    item: str = ""
    sobra: bool = False  # vira rolo SB-001 em estoque


@dataclass
class Preparacao:
    peso_kg: float
    faixas: list[Faixa] = field(default_factory=list)


@dataclass
class FaixaCalculada:
    faixa: Faixa
    peso_kg: float
    passadas: int
    kg_por_rolo: float


@dataclass
class ResultadoPreparacao:
    faixas: list[FaixaCalculada]
    usado_mm: float
    refilo_mm: float
    refilo_kg: float
    erros: list[str]


@dataclass
class ResultadoPlano:
    preparacoes: list[ResultadoPreparacao]
    total_kg: float
    saldo_restante_kg: float
    erros: list[str]


def calcular_preparacao(largura_mae_mm: float, prep: Preparacao) -> ResultadoPreparacao:
    erros: list[str] = []
    if largura_mae_mm <= 0:
        erros.append("Largura da bobina mãe inválida.")
    if prep.peso_kg <= 0:
        erros.append("Informe o peso da preparação.")
    if not prep.faixas:
        erros.append("Adicione ao menos uma faixa.")
    usado = sum(f.largura_mm for f in prep.faixas)
    refilo = largura_mae_mm - usado
    if any(f.largura_mm <= 0 for f in prep.faixas):
        erros.append("Toda faixa precisa de largura maior que zero.")
    if refilo < -1e-9:
        erros.append(f"As faixas somam {usado:g} mm, mais que a mãe ({largura_mae_mm:g} mm).")

    calculadas = []
    for f in prep.faixas:
        peso = prep.peso_kg * f.largura_mm / largura_mae_mm if largura_mae_mm > 0 else 0.0
        if f.kg_max_rolo and f.kg_max_rolo > 0:
            passadas = max(1, math.ceil(peso / f.kg_max_rolo - 1e-9))
        else:
            passadas = 1
        calculadas.append(FaixaCalculada(f, peso, passadas, peso / passadas))
    refilo_kg = prep.peso_kg * max(refilo, 0) / largura_mae_mm if largura_mae_mm > 0 else 0.0
    return ResultadoPreparacao(calculadas, usado, refilo, refilo_kg, erros)


def calcular_plano(largura_mae_mm: float, saldo_kg: float, preps: list[Preparacao]) -> ResultadoPlano:
    resultados = [calcular_preparacao(largura_mae_mm, p) for p in preps]
    total = sum(p.peso_kg for p in preps)
    erros = []
    if not preps:
        erros.append("Adicione ao menos uma preparação.")
    if total > saldo_kg + 1e-9:
        erros.append(f"O plano usa {total:,.0f} kg, mais que o saldo do lote ({saldo_kg:,.0f} kg).")
    return ResultadoPlano(resultados, total, saldo_kg - total, erros)


def plano_para_dict(lote: dict, preps: list[Preparacao], resultado: ResultadoPlano) -> dict:
    """Plano estruturado (sem objetos), pronto para salvar em JSON e para a automação futura ler."""
    return {
        "lote": lote["lote"], "codigo": lote["codigo"], "descricao": lote.get("descricao", ""),
        "espessura_mm": lote["espessura_mm"], "largura_mm": lote["largura_mm"],
        "saldo_kg": lote["saldo_kg"], "local": lote.get("local", ""),
        "dias_estoque": lote.get("dias_estoque"),
        "peso_total_kg": resultado.total_kg,
        "preparacoes": [
            {
                "peso_kg": prep.peso_kg, "refilo_mm": res.refilo_mm, "refilo_kg": res.refilo_kg,
                "faixas": [
                    {"largura_mm": fc.faixa.largura_mm, "kg_max_rolo": fc.faixa.kg_max_rolo,
                     "item": fc.faixa.item, "sobra": fc.faixa.sobra, "peso_kg": fc.peso_kg,
                     "passadas": fc.passadas, "kg_por_rolo": fc.kg_por_rolo}
                    for fc in res.faixas
                ],
            }
            for prep, res in zip(preps, resultado.preparacoes, strict=True)
        ],
    }
