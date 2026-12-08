"""Visual 'Floresta e Creme': fundo creme, barra lateral verde-floresta, Segoe UI."""

import tempfile
from pathlib import Path

CORES = {
    "fundo": "#f2efe4",
    "cartao": "#fffdf6",
    "borda": "#ddd8c4",
    "cab_tabela": "#e8e3cf",
    "floresta": "#1f3d2f",
    "acento": "#9ccfb0",
    "texto": "#1c2a22",
    "dica": "#6b7280",
    "vermelho": "#c62828",
    "vermelho_hover": "#e53935",
    "erro": "#c62828",
    "aviso": "#ffd54f",
    "certo": "#43a047",
}

_ICONES = Path(__file__).parent / "icones"


def _seta(cor: str) -> str:
    """Grava uma cópia da seta Material na cor do título e devolve o caminho (para o QSS)."""
    svg = (_ICONES / "expand_more.svg").read_text(encoding="utf-8")
    svg = svg.replace("<path", f'<path fill="{cor}"')
    destino = Path(tempfile.gettempdir()) / "planos_expand_more.svg"
    destino.write_text(svg, encoding="utf-8")
    return destino.as_posix()


def folha_de_estilo() -> str:
    c = CORES
    seta = _seta(c["floresta"])
    return f"""
* {{ font-family: "Segoe UI"; font-size: 13pt; color: {c['texto']}; }}
QMainWindow, QWidget#central {{ background: {c['fundo']}; }}
QWidget#barra {{ background: {c['floresta']}; }}
QPushButton#navegacao {{
    background: transparent; color: #e6efe9; border: none; border-radius: 8px;
    padding: 10px 6px; font-size: 10pt;
}}
QPushButton#navegacao:hover {{ background: #2d5441; }}
QPushButton#navegacao:checked {{ background: {c['acento']}; color: {c['floresta']}; font-weight: bold; }}
QPushButton#navegacao:disabled {{ color: #7f9a8b; }}
QLabel#titulo {{ font-size: 22pt; font-weight: bold; letter-spacing: 2px; }}
QLabel#versao {{ color: {c['dica']}; font-size: 11pt; }}
QFrame#cartao {{ background: {c['cartao']}; border: 1px solid {c['borda']}; border-radius: 10px; }}
QLabel#kpi_valor {{ font-size: 22pt; font-weight: bold; }}
QLabel#kpi_rotulo {{ color: {c['dica']}; font-size: 10pt; }}
QLabel#kpi_aviso {{ background: {c['aviso']}; color: #000000; border-radius: 6px; padding: 2px 8px; }}
QLabel#erro {{ color: {c['erro']}; font-weight: bold; }}
QLabel#dica {{ color: {c['dica']}; font-style: italic; }}
QLineEdit, QComboBox {{
    background: {c['cartao']}; border: 1px solid {c['borda']}; border-radius: 6px; padding: 6px 10px;
}}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {c['floresta']}; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox::down-arrow {{ image: url({seta}); width: 18px; height: 18px; }}
QComboBox QAbstractItemView {{
    background: {c['cartao']}; border: 1px solid {c['borda']};
    selection-background-color: {c['acento']}; selection-color: {c['floresta']};
}}
QPushButton#principal {{
    background: {c['vermelho']}; color: #ffffff; border: none; border-radius: 8px;
    padding: 8px 22px; font-weight: bold;
}}
QPushButton#principal:hover {{ background: {c['vermelho_hover']}; }}
QPushButton#secundario {{
    background: {c['cartao']}; border: 1px solid {c['floresta']}; border-radius: 8px; padding: 8px 18px;
}}
QPushButton#secundario:hover {{ background: {c['cab_tabela']}; }}
QTableView {{
    background: {c['cartao']}; alternate-background-color: #f7f3e6; gridline-color: {c['borda']};
    border: 1px solid {c['borda']}; border-radius: 8px;
    selection-background-color: {c['acento']}; selection-color: {c['floresta']};
}}
QHeaderView::section {{
    background: {c['cab_tabela']}; border: none; border-bottom: 1px solid {c['borda']};
    padding: 8px; font-weight: bold;
}}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}
QPushButton#alerta {{ background: {c['aviso']}; color: #000000; border: none; border-radius: 8px; padding: 6px 14px; font-weight: bold; }}
QPushButton#alerta:hover {{ background: #ffe082; }}
QFrame#sugestao {{ background: {c['floresta']}; border-radius: 10px; }}
QLabel#sug_lote {{ color: #ffffff; font-size: 26pt; font-weight: bold; }}
QLabel#sug_rotulo {{ color: {c['acento']}; font-size: 10pt; }}
QLabel#sug_destaque {{ color: {c['acento']}; font-weight: bold; margin-top: 8px; }}
QLabel#sug_texto {{ color: #f2efe4; }}
QToolTip {{ background: {c['cartao']}; color: {c['texto']}; border: 1px solid {c['floresta']}; }}
"""
