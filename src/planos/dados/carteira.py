"""Leitura da carteira de pedidos em aberto (CSV ou Excel exportado pelo diretor comercial/ERP)."""

from pathlib import Path

import pandas as pd

SINONIMOS = {
    "nno": ["nno", "n.nº", "n.no", "n.no.", "nº mg", "item", "codigo", "código", "cod_ref"],
    "kg": ["kg", "quantidade", "quantidade_kg", "qtd", "qtd_kg", "peso", "peso_kg", "saldo"],
    "prazo": ["prazo", "entrega", "data_entrega", "dt_entrega", "data"],
    "cliente": ["cliente", "nome_cliente", "razao_social"],
}


class CarteiraInvalida(Exception):
    """O arquivo da carteira não existe ou faltam colunas."""


def carregar_carteira(caminho: Path) -> pd.DataFrame:
    try:
        if caminho.suffix.lower() in (".xlsx", ".xls"):
            bruto = pd.read_excel(caminho, dtype=str)
        else:
            bruto = pd.read_csv(caminho, dtype=str, sep=None, engine="python", encoding="utf-8-sig")
    except FileNotFoundError as erro:
        raise CarteiraInvalida(f"Arquivo não encontrado: {caminho}") from erro
    nomes = {str(c).strip().lower(): c for c in bruto.columns}
    saida = pd.DataFrame()
    for campo, opcoes in SINONIMOS.items():
        achada = next((nomes[o] for o in opcoes if o in nomes), None)
        if achada is None and campo in ("nno", "kg"):
            raise CarteiraInvalida(f"Coluna obrigatória ausente: {campo} (aceitos: {', '.join(opcoes)})")
        saida[campo] = bruto[achada] if achada is not None else None
    saida["kg"] = pd.to_numeric(saida["kg"].astype(str).str.replace(".", "", regex=False)
                                .str.replace(",", ".", regex=False), errors="coerce")
    saida["prazo"] = pd.to_datetime(saida["prazo"], errors="coerce", dayfirst=True)
    return saida.dropna(subset=["nno", "kg"]).reset_index(drop=True)
