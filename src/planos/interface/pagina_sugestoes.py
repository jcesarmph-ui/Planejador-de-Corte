"""Tela 'Sugestões': qual lote da mãe cortar primeiro (FIFO) e o porquê, com dados."""

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from planos.interface.componentes import AvisoPremissas, FiltroRodaDoMouse
from planos.interface.modelo import ModeloEstoque
from planos.regras.catalogo import lotes_da_mae, resumo_da_mae
from planos.regras.estoque import _simples
from planos.regras.premissas import limite_aviso_dias
from planos.regras.sugestao import CUIDADO, FONTE_ANALISE, sugerir_lote, tabela_de_lotes

COLUNAS = [
    ("lote", "Lote"), ("largura_mm", "Largura (mm)"), ("saldo_kg", "Saldo (kg)"),
    ("dias_estoque", "Dias em estoque"), ("faixa", "Faixa de risco"),
    ("historico", "Histórico de margem"), ("local", "Local"), ("leitura", "Leitura"),
]


def _br(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


class PaginaSugestoes(QWidget):
    usar_lote = Signal(str)  # pede para abrir o lote no plano de corte

    def __init__(self):
        super().__init__()
        self._maes = None
        self._estoque = None
        self._sugestao = None
        self._filtro = FiltroRodaDoMouse(self)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(10)

        self.aviso_premissas = AvisoPremissas(
            ["limite_aviso_dias", "saldo_util_min_kg", "faixas_risco", "sugestao_lote"])
        raiz.addWidget(self.aviso_premissas)
        escolha = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar bobina mãe por código ou descrição")
        self.busca.setClearButtonEnabled(True)
        self.combo = QComboBox()
        self.combo.installEventFilter(self._filtro)
        self.combo.setMinimumWidth(520)
        escolha.addWidget(self.busca, 1)
        escolha.addWidget(self.combo, 2)
        raiz.addLayout(escolha)

        heroi = QHBoxLayout()
        self.cartao = QFrame()
        self.cartao.setObjectName("sugestao")
        cx = QVBoxLayout(self.cartao)
        self.rotulo = QLabel("Próximo lote a cortar")
        self.rotulo.setObjectName("sug_rotulo")
        self.lote = QLabel("-")
        self.lote.setObjectName("sug_lote")
        self.sub = QLabel("")
        self.sub.setObjectName("sug_rotulo")
        self.porque_titulo = QLabel("Por que este lote?")
        self.porque_titulo.setObjectName("sug_destaque")
        self.porque = QLabel("")
        self.porque.setObjectName("sug_texto")
        self.porque.setWordWrap(True)
        self.fonte = QLabel("")
        self.fonte.setObjectName("sug_rotulo")
        self.usar = QPushButton("USAR ESTE LOTE NO PLANO")
        self.usar.setObjectName("principal")
        self.usar.setCursor(Qt.PointingHandCursor)
        for w in (self.rotulo, self.lote, self.sub, self.porque_titulo, self.porque, self.fonte):
            cx.addWidget(w)
        cx.addStretch()
        cx.addWidget(self.usar, alignment=Qt.AlignLeft)
        heroi.addWidget(self.cartao, 3)

        grade = QVBoxLayout()
        self.k_lotes = self._kpi("Lotes com saldo")
        self.k_parados = self._kpi("Parados há mais de 180 dias")
        self.k_recentes = self._kpi("Lotes recentes")
        self.k_saldo = self._kpi("Saldo total")
        linha1, linha2 = QHBoxLayout(), QHBoxLayout()
        linha1.addWidget(self.k_lotes[0])
        linha1.addWidget(self.k_parados[0])
        linha2.addWidget(self.k_recentes[0])
        linha2.addWidget(self.k_saldo[0])
        grade.addLayout(linha1)
        grade.addLayout(linha2)
        heroi.addLayout(grade, 2)
        raiz.addLayout(heroi)

        self.modelo = ModeloEstoque(colunas=COLUNAS)
        self.tabela = QTableView()
        self.tabela.setModel(self.modelo)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionBehavior(QTableView.SelectRows)
        self.tabela.setEditTriggers(QTableView.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabela.horizontalHeader().setStretchLastSection(True)
        raiz.addWidget(self.tabela, 1)
        nota = QLabel(f"Ordem FIFO: do lote mais antigo para o mais novo. {CUIDADO}")
        nota.setObjectName("dica")
        nota.setWordWrap(True)
        raiz.addWidget(nota)

        self.busca.textChanged.connect(self._preencher_combo)
        self.combo.currentIndexChanged.connect(self._mostrar)
        self.usar.clicked.connect(self._usar)

    def _kpi(self, rotulo: str):
        cartao = QFrame()
        cartao.setObjectName("cartao")
        v, d = QLabel("-"), QLabel("")
        v.setObjectName("kpi_valor")
        d.setObjectName("kpi_rotulo")
        r = QLabel(rotulo)
        r.setObjectName("kpi_rotulo")
        cartao.rotulo = r
        cx = QVBoxLayout(cartao)
        for w in (r, v, d):
            cx.addWidget(w)
        cx.addStretch()
        return cartao, v, d

    def definir(self, maes: pd.DataFrame | None, estoque: pd.DataFrame | None) -> None:
        if maes is not None:
            self._maes = maes
        if estoque is not None:
            self._estoque = estoque
        self._preencher_combo()

    def _opcoes(self) -> pd.DataFrame:
        if self._maes is None or self._estoque is None:
            return pd.DataFrame(columns=["mae", "descricao", "saldo_t"])
        est = self._estoque[self._estoque["tipo"] == "bobina mãe"].groupby("codigo")["saldo_kg"].sum()
        o = self._maes[["mae", "descricao"]].copy()
        o["saldo_t"] = o["mae"].map(est / 1000)
        return o.dropna(subset=["saldo_t"]).sort_values("saldo_t", ascending=False)

    def _preencher_combo(self) -> None:
        o = self._opcoes()
        termo = _simples(self.busca.text()).strip()
        if termo and not o.empty:
            o = o[(o["mae"] + " " + o["descricao"]).map(_simples).str.contains(termo, regex=False)]
        atual = self.combo.currentData()
        self.combo.blockSignals(True)
        self.combo.clear()
        for _, m in o.iterrows():
            self.combo.addItem(f"{m['mae']} · {m['descricao']} · {_br(m['saldo_t'])} t", m["mae"])
        i = self.combo.findData(atual)
        self.combo.setCurrentIndex(i if i >= 0 else (0 if self.combo.count() else -1))
        self.combo.blockSignals(False)
        self._mostrar()

    def _mostrar(self) -> None:
        self.k_parados[0].rotulo.setText(f"Parados há mais de {limite_aviso_dias()} dias")
        codigo = self.combo.currentData()
        if codigo is None or self._estoque is None:
            self._sugestao = None
            self.lote.setText("-")
            self.sub.setText("")
            self.porque.setText("Escolha uma bobina mãe que tenha estoque.")
            self.fonte.setText("")
            self.modelo.definir(pd.DataFrame(columns=[c for c, _ in COLUNAS]))
            self.usar.setEnabled(False)
            return
        lotes = lotes_da_mae(codigo, self._estoque)
        lotes = lotes[lotes["tipo"] == "bobina mãe"]
        largura = self._maes.loc[self._maes["mae"] == codigo, "largura_mm"].iloc[0]
        largura = None if pd.isna(largura) else float(largura)
        self._sugestao = s = sugerir_lote(lotes, largura)
        self.modelo.definir(tabela_de_lotes(lotes, largura, s.lote["lote"] if s else None))
        r = resumo_da_mae(lotes)
        self.k_lotes[1].setText(str(r["lotes"]))
        self.k_parados[1].setText(f"{r['parados_lotes']} lotes")
        self.k_parados[2].setText(f"{_br(r['parados_t'])} t")
        self.k_saldo[1].setText(f"{_br(r['saldo_t'], 0)} t")
        self.k_saldo[2].setText("Saldo (R)")
        if s is None:
            self.lote.setText("Sem lote útil")
            self.sub.setText("Todos os lotes têm saldo residual ou largura menor que a da mãe.")
            self.porque.setText("")
            self.fonte.setText("")
            self.k_recentes[1].setText("0 lotes")
            self.usar.setEnabled(False)
            return
        l = s.lote
        self.lote.setText(f"Lote {l['lote']}")
        self.sub.setText(f"{_br(l['largura_mm'], 0)} mm × {_br(l['espessura_mm'], 2)} mm · "
                         f"{_br(l['saldo_kg'], 0)} kg · local {l['local'] or '-'}")
        self.porque.setText("\n".join(f"• {m}" for m in s.motivos))
        self.fonte.setText(FONTE_ANALISE)
        self.k_recentes[1].setText(f"{s.recentes_lotes} lotes")
        self.k_recentes[2].setText(f"{_br(s.recentes_t)} t")
        self.usar.setEnabled(True)

    def _usar(self) -> None:
        if self._sugestao is not None:
            self.usar_lote.emit(self._sugestao.lote["lote"])
