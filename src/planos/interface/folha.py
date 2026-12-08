"""Grava a folha do plano em PDF (A4)."""

from pathlib import Path

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

from planos.regras.folha import folha_html


def gerar_pdf(plano: dict, caminho: Path) -> Path:
    escritor = QPdfWriter(str(caminho))
    escritor.setResolution(96)  # com a resolução padrão (1200 dpi) as larguras em px ficam minúsculas
    escritor.setPageSize(QPageSize(QPageSize.A4))
    escritor.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Millimeter)
    escritor.setTitle(f"Plano de corte {plano['lote']}")
    doc = QTextDocument()
    doc.setHtml(folha_html(plano))
    doc.print_(escritor)
    return caminho
