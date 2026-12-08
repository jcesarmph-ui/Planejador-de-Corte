"""Ponto de entrada: python -m planos."""

import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from planos.interface.estilo import folha_de_estilo
from planos.interface.janela import JanelaPrincipal


def pasta_de_dados() -> Path:
    """Pasta `dados` (variável PLANOS_DADOS ou ao lado do programa)."""
    return Path(os.environ.get("PLANOS_DADOS", Path.cwd() / "dados"))


def main() -> int:
    if sys.platform == "win32":  # a barra de tarefas não mostra o ícone do Python
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("mg.planos.corte")
    app = QApplication(sys.argv)
    app.setStyleSheet(folha_de_estilo())
    csv = pasta_de_dados() / "estoque_limpo.csv"
    pasta = pasta_de_dados()
    janela = JanelaPrincipal(csv if csv.exists() else None, pasta)
    janela.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
