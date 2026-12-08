"""Item novo e receita de corte: validação e conversão da receita em preparações do plano."""

from planos.regras.plano import Faixa, Preparacao, calcular_preparacao

TIPOS = ["Rolo", "Chapa", "Tira", "Blank", "Trapézio", "Rolo para refilar"]


def receita_vazia() -> dict:
    return {
        "instrucoes": {"corte_direto": False, "sem_refilo": False, "tol_largura_mm": 0.2,
                       "passadas_fixas": False},
        "preparacoes": [],
    }


def validar_item(item: dict, nnos_existentes: set[str], largura_mae: float | None,
                 e_novo: bool = True) -> list[str]:
    """Lista de erros que impedem salvar (vazia = pode salvar)."""
    erros = []
    nno = item.get("nno", "").strip()
    if not nno:
        erros.append("Informe o N.Nº (nosso número).")
    elif e_novo and nno.lower() in {n.lower() for n in nnos_existentes}:
        erros.append(f"O N.Nº {nno} já existe.")
    for campo, rotulo in (("cliente", "o cliente"), ("material", "o material"), ("mae", "a bobina mãe")):
        if not item.get(campo, "").strip():
            erros.append(f"Informe {rotulo}.")
    if item.get("espessura_mm", 0) <= 0:
        erros.append("Informe a espessura.")
    receita = item.get("receita", {})
    preps = receita.get("preparacoes", [])
    if not preps:
        erros.append("Cadastre ao menos uma preparação na receita.")
    for i, prep in enumerate(preps, 1):
        if not prep["faixas"]:
            erros.append(f"A preparação {i} não tem faixas.")
        elif largura_mae:
            usado = sum(f["largura_mm"] for f in prep["faixas"])
            if usado > largura_mae + 1e-9:
                erros.append(f"Preparação {i}: faixas somam {usado:g} mm, mais que a mãe ({largura_mae:g} mm).")
        if any(f["largura_mm"] <= 0 for f in prep["faixas"]):
            erros.append(f"Preparação {i}: toda faixa precisa de largura.")
    return erros


def aplicar_receita(item: dict, saldo_kg: float) -> list[Preparacao]:
    """Preparações do plano a partir da receita. Peso 0/None = o saldo que sobrar do lote."""
    preps: list[Preparacao] = []
    restante = saldo_kg
    for p in item["receita"]["preparacoes"]:
        peso = p.get("peso_kg") or 0.0
        if peso <= 0:
            peso = max(restante, 0.0)
        restante -= peso
        faixas = [Faixa(f["largura_mm"], f.get("kg_max_rolo") or None, f.get("item") or item["nno"],
                        bool(f.get("sobra"))) for f in p["faixas"]]
        preps.append(Preparacao(peso, faixas))
    return preps


def resumo_receita(item: dict, largura_mae: float) -> list[str]:
    """Uma linha por preparação, para conferir a receita (refilo com um peso de referência)."""
    linhas = []
    for i, p in enumerate(item["receita"]["preparacoes"], 1):
        faixas = [Faixa(f["largura_mm"], f.get("kg_max_rolo") or None) for f in p["faixas"]]
        r = calcular_preparacao(largura_mae, Preparacao(p.get("peso_kg") or 1000, faixas))
        linhas.append(f"Preparação {i}: {len(faixas)} faixas · refilo {r.refilo_mm:.1f} mm")
    return linhas
