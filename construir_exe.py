"""Gera o .exe com PyInstaller em dist/Planos de Corte/ (pasta com o programa).

Uso: .venv/Scripts/python construir_exe.py
Depois, copiar a pasta `dados` (CSVs, icone_mg.png) para dentro de dist/Planos de Corte/, ao lado do .exe.
Nunca publicar o .exe no GitHub: ele roda com dados da empresa.
"""

import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).parent
NOME = "Planos de Corte"


def main() -> int:
    for pasta in ("build", f"dist/{NOME}"):
        shutil.rmtree(RAIZ / pasta, ignore_errors=True)
    icone = RAIZ / "dados" / "icone_mg.ico"
    comando = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", NOME,
        "--paths", "src",
        "--add-data", f"src/planos/interface/icones{';' if sys.platform == 'win32' else ':'}planos/interface/icones",
        "--exclude-module", "tkinter", "--exclude-module", "matplotlib",
    ]
    if icone.exists():
        comando += ["--icon", str(icone)]
    comando.append("src/planos/__main__.py")
    return subprocess.call(comando, cwd=RAIZ)


if __name__ == "__main__":
    raise SystemExit(main())
