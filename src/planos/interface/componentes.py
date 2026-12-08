"""Peças de interface reaproveitadas em várias telas."""

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QAbstractSpinBox, QComboBox


class FiltroRodaDoMouse(QObject):
    """A roda do mouse só rola a tela: nunca muda lista de opções nem número."""

    def eventFilter(self, objeto, evento):
        if evento.type() == QEvent.Wheel and isinstance(objeto, (QComboBox, QAbstractSpinBox)):
            evento.ignore()
            return True
        return False
