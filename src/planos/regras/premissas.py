"""Premissas: valores e regras que o programa assumiu e que o comercial/PCP precisam confirmar.

Nada aqui é regra confirmada: cada premissa nasce "Pendente" e aparece na tela Premissas com aviso
amarelo até alguém clicar em Concordo (ou Não concordo, com comentário). O programa usa o valor
guardado em PARAMETROS, que a tela Premissas altera.
"""

from dataclasses import dataclass

PENDENTE, CONFIRMADA, CONTESTADA = "Pendente", "Confirmada", "Contestada"


@dataclass(frozen=True)
class Premissa:
    id: str
    titulo: str
    descricao: str
    usada_em: str
    unidade: str = ""  # vazio = premissa de texto (só confirmar)
    padrao: float | None = None
    minimo: float = 0.0
    maximo: float = 100000.0
    casas: int = 0
    texto_valor: str = ""  # regra escrita, quando não há número

    @property
    def numerica(self) -> bool:
        return self.padrao is not None


CATALOGO = [
    Premissa("refilo_min_mm", "Refilo mínimo da máquina",
             "Menor sobra de largura aceita em uma preparação. Valor ilustrativo.",
             "Demandas (combinação de pedidos)", "mm", 2.0, 0, 100, 1),
    Premissa("excesso_max_pct", "Excesso máximo da faixa sobre o pedido",
             "Quanto o peso da faixa pode passar do pedido; o excedente vira estoque. 0 = sem limite.",
             "Demandas (combinação de pedidos)", "%", 100, 0, 1000, 0),
    Premissa("saldo_util_min_kg", "Saldo mínimo para um lote ser útil",
             "Lote com saldo menor que isso é tratado como resíduo e não é sugerido.",
             "Sugestões e Demandas", "kg", 20, 0, 100000, 0),
    Premissa("limite_aviso_dias", "Dias parado para virar aviso amarelo",
             "Lote parado há mais que isso é destacado e priorizado no FIFO.",
             "Estoque, Itens e bobinas, Plano, Sugestões, Demandas", "dias", 180, 1, 3650, 0),
    Premissa("passadas", "Peso por faixa e número de passadas",
             "Hipótese ainda não confirmada com a produção.", "Plano de corte, Item novo, Demandas, E-mail",
             texto_valor=("Todas as faixas de uma passada têm o mesmo comprimento: o peso de cada faixa é "
                          "proporcional à largura dela sobre a largura da bobina (o refilo também pesa). "
                          "Passadas = peso da faixa ÷ kg máximo do rolo, arredondado para cima.")),
    Premissa("cabe", "Quando um item cabe em uma bobina",
             "Regra usada para listar os itens que saem de cada bobina.", "Itens e bobinas, Demandas",
             texto_valor=("O item cabe quando a largura nominal dele é menor ou igual à da bobina e a "
                          "espessura da bobina está entre a espessura mínima e a máxima do item. Não "
                          "considera material, norma nem exigência de cada cliente.")),
    Premissa("faixas_risco", "Faixas de risco do FIFO e histórico de margem",
             "Percentuais da análise de vendas; as faixas de 31 a 90 e de 91 a 180 dias vieram "
             "aproximadas e precisam ser conferidas.", "Sugestões",
             texto_valor=("Até 30 dias: 6,8% das vendas negativas, margem 29,6%. 31 a 90: 18% a 20%. "
                          "91 a 180: 24%. 181 a 365: 31,5%, margem -3,3%. Acima de 365: margem volta a "
                          "3,0% (lotes antigos e baratos). Base: 970 vendas, mai-out/2026.")),
    Premissa("sugestao_lote", "Qual lote é sugerido primeiro",
             "FIFO com filtros simples.", "Sugestões e Demandas",
             texto_valor=("O lote mais antigo da bobina que tenha saldo útil e largura igual ou maior que a "
                          "da bobina. O FIFO não considera preço de entrada nem cliente de preço fixo.")),
    Premissa("otimizacao", "Como a combinação de pedidos é escolhida",
             "Critério do cutting stock.", "Demandas",
             texto_valor=("Escolhe o conjunto de pedidos que usa mais largura da bobina (menos sobra). "
                          "Empate: menos faixas e prazo mais curto. Cada pedido entra uma vez, numa só "
                          "passada; a carteira real ainda não foi testada.")),
]
POR_ID = {p.id: p for p in CATALOGO}


class Parametros:
    """Valores em uso. Começam no padrão e são trocados pela tela Premissas."""

    def __init__(self):
        self.valores = {p.id: p.padrao for p in CATALOGO if p.numerica}

    def definir(self, id_premissa: str, valor: float) -> None:
        if id_premissa in self.valores:
            self.valores[id_premissa] = valor

    def restaurar(self) -> None:
        self.__init__()


PARAMETROS = Parametros()


def limite_aviso_dias() -> int:
    return int(PARAMETROS.valores["limite_aviso_dias"])


def saldo_minimo_kg() -> float:
    return float(PARAMETROS.valores["saldo_util_min_kg"])


def refilo_minimo_mm() -> float:
    return float(PARAMETROS.valores["refilo_min_mm"])


def excesso_max_pct() -> float:
    return float(PARAMETROS.valores["excesso_max_pct"])


def estado_inicial() -> dict:
    """Estado de cada premissa antes de qualquer confirmação."""
    return {p.id: {"valor": p.padrao, "situacao": PENDENTE, "comentario": "", "por": "", "em": ""}
            for p in CATALOGO}


def pendentes(estados: dict, ids: list[str] | None = None) -> list[Premissa]:
    """Premissas ainda não confirmadas (as contestadas também contam como pendentes de decisão)."""
    alvo = ids or [p.id for p in CATALOGO]
    return [POR_ID[i] for i in alvo if estados.get(i, {}).get("situacao", PENDENTE) != CONFIRMADA]


def descrever_valor(premissa: Premissa, valor) -> str:
    if not premissa.numerica:
        return ""
    if premissa.id == "excesso_max_pct" and not valor:
        return "sem limite"
    texto = f"{valor:g}" if premissa.casas == 0 else f"{valor:.{premissa.casas}f}".replace(".", ",")
    return f"{texto} {premissa.unidade}"
