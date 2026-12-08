"""Ponto de entrada: python -m planos."""

import os
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from planos.interface.estilo import folha_de_estilo
from planos.interface.janela import JanelaPrincipal


def pasta_de_dados() -> Path:
    """Pasta `dados`: variável PLANOS_DADOS; no .exe, ao lado dele; no código-fonte, na pasta atual."""
    if "PLANOS_DADOS" in os.environ:
        return Path(os.environ["PLANOS_DADOS"])
    base = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path.cwd()
    return base / "dados"


def main() -> int:
    if sys.platform == "win32":  # a barra de tarefas não mostra o ícone do Python
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("mg.planos.corte")
    app = QApplication(sys.argv)
    app.setStyleSheet(folha_de_estilo())
    csv = pasta_de_dados() / "estoque_limpo.csv"
    pasta = pasta_de_dados()
    janela = JanelaPrincipal(csv if csv.exists() else None, pasta)
    icone = pasta / "icone_mg.png"  # logo da empresa fica na pasta de dados, fora do Git
    if icone.exists():
        app.setWindowIcon(QIcon(str(icone)))
    janela.showMaximized()
    if "--autoteste" in sys.argv:  # abre, carrega os dados e fecha sozinho (conferência do .exe)
        QTimer.singleShot(2000, app.quit)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
