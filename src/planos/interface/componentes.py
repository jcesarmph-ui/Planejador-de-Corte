"""Peças de interface reaproveitadas em várias telas."""

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QAbstractSpinBox, QComboBox, QLabel

from planos.regras.premissas import PARAMETROS, descrever_valor, pendentes


class FiltroRodaDoMouse(QObject):
    """A roda do mouse só rola a tela: nunca muda lista de opções nem número."""

    def eventFilter(self, objeto, evento):
        if evento.type() == QEvent.Wheel and isinstance(objeto, (QComboBox, QAbstractSpinBox)):
            evento.ignore()
            return True
        return False


class AvisoPremissas(QLabel):
    """Faixa amarela: esta tela usa valores que ainda não foram confirmados (some quando confirmarem)."""

    def __init__(self, ids: list[str]):
        super().__init__()
        self._ids = ids
        self.setObjectName("kpi_aviso")
        self.setWordWrap(True)
        self.setVisible(False)

    def atualizar(self, estados: dict) -> None:
        falta = pendentes(estados, self._ids)
        if not falta:
            self.setVisible(False)
            return
        nomes = []
        for pr in falta:
            valor = descrever_valor(pr, PARAMETROS.valores.get(pr.id))
            nomes.append(f"{pr.titulo}" + (f" ({valor})" if valor else ""))
        self.setText("⚠ Valores ainda não confirmados pelo comercial/PCP: " + "; ".join(nomes)
                     + ". Veja e responda na tela Premissas.")
        self.setVisible(True)
