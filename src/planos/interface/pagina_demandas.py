"""Tela 'Demandas': carteira de pedidos em aberto + melhor combinação de itens para a bobina mãe."""

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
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

from planos.dados.carteira import CarteiraInvalida, carregar_carteira
from planos.interface.componentes import AvisoPremissas, FiltroRodaDoMouse
from planos.interface.modelo import AMARELO, VERDE, ModeloTabela
from planos.interface.pagina_plano import _br, _spin
from planos.regras.aproveitamento import (
    melhor_combinacao,
    pedidos_da_carteira,
)
from planos.regras.catalogo import itens_da_mae
from planos.regras.estoque import _simples
from planos.regras.premissas import excesso_max_pct, refilo_minimo_mm
from planos.regras.sugestao import sugerir_lote

COLUNAS = [
    ("entra", "Entra?"), ("nno", "N.Nº"), ("cliente", "Cliente"), ("largura_mm", "Largura (mm)"),
    ("kg", "Pedido (kg)"), ("prazo", "Prazo"), ("kg_corte", "No corte (kg)"), ("situacao", "Situação"),
]
FORMATOS = {"entra": "sim_nao", "largura_mm": 1, "kg": 0, "prazo": "data", "kg_corte": 1}


class ModeloDemandas(ModeloTabela):
    def __init__(self):
        super().__init__(COLUNAS, FORMATOS)

    def destaque(self, campo, valor, linha):
        if campo == "entra":
            return (VERDE, QColor("#1b5e20"), "") if valor else (QColor("#e8e3cf"), QColor("#1c2a22"), "")
        if campo == "situacao" and valor == "Atende em parte":
            return AMARELO, QColor("#000000"), "O peso do lote nesta faixa é menor que o pedido."
        return None


class PaginaDemandas(QWidget):
    usar = Signal(str, list)  # lote, lista de (nno, largura, kg_max_rolo)

    def __init__(self, pasta: Path | None = None):
        super().__init__()
        self._pasta = pasta
        self._maes = self._filhas = self._estoque = None
        self._carteira: pd.DataFrame | None = None
        self._combinacao = None
        self._lote = None
        self._filtro = FiltroRodaDoMouse(self)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(10)

        self.aviso_premissas = AvisoPremissas(
            ["refilo_min_mm", "excesso_max_pct", "saldo_util_min_kg", "otimizacao", "cabe"])
        raiz.addWidget(self.aviso_premissas)
        topo = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar bobina mãe por código ou descrição")
        self.busca.setClearButtonEnabled(True)
        self.combo = QComboBox()
        self.combo.installEventFilter(self._filtro)
        self.combo.setMinimumWidth(460)
        self.botao_carteira = QPushButton("Abrir carteira")
        self.botao_carteira.setObjectName("secundario")
        self.botao_carteira.setCursor(Qt.PointingHandCursor)
        topo.addWidget(self.busca, 1)
        topo.addWidget(self.combo, 2)
        topo.addWidget(self.botao_carteira)
        raiz.addLayout(topo)

        parametros = QHBoxLayout()
        self.refilo = _spin(" mm", 100, 1, self._filtro)
        self.refilo.setValue(refilo_minimo_mm())
        self.refilo.setToolTip("Refilo mínimo da máquina (valor ilustrativo; a produção define o real).")
        self.facas = _spin("", 40, 0, self._filtro)
        self.facas.setSpecialValueText("sem limite")
        parametros.addWidget(QLabel("Refilo mínimo"))
        parametros.addWidget(self.refilo)
        parametros.addWidget(QLabel("Máx. de faixas"))
        parametros.addWidget(self.facas)
        self.excesso = _spin(" %", 1000, 0, self._filtro)
        self.excesso.setValue(excesso_max_pct())
        self.excesso.setSpecialValueText("sem limite")
        self.excesso.setToolTip("Quanto a faixa pode render a mais que o pedido (o resto vira estoque). "
                                "Valor ilustrativo: a regra real vem do comercial/PCP.")
        parametros.addWidget(QLabel("Excesso máx. sobre o pedido"))
        parametros.addWidget(self.excesso)
        parametros.addStretch()
        self.arquivo = QLabel("Nenhuma carteira aberta")
        self.arquivo.setObjectName("dica")
        parametros.addWidget(self.arquivo)
        raiz.addLayout(parametros)

        heroi = QHBoxLayout()
        self.cartao = QFrame()
        self.cartao.setObjectName("sugestao")
        cx = QVBoxLayout(self.cartao)
        self.rotulo = QLabel("Melhor combinação")
        self.rotulo.setObjectName("sug_rotulo")
        self.titulo = QLabel("-")
        self.titulo.setObjectName("sug_lote")
        self.sub = QLabel("")
        self.sub.setObjectName("sug_rotulo")
        self.porque_t = QLabel("Por que esta combinação?")
        self.porque_t.setObjectName("sug_destaque")
        self.porque = QLabel("Abra a carteira de pedidos em aberto para ver a sugestão.")
        self.porque.setObjectName("sug_texto")
        self.porque.setWordWrap(True)
        self.botao_usar = QPushButton("USAR ESTA COMBINAÇÃO")
        self.botao_usar.setObjectName("principal")
        self.botao_usar.setCursor(Qt.PointingHandCursor)
        self.botao_usar.setEnabled(False)
        for w in (self.rotulo, self.titulo, self.sub, self.porque_t, self.porque):
            cx.addWidget(w)
        cx.addStretch()
        cx.addWidget(self.botao_usar, alignment=Qt.AlignLeft)
        heroi.addWidget(self.cartao, 3)
        grade = QVBoxLayout()
        self.k = [self._kpi(r) for r in ("Pedidos compatíveis", "Atendidos neste corte", "Sobra de largura",
                                          "Aproveitamento")]
        l1, l2 = QHBoxLayout(), QHBoxLayout()
        l1.addWidget(self.k[0][0]); l1.addWidget(self.k[1][0])
        l2.addWidget(self.k[2][0]); l2.addWidget(self.k[3][0])
        grade.addLayout(l1)
        grade.addLayout(l2)
        heroi.addLayout(grade, 2)
        raiz.addLayout(heroi)

        self.modelo = ModeloDemandas()
        self.tabela = QTableView()
        self.tabela.setModel(self.modelo)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionBehavior(QTableView.SelectRows)
        self.tabela.setEditTriggers(QTableView.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabela.horizontalHeader().setStretchLastSection(True)
        raiz.addWidget(self.tabela, 1)
        self.aviso = QLabel("")
        self.aviso.setObjectName("dica")
        self.aviso.setWordWrap(True)
        raiz.addWidget(self.aviso)

        self.busca.textChanged.connect(self._preencher_combo)
        self.combo.currentIndexChanged.connect(self.calcular)
        self.refilo.valueChanged.connect(self.calcular)
        self.facas.valueChanged.connect(self.calcular)
        self.excesso.valueChanged.connect(self.calcular)
        self.botao_carteira.clicked.connect(self._escolher_arquivo)
        self.botao_usar.clicked.connect(self._emitir)

    def _kpi(self, rotulo: str):
        cartao = QFrame()
        cartao.setObjectName("cartao")
        v, d = QLabel("-"), QLabel("")
        v.setObjectName("kpi_valor")
        d.setObjectName("kpi_rotulo")
        r = QLabel(rotulo)
        r.setObjectName("kpi_rotulo")
        cx = QVBoxLayout(cartao)
        for w in (r, v, d):
            cx.addWidget(w)
        cx.addStretch()
        return cartao, v, d

    # ---- dados
    def definir(self, maes, filhas, estoque) -> None:
        if maes is not None:
            self._maes = maes
        if filhas is not None:
            self._filhas = filhas
        if estoque is not None:
            self._estoque = estoque
        self._preencher_combo()

    def carregar_carteira(self, caminho: Path) -> None:
        try:
            self._carteira = carregar_carteira(caminho)
        except (CarteiraInvalida, OSError, ValueError) as erro:
            self.aviso.setText(f"✖ {erro}")
            return
        self.arquivo.setText(f"{caminho.name} · {len(self._carteira)} pedidos")
        self.calcular()

    def _escolher_arquivo(self) -> None:
        arq, _ = QFileDialog.getOpenFileName(self, "Abrir carteira de pedidos", "",
                                             "Carteira (*.csv *.xlsx *.xls)")
        if arq:
            self.carregar_carteira(Path(arq))

    def _preencher_combo(self) -> None:
        if self._maes is None or self._estoque is None:
            return
        est = self._estoque[self._estoque["tipo"] == "bobina mãe"].groupby("codigo")["saldo_kg"].sum()
        o = self._maes[["mae", "descricao"]].copy()
        o["saldo_t"] = o["mae"].map(est / 1000)
        o = o.dropna(subset=["saldo_t"]).sort_values("saldo_t", ascending=False)
        termo = _simples(self.busca.text()).strip()
        if termo:
            o = o[(o["mae"] + " " + o["descricao"]).map(_simples).str.contains(termo, regex=False)]
        atual = self.combo.currentData()
        self.combo.blockSignals(True)
        self.combo.clear()
        for _, m in o.iterrows():
            self.combo.addItem(f"{m['mae']} · {m['descricao']} · {_br(m['saldo_t'])} t", m["mae"])
        i = self.combo.findData(atual)
        self.combo.setCurrentIndex(i if i >= 0 else (0 if self.combo.count() else -1))
        self.combo.blockSignals(False)
        self.calcular()

    # ---- cálculo
    def calcular(self) -> None:
        self._combinacao = self._lote = None
        self.botao_usar.setEnabled(False)
        codigo = self.combo.currentData()
        if self._carteira is None or codigo is None or self._filhas is None or self._estoque is None:
            return
        linha = self._maes[self._maes["mae"] == codigo].iloc[0]
        lotes = self._estoque[(self._estoque["codigo"] == codigo) & (self._estoque["tipo"] == "bobina mãe")]
        largura = None if pd.isna(linha["largura_mm"]) else float(linha["largura_mm"])
        sug = sugerir_lote(lotes, largura)
        if sug is None or largura is None:
            self.titulo.setText("Sem lote útil")
            self.porque.setText("Esta mãe não tem lote com saldo útil e largura cadastrada.")
            self.modelo.definir(pd.DataFrame(columns=[c for c, _ in COLUNAS]))
            return
        compativeis = itens_da_mae(codigo, self._maes, self._filhas)
        compativeis = compativeis[compativeis["cabe"]]
        pedidos, sem = pedidos_da_carteira(
            self._carteira[self._carteira["nno"].isin(compativeis["nno"])], self._filhas)
        fora = self._carteira[~self._carteira["nno"].isin(compativeis["nno"])]
        saldo = float(sug.lote["saldo_kg"])
        facas = int(self.facas.value()) or None
        excesso = self.excesso.value() / 100 if self.excesso.value() else None
        comb = melhor_combinacao(pedidos, largura, saldo, self.refilo.value(), facas, excesso_max=excesso)
        self._combinacao, self._lote = comb, sug.lote
        escolhidos = {p.nno for p in comb.escolhidos} if comb else set()
        linhas = []
        for p in pedidos:
            entra = p.nno in escolhidos
            kg_corte = comb.kg_por_pedido.get(p.nno) if comb and entra else None
            situacao = ("Atende" if kg_corte >= p.kg - 1e-9 else "Atende em parte") if entra \
                else "Fica para o próximo plano"
            linhas.append({"entra": entra, "nno": p.nno, "cliente": p.cliente, "largura_mm": p.largura_mm,
                           "kg": p.kg, "prazo": pd.Timestamp(p.prazo) if p.prazo else pd.NaT,
                           "kg_corte": kg_corte, "situacao": situacao})
        tabela = pd.DataFrame(linhas, columns=[c for c, _ in COLUNAS])
        self.modelo.definir(tabela.sort_values("entra", ascending=False, kind="stable"))
        self.k[0][1].setText(str(len(pedidos)))
        self.k[0][2].setText("compatíveis com a mãe")
        self.sub.setText(f"Mãe {codigo} · {_br(largura, 0)} mm · lote {sug.lote['lote']} (FIFO) · "
                         f"{_br(saldo, 0)} kg · {sug.lote['dias_estoque']} dias em estoque")
        notas = []
        if sem:
            notas.append(f"Sem cadastro/largura no catálogo: {', '.join(sorted(set(sem)))}.")
        if len(fora):
            notas.append(f"{len(fora)} pedido(s) da carteira não são desta mãe.")
        self.aviso.setText(" ".join(notas) + " Carteira de exemplo: a real vem do diretor comercial ou do ERP.")
        if comb is None:
            self.titulo.setText("Nenhum pedido cabe")
            self.porque.setText("Nenhum pedido compatível cabe respeitando o refilo mínimo.")
            for kk in self.k[1:]:
                kk[1].setText("-")
            return
        self.titulo.setText(f"{len(comb.escolhidos)} pedido(s) em 1 passada")
        self.porque.setText("\n".join((
            (f"• Usa {_br(comb.usado_mm, 1)} mm dos {_br(largura, 0)} mm: aproveitamento de "
            f"{_br(comb.aproveitamento * 100, 2)}%."),
            ("• Escolhe, entre os pedidos em aberto, o conjunto que deixa menos sobra de largura "
            "(empate: menos faixas e prazo mais curto)."),
            f"• O lote tem {sug.lote['dias_estoque']} dias em estoque: sai junto com a venda.")))
        self.k[1][1].setText(str(comb.atendidos))
        self.k[1][2].setText(f"de {len(comb.escolhidos)} escolhidos")
        self.k[2][1].setText(f"{_br(comb.sobra_mm, 1)} mm")
        self.k[3][1].setText(f"{_br(comb.aproveitamento * 100, 2)}%")
        self.botao_usar.setEnabled(True)

    def _emitir(self) -> None:
        if self._combinacao and self._lote is not None:
            self.usar.emit(self._lote["lote"], [
                (p.nno, p.largura_mm, p.peso_max_rolo_kg) for p in self._combinacao.escolhidos])
