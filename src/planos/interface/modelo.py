"""Modelos de tabela (QTableView) a partir de DataFrames."""

import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from planos.regras.estoque import esta_parado
from planos.regras.premissas import limite_aviso_dias

AMARELO = QColor("#ffd54f")  # aviso
VERDE = QColor("#c8e6c9")


def _br(valor: float, casas: int) -> str:
    """Formata no padrão brasileiro: ponto no milhar, vírgula nos decimais."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar(campo: str, valor, formatos: dict) -> str:
    """Texto de uma célula. `formatos`: campo -> 'data' | 'sim_nao' | número de casas decimais."""
    if valor is None or (not isinstance(valor, bool) and pd.isna(valor)):
        return ""
    formato = formatos.get(campo)
    if formato == "data":
        return valor.strftime("%d/%m/%Y")
    if formato == "data_hora":
        return valor.strftime("%d/%m/%Y %H:%M")
    if formato == "sim_nao":
        return "Sim" if valor else "Não"
    if isinstance(formato, int):
        return _br(float(valor), formato)
    return str(valor)


class ModeloTabela(QAbstractTableModel):
    """Tabela genérica. `colunas`: lista de (campo, título); `formatos` e `numericas` por campo."""

    def __init__(self, colunas, formatos=None, tabela: pd.DataFrame | None = None):
        super().__init__()
        self._colunas = colunas
        self._formatos = formatos or {}
        self._tabela = tabela if tabela is not None else pd.DataFrame(columns=[c for c, _ in colunas])

    def definir(self, tabela: pd.DataFrame) -> None:
        self.beginResetModel()
        self._tabela = tabela.reset_index(drop=True)
        self.endResetModel()

    def valor(self, linha: int, campo: str):
        return self._tabela.iloc[linha][campo]

    def rowCount(self, parent=None) -> int:
        return len(self._tabela)

    def columnCount(self, parent=None) -> int:
        return len(self._colunas)

    def headerData(self, secao, orientacao, papel=Qt.DisplayRole):
        if orientacao == Qt.Horizontal and papel == Qt.DisplayRole:
            return self._colunas[secao][1]
        return None

    def destaque(self, campo: str, valor, linha: int):
        """Sobrescrever: devolve (fundo, texto, dica) ou None."""
        return

    def data(self, indice: QModelIndex, papel=Qt.DisplayRole):
        if not indice.isValid():
            return None
        campo = self._colunas[indice.column()][0]
        valor = self._tabela.iloc[indice.row()][campo]
        if papel == Qt.DisplayRole:
            return formatar(campo, valor, self._formatos)
        if papel == Qt.TextAlignmentRole:
            numerico = isinstance(self._formatos.get(campo), int) and not isinstance(
                self._formatos.get(campo), bool)
            if numerico or self._formatos.get(campo) in ("data", "data_hora"):
                return int(Qt.AlignRight | Qt.AlignVCenter)
            return None
        marca = self.destaque(campo, valor, indice.row())
        if marca:
            fundo, texto, dica = marca
            if papel == Qt.BackgroundRole:
                return QBrush(fundo)
            if papel == Qt.ForegroundRole:
                return QBrush(texto)
            if papel == Qt.ToolTipRole:
                return dica
        return None


COLUNAS_ESTOQUE = [
    ("lote", "Lote"), ("codigo", "Código"), ("tipo", "Tipo"),
    ("espessura_mm", "Espessura (mm)"), ("largura_mm", "Largura (mm)"),
    ("saldo_kg", "Saldo (kg)"), ("data", "Data"), ("dias_estoque", "Dias em estoque"),
    ("local", "Local"), ("fornecedor", "Fornecedor"),
]
FORMATOS_ESTOQUE = {"espessura_mm": 2, "largura_mm": 2, "saldo_kg": 1, "data": "data", "dias_estoque": 0}


class ModeloEstoque(ModeloTabela):
    def __init__(self, tabela: pd.DataFrame | None = None, colunas=None):
        super().__init__(colunas or COLUNAS_ESTOQUE, FORMATOS_ESTOQUE, tabela)

    def destaque(self, campo, valor, linha):
        if campo == "dias_estoque" and esta_parado(valor):
            return (AMARELO, QColor("#000000"), f"Parado há mais de {limite_aviso_dias()} dias: priorizar no corte (FIFO).")
        return None


COLUNAS_ITENS = [
    ("cabe", "Cabe?"), ("nno", "N.Nº"), ("cliente", "Cliente"), ("tipo", "Tipo"),
    ("espessura_mm", "Esp. (mm)"), ("largura_mm", "Larg. (mm)"), ("larg_min", "Mín."),
    ("larg_max", "Máx."), ("material", "Material"), ("peso_max_rolo_kg", "Rolo máx. (kg)"),
    ("motivo", "Motivo"),
]
FORMATOS_ITENS = {"cabe": "sim_nao", "espessura_mm": 2, "largura_mm": 2, "larg_min": 2,
                  "larg_max": 2, "peso_max_rolo_kg": 0}


class ModeloItens(ModeloTabela):
    def __init__(self):
        super().__init__(COLUNAS_ITENS, FORMATOS_ITENS)

    def destaque(self, campo, valor, linha):
        if campo == "cabe":
            if valor:
                return (VERDE, QColor("#1b5e20"), "Largura do item menor ou igual à da bobina e espessura da bobina dentro da faixa do item.")
            return (AMARELO, QColor("#000000"), "Não sai desta bobina: veja o motivo na última coluna.")
        return None


COLUNAS_MAES = [("mae", "Bobina"), ("descricao", "Descrição"), ("lotes", "Lotes"), ("saldo_t", "Saldo (t)"),
                ("itens", "Itens")]
FORMATOS_MAES = {"lotes": 0, "saldo_t": 1, "itens": 0}


class ModeloMaes(ModeloTabela):
    def __init__(self):
        super().__init__(COLUNAS_MAES, FORMATOS_MAES)
