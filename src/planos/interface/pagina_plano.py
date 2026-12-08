"""Tela 'Plano de corte': escolhe o lote, monta as preparações e vê pesos, passadas e refilo."""

import pandas as pd
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from planos.interface.componentes import AvisoPremissas, FiltroRodaDoMouse
from planos.interface.desenho import DesenhoFaixas
from planos.regras.estoque import _simples, esta_parado
from planos.regras.item import aplicar_receita
from planos.regras.plano import Faixa, Preparacao, calcular_plano, plano_para_dict
from planos.regras.premissas import limite_aviso_dias


def _br(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _spin(sufixo: str, maximo: float, casas: int, filtro) -> QDoubleSpinBox:
    s = QDoubleSpinBox()
    s.setRange(0, maximo)
    s.setDecimals(casas)
    s.setSuffix(sufixo)
    s.setGroupSeparatorShown(True)
    s.setButtonSymbols(QDoubleSpinBox.NoButtons)
    s.installEventFilter(filtro)
    return s


class LinhaFaixa(QWidget):
    mudou = Signal()
    remover = Signal(object)

    def __init__(self, filtro):
        super().__init__()
        caixa = QHBoxLayout(self)
        caixa.setContentsMargins(0, 0, 0, 0)
        self.largura = _spin(" mm", 5000, 2, filtro)
        self.kg_max = _spin(" kg", 50000, 0, filtro)
        self.kg_max.setSpecialValueText("sem limite")
        self.item = QLineEdit()
        self.item.setPlaceholderText("Item (ex.: 62-025)")
        self.item.setMinimumWidth(170)
        self.sobra = QCheckBox("Sobra")
        self.sobra.setToolTip("Marque se esta faixa não é item de venda: vira rolo de sobra (SB) em estoque.")
        self.resultado = QLabel("")
        self.resultado.setObjectName("kpi_rotulo")
        botao = QPushButton("Remover")
        botao.setObjectName("secundario")
        botao.setCursor(Qt.PointingHandCursor)
        for rot, w in (("Largura", self.largura), ("Máx. rolo", self.kg_max)):
            caixa.addWidget(QLabel(rot))
            caixa.addWidget(w)
        caixa.addWidget(self.item, 1)
        caixa.addWidget(self.sobra)
        caixa.addWidget(self.resultado, 2)
        caixa.addWidget(botao)
        self.largura.valueChanged.connect(self.mudou)
        self.kg_max.valueChanged.connect(self.mudou)
        self.sobra.toggled.connect(self.mudou)
        self.item.textChanged.connect(self.mudou)
        botao.clicked.connect(lambda: self.remover.emit(self))

    def faixa(self) -> Faixa:
        return Faixa(self.largura.value(), self.kg_max.value() or None, self.item.text().strip(),
                     self.sobra.isChecked())


class CartaoPreparacao(QFrame):
    mudou = Signal()
    remover = Signal(object)

    def __init__(self, numero: int, filtro):
        super().__init__()
        self.setObjectName("cartao")
        self._filtro = filtro
        self.linhas: list[LinhaFaixa] = []
        raiz = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.titulo = QLabel(f"Preparação {numero}")
        self.titulo.setObjectName("kpi_valor")
        self.peso = _spin(" kg", 200000, 1, filtro)
        self.peso.valueChanged.connect(self.mudou)
        mais = QPushButton("Adicionar faixa")
        mais.setObjectName("secundario")
        tira = QPushButton("Remover preparação")
        tira.setObjectName("secundario")
        for b in (mais, tira):
            b.setCursor(Qt.PointingHandCursor)
        topo.addWidget(self.titulo)
        topo.addWidget(QLabel("Peso a cortar"))
        topo.addWidget(self.peso)
        topo.addStretch()
        topo.addWidget(mais)
        topo.addWidget(tira)
        raiz.addLayout(topo)
        self.area_faixas = QVBoxLayout()
        raiz.addLayout(self.area_faixas)
        self.desenho = DesenhoFaixas()
        raiz.addWidget(self.desenho)
        self.rodape = QLabel("")
        self.rodape.setObjectName("kpi_rotulo")
        self.rodape.setTextFormat(Qt.RichText)
        raiz.addWidget(self.rodape)
        mais.clicked.connect(lambda: self.adicionar_faixa())
        tira.clicked.connect(lambda: self.remover.emit(self))

    def adicionar_faixa(self) -> LinhaFaixa:
        linha = LinhaFaixa(self._filtro)
        linha.mudou.connect(self.mudou)
        linha.remover.connect(self._tirar_linha)
        self.linhas.append(linha)
        self.area_faixas.addWidget(linha)
        self.mudou.emit()
        return linha

    def _tirar_linha(self, linha) -> None:
        self.linhas.remove(linha)
        linha.setParent(None)
        linha.deleteLater()
        self.mudou.emit()

    def preparacao(self) -> Preparacao:
        return Preparacao(self.peso.value(), [linha.faixa() for linha in self.linhas])


class PaginaPlano(QWidget):
    def __init__(self):
        super().__init__()
        self._lotes = pd.DataFrame()
        self._filtro = FiltroRodaDoMouse(self)
        self.cartoes: list[CartaoPreparacao] = []
        self.resultado = None

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(10)

        self.aviso_premissas = AvisoPremissas(["passadas", "limite_aviso_dias"])
        raiz.addWidget(self.aviso_premissas)
        escolha = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar lote ou código (bobina mãe ou sobra)")
        self.busca.setClearButtonEnabled(True)
        self.combo = QComboBox()
        self.combo.installEventFilter(self._filtro)
        self.combo.setMinimumWidth(520)
        escolha.addWidget(self.busca, 1)
        escolha.addWidget(self.combo, 2)
        raiz.addLayout(escolha)

        receita = QHBoxLayout()
        self.receitas = QComboBox()
        self.receitas.installEventFilter(self._filtro)
        self.aplicar = QPushButton("Aplicar receita do item")
        self.aplicar.setObjectName("secundario")
        self.aplicar.setCursor(Qt.PointingHandCursor)
        self.aplicar.setToolTip("Preenche as preparações com a receita cadastrada na tela Item novo.")
        receita.addWidget(QLabel("Item novo"))
        receita.addWidget(self.receitas, 1)
        receita.addWidget(self.aplicar)
        raiz.addLayout(receita)

        self.info = QLabel("Escolha o lote que será cortado")
        self.info.setObjectName("kpi_valor")
        self.detalhe = QLabel("")
        self.detalhe.setObjectName("kpi_rotulo")
        cartao = QFrame()
        cartao.setObjectName("cartao")
        cx = QVBoxLayout(cartao)
        cx.addWidget(self.info)
        cx.addWidget(self.detalhe)
        raiz.addWidget(cartao)

        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        miolo = QWidget()
        self.lista = QVBoxLayout(miolo)
        self.lista.setContentsMargins(0, 0, 0, 0)
        self.lista.addStretch()
        rolagem.setWidget(miolo)
        raiz.addWidget(rolagem, 1)

        rodape = QHBoxLayout()
        self.nova = QPushButton("Adicionar preparação")
        self.nova.setObjectName("secundario")
        self.nova.setCursor(Qt.PointingHandCursor)
        self.resumo = QLabel("")
        rodape.addWidget(self.nova)
        rodape.addWidget(self.resumo, 1)
        raiz.addLayout(rodape)

        self.busca.textChanged.connect(self._preencher_combo)
        self.combo.currentIndexChanged.connect(self._lote_escolhido)
        self.nova.clicked.connect(lambda: self.adicionar_preparacao())
        self.aplicar.clicked.connect(self.aplicar_receita_escolhida)

    # ---- lote
    def definir_estoque(self, estoque: pd.DataFrame | None) -> None:
        if estoque is None:
            return
        base = estoque[estoque["tipo"].isin(["bobina mãe", "sobra"]) & (estoque["saldo_kg"] > 0)]
        self._lotes = base.sort_values("data", kind="stable").reset_index(drop=True)
        self._preencher_combo()

    def _preencher_combo(self) -> None:
        termo = _simples(self.busca.text()).strip()
        atual = self.lote_atual()
        lotes = self._lotes
        if termo and not lotes.empty:
            alvo = (lotes["lote"] + " " + lotes["codigo"]).map(_simples)
            lotes = lotes[alvo.str.contains(termo, regex=False)]
        self.combo.blockSignals(True)
        self.combo.clear()
        for _, l in lotes.iterrows():
            self.combo.addItem(
                f"{l['lote']} · {l['codigo']} · {_br(l['largura_mm'], 0)} mm · "
                f"{_br(l['saldo_kg'], 0)} kg · {l['dias_estoque']} dias", l["lote"])
        i = self.combo.findData(atual["lote"]) if atual is not None else -1
        self.combo.setCurrentIndex(i if i >= 0 else (0 if self.combo.count() else -1))
        self.combo.blockSignals(False)
        self._lote_escolhido()

    def lote_atual(self):
        codigo = self.combo.currentData()
        if codigo is None or self._lotes.empty:
            return None
        achados = self._lotes[self._lotes["lote"] == codigo]
        return achados.iloc[0] if not achados.empty else None

    def _lote_escolhido(self) -> None:
        lote = self.lote_atual()
        if lote is None:
            self.info.setText("Escolha o lote que será cortado")
            self.detalhe.setText("")
        else:
            self.info.setText(f"{lote['lote']} · {lote['codigo']}")
            aviso = f" · parado há mais de {limite_aviso_dias()} dias (FIFO: bom candidato)" if esta_parado(
                lote["dias_estoque"]) else ""
            self.detalhe.setText(
                f"{lote['tipo'].capitalize()} · {_br(lote['espessura_mm'], 2)} × "
                f"{_br(lote['largura_mm'], 0)} mm · saldo {_br(lote['saldo_kg'], 1)} kg · "
                f"{lote['dias_estoque']} dias em estoque{aviso}")
        self.recalcular()

    # ---- preparações
    def adicionar_preparacao(self) -> CartaoPreparacao:
        cartao = CartaoPreparacao(len(self.cartoes) + 1, self._filtro)
        cartao.mudou.connect(self.recalcular)
        cartao.remover.connect(self._tirar_preparacao)
        self.cartoes.append(cartao)
        self.lista.insertWidget(self.lista.count() - 1, cartao)
        self.recalcular()
        return cartao

    def _tirar_preparacao(self, cartao) -> None:
        self.cartoes.remove(cartao)
        cartao.setParent(None)
        cartao.deleteLater()
        for i, c in enumerate(self.cartoes, 1):
            c.titulo.setText(f"Preparação {i}")
        self.recalcular()

    def recalcular(self) -> None:
        lote = self.lote_atual()
        if lote is None:
            self.resultado = None
            self.resumo.setText("")
            return
        largura, saldo = float(lote["largura_mm"]), float(lote["saldo_kg"])
        self.resultado = calcular_plano(largura, saldo, [c.preparacao() for c in self.cartoes])
        for cartao, res in zip(self.cartoes, self.resultado.preparacoes, strict=True):
            cartao.desenho.definir(largura, res if not res.erros or res.faixas else None)
            for linha, fc in zip(cartao.linhas, res.faixas, strict=True):
                linha.resultado.setText(
                    f"{_br(fc.peso_kg)} kg · {fc.passadas} passada(s) × {_br(fc.kg_por_rolo)} kg")
            partes = []
            if res.faixas and res.refilo_mm >= 0:
                partes.append(f"Refilo: {_br(res.refilo_mm, 1)} mm ({_br(res.refilo_kg)} kg)")
            partes += [f'<span style="color:#c62828"><b>{e}</b></span>' for e in res.erros]
            cartao.rodape.setText(" · ".join(partes))
        r = self.resultado
        if r.erros and self.cartoes:
            self.resumo.setObjectName("erro")
            self.resumo.setText(" ".join(r.erros))
        else:
            self.resumo.setObjectName("kpi_rotulo")
            self.resumo.setText(
                f"Plano: {_br(r.total_kg)} kg · saldo restante do lote {_br(r.saldo_restante_kg)} kg")
        self.resumo.style().unpolish(self.resumo)
        self.resumo.style().polish(self.resumo)

    def plano_atual(self, descricao: str = "") -> dict | None:
        """Plano estruturado se estiver completo e sem erros; senão None."""
        lote = self.lote_atual()
        r = self.resultado
        if lote is None or r is None or r.erros or any(x.erros for x in r.preparacoes):
            return None
        info = {"lote": lote["lote"], "codigo": lote["codigo"], "descricao": descricao,
                "espessura_mm": float(lote["espessura_mm"]), "largura_mm": float(lote["largura_mm"]),
                "saldo_kg": float(lote["saldo_kg"]), "local": lote["local"],
                "dias_estoque": int(lote["dias_estoque"])}
        return plano_para_dict(info, [c.preparacao() for c in self.cartoes], r)

    def limpar_preparacoes(self) -> None:
        for c in list(self.cartoes):
            self.cartoes.remove(c)
            c.setParent(None)
            c.deleteLater()
        self.recalcular()

    def definir_itens(self, itens: list[dict]) -> None:
        self._itens = {i["id"]: i for i in itens}
        self.receitas.clear()
        for i in itens:
            self.receitas.addItem(f"{i['nno']} · {i['cliente']}", i["id"])
        self.aplicar.setEnabled(bool(itens))

    def aplicar_receita_escolhida(self) -> None:
        """Troca as preparações pelas da receita do item; o último peso vira o saldo que sobrar."""
        lote = self.lote_atual()
        item = getattr(self, "_itens", {}).get(self.receitas.currentData())
        if lote is None or item is None:
            return
        self.limpar_preparacoes()
        for prep in aplicar_receita(item, float(lote["saldo_kg"])):
            cartao = self.adicionar_preparacao()
            cartao.peso.setValue(prep.peso_kg)
            for f in prep.faixas:
                linha = cartao.adicionar_faixa()
                linha.largura.setValue(f.largura_mm)
                linha.kg_max.setValue(f.kg_max_rolo or 0)
                linha.item.setText(f.item)
                linha.sobra.setChecked(f.sobra)
        self.recalcular()
