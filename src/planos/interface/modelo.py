"""Modelo da tabela de estoque para o QTableView."""

import pandas as pd
from PySide6.QtCore import QAbstractTableModel, Qt
from PySide6.QtGui import QBrush, QColor

from planos.regras.estoque import esta_parado

COLUNAS = [
    ("lote", "Lote"), ("codigo", "Código"), ("tipo", "Tipo"),
    ("espessura_mm", "Espessura (mm)"), ("largura_mm", "Largura (mm)"),
    ("saldo_kg", "Saldo (kg)"), ("data", "Data"), ("dias_estoque", "Dias em estoque"),
    ("local", "Local"), ("fornecedor", "Fornecedor"),
]
NUMERICAS = {"espessura_mm", "largura_mm", "saldo_kg", "dias_estoque"}


def _br(valor: float, casas: int) -> str:
    """Formata no padrão brasileiro: ponto no milhar, vírgula nos decimais."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


class ModeloEstoque(QAbstractTableModel):
    def __init__(self, tabela: pd.DataFrame | None = None):
        super().__init__()
        self._tabela = tabela if tabela is not None else pd.DataFrame(columns=[c for c, _ in COLUNAS])

    def definir(self, tabela: pd.DataFrame) -> None:
        self.beginResetModel()
        self._tabela = tabela.reset_index(drop=True)
        self.endResetModel()

    def rowCount(self, parent=None) -> int:
        return len(self._tabela)

    def columnCount(self, parent=None) -> int:
        return len(COLUNAS)

    def headerData(self, secao, orientacao, papel=Qt.DisplayRole):
        if orientacao == Qt.Horizontal and papel == Qt.DisplayRole:
            return COLUNAS[secao][1]
        return None

    def data(self, indice, papel=Qt.DisplayRole):
        if not indice.isValid():
            return None
        campo = COLUNAS[indice.column()][0]
        valor = self._tabela.iloc[indice.row()][campo]
        if papel == Qt.DisplayRole:
            if pd.isna(valor):
                return ""
            if campo == "data":
                return valor.strftime("%d/%m/%Y")
            if campo == "saldo_kg":
                return _br(valor, 1)
            if campo in ("espessura_mm", "largura_mm"):
                return _br(valor, 2)
            if campo == "dias_estoque":
                return _br(int(valor), 0)
            return str(valor)
        if papel == Qt.TextAlignmentRole and campo in NUMERICAS:
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if papel == Qt.BackgroundRole and campo == "dias_estoque" and esta_parado(valor):
            return QBrush(QColor("#ffd54f"))  # aviso amarelo
        if papel == Qt.ForegroundRole and campo == "dias_estoque" and esta_parado(valor):
            return QBrush(QColor("#000000"))
        if papel == Qt.ToolTipRole and campo == "dias_estoque" and esta_parado(valor):
            return "Parado há mais de 180 dias: priorizar no corte (FIFO)."
        return None
