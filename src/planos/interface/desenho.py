"""Desenho das faixas de uma preparação, na proporção da largura da bobina mãe."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from planos.regras.plano import ResultadoPreparacao

VERDES = ["#1f3d2f", "#2f6b4f"]
COR_SOBRA = "#9ccfb0"
COR_REFILO = "#bdb8a4"


class DesenhoFaixas(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(64)
        self._resultado: ResultadoPreparacao | None = None
        self._largura_mae = 0.0

    def definir(self, largura_mae: float, resultado: ResultadoPreparacao | None) -> None:
        self._largura_mae = largura_mae
        self._resultado = resultado
        self.update()

    def paintEvent(self, evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        moldura = QRectF(1, 4, self.width() - 2, self.height() - 8)
        p.setPen(QPen(QColor("#ddd8c4")))
        p.setBrush(QBrush(QColor("#fffdf6")))
        p.drawRoundedRect(moldura, 4, 4)
        r = self._resultado
        if not r or self._largura_mae <= 0:
            return
        escala = moldura.width() / max(self._largura_mae, r.usado_mm)
        x = moldura.left()
        p.setFont(self.font())
        for i, fc in enumerate(r.faixas):
            largura = fc.faixa.largura_mm * escala
            cor = COR_SOBRA if fc.faixa.sobra else VERDES[i % 2]
            caixa = QRectF(x, moldura.top(), largura, moldura.height())
            p.setPen(QPen(QColor("#fffdf6")))
            p.setBrush(QBrush(QColor(cor)))
            p.drawRect(caixa)
            p.setPen(QColor("#1f3d2f" if fc.faixa.sobra else "#ffffff"))
            texto = f"{fc.faixa.largura_mm:g}"
            if p.fontMetrics().horizontalAdvance(texto) < largura - 4:
                p.drawText(caixa, Qt.AlignCenter, texto)
            x += largura
        if r.refilo_mm > 0:
            caixa = QRectF(x, moldura.top(), r.refilo_mm * escala, moldura.height())
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(QColor(COR_REFILO), Qt.BDiagPattern))
            p.drawRect(caixa)
        p.end()
