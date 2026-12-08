"""Janela principal: barra lateral, topo com KPIs e a tabela do estoque."""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from planos import __version__
from planos.dados.catalogo import CatalogoInvalido, carregar_filhas, carregar_maes
from planos.dados.estoque import EstoqueInvalido, carregar_estoque
from planos.interface.componentes import AvisoPremissas, FiltroRodaDoMouse
from planos.interface.modelo import ModeloEstoque
from planos.interface.pagina_controle import PaginaControle
from planos.interface.pagina_demandas import PaginaDemandas
from planos.interface.pagina_email import PaginaEmail
from planos.interface.pagina_item import PaginaItem
from planos.interface.pagina_maes import PaginaMaes
from planos.interface.pagina_plano import PaginaPlano
from planos.interface.pagina_premissas import PaginaPremissas
from planos.interface.pagina_quadro import PaginaQuadro
from planos.interface.pagina_sugestoes import PaginaSugestoes
from planos.regras.estoque import filtrar, resumo
from planos.regras.premissas import excesso_max_pct, limite_aviso_dias, pendentes, refilo_minimo_mm

SECOES = ["Estoque", "Itens e bobinas", "Item novo", "Plano de corte", "Sugestões", "Demandas", "E-mail", "Controle", "Premissas", "Quadro"]
PAGINAS = {i: i for i in range(len(SECOES))}  # posição na barra -> página do QStackedWidget
P_PLANO, P_EMAIL, P_CONTROLE, P_PREMISSAS, P_QUADRO = 3, 6, 7, 8, 9


class Kpi(QFrame):
    def __init__(self, rotulo: str):
        # (o rótulo é guardado para poder mudar quando a premissa mudar)
        super().__init__()
        self.setObjectName("cartao")
        self.valor = QLabel("-")
        self.valor.setObjectName("kpi_valor")
        self.detalhe = QLabel("")
        self.detalhe.setObjectName("kpi_rotulo")
        rot = self.rotulo = QLabel(rotulo)
        rot.setObjectName("kpi_rotulo")
        caixa = QVBoxLayout(self)
        for w in (rot, self.valor, self.detalhe):
            caixa.addWidget(w)
        caixa.addStretch()  # tudo alinhado ao topo, igual nos três cartões

    def definir(self, valor: str, detalhe: str = "", aviso: bool = False) -> None:
        self.valor.setText(valor)
        self.detalhe.setText(detalhe)
        self.detalhe.setObjectName("kpi_aviso" if aviso and detalhe else "kpi_rotulo")
        self.detalhe.style().unpolish(self.detalhe)
        self.detalhe.style().polish(self.detalhe)
        self.detalhe.setVisible(bool(detalhe))  # dica só ocupa lugar quando tem texto


class JanelaPrincipal(QMainWindow):
    def __init__(self, caminho_estoque: Path | None = None, pasta_catalogo: Path | None = None):
        super().__init__()
        self.setWindowTitle(f"Planos de Corte Automático {__version__}")
        self._caminho = caminho_estoque
        self._estoque = None
        self._pasta_catalogo = pasta_catalogo
        self._maes = None
        self._filtro_roda = FiltroRodaDoMouse(self)

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        raiz = QHBoxLayout(central)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)
        self.paginas = None
        conteudo = self._criar_conteudo()
        self._barra = self._criar_barra()
        raiz.addWidget(self._barra)
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=lambda: self.pagina_quadro.definir_parede(False)
                  if self.pagina_quadro.parede else None)
        raiz.addWidget(conteudo, 1)

        self.modelo = ModeloEstoque()
        self.tabela.setModel(self.modelo)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.horizontalHeader().setSectionResizeMode(9, QHeaderView.Stretch)

        self.busca.textChanged.connect(self._aplicar_filtros)
        self.tipo.currentIndexChanged.connect(self._aplicar_filtros)
        self.botao_abrir.clicked.connect(self._escolher_arquivo)

        timer = QTimer(self)  # recarrega sozinho se o CSV mudar (30 s)
        timer.timeout.connect(self._recarregar_se_mudou)
        timer.start(30_000)
        self._mtime = None
        if self._caminho:
            self.carregar(self._caminho)
        if self._pasta_catalogo:
            self.carregar_catalogo(self._pasta_catalogo)
        self._premissas_mudaram()

    # ---- construção da tela
    def _criar_barra(self) -> QWidget:
        barra = QWidget()
        barra.setObjectName("barra")
        barra.setFixedWidth(120)
        caixa = QVBoxLayout(barra)
        caixa.setContentsMargins(8, 16, 8, 16)
        grupo = QButtonGroup(self)
        self._botoes = []
        for i, nome in enumerate(SECOES):
            b = QPushButton(nome)
            b.setObjectName("navegacao")
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.setEnabled(i in PAGINAS)  # as outras telas chegam nas próximas etapas
            b.setToolTip("" if i in PAGINAS else "Em breve")
            if i in PAGINAS:
                b.clicked.connect(lambda _=False, n=PAGINAS[i]: self._ir_para(n))
            grupo.addButton(b)
            self._botoes.append(b)
            caixa.addWidget(b)
        caixa.addStretch()
        return barra

    def _plano_para_email(self) -> dict | None:
        lote = self.pagina_plano.lote_atual()
        descricao = ""
        if lote is not None and self._maes is not None:
            achada = self._maes[self._maes["mae"] == lote["codigo"]]
            descricao = achada.iloc[0]["descricao"] if not achada.empty else ""
        return self.pagina_plano.plano_atual(descricao)

    def _usar_combinacao(self, lote: str, itens: list) -> None:
        """Monta no plano uma preparação com os itens escolhidos, usando todo o saldo do lote."""
        plano = self.pagina_plano
        plano.busca.setText(lote)
        escolhido = plano.lote_atual()
        plano.limpar_preparacoes()
        cartao = plano.adicionar_preparacao()
        cartao.peso.setValue(float(escolhido["saldo_kg"]) if escolhido is not None else 0)
        for nno, largura, kg_max in itens:
            linha = cartao.adicionar_faixa()
            linha.largura.setValue(largura)
            linha.kg_max.setValue(kg_max or 0)
            linha.item.setText(nno)
        self.paginas.setCurrentIndex(P_PLANO)

    def _usar_no_plano(self, lote: str) -> None:
        self.pagina_plano.busca.setText(lote)
        self.paginas.setCurrentIndex(P_PLANO)

    def _itens_mudaram(self) -> None:
        self.pagina_plano.definir_itens(self.pagina_item._repo.listar() if self.pagina_item._repo else [])

    def _ir_para(self, pagina: int) -> None:
        if pagina == P_EMAIL:
            self.pagina_email.atualizar()
        if pagina == P_QUADRO:
            self.pagina_quadro.atualizar()
        if pagina == P_PREMISSAS:
            self.pagina_premissas.recarregar()
            self._premissas_mudaram()
        if pagina == P_CONTROLE:
            self.pagina_controle.atualizar()
        self.paginas.setCurrentIndex(pagina)

    def _modo_parede(self, ligado: bool) -> None:
        """TV do chão de fábrica: tela cheia, sem barra lateral, só o quadro."""
        self._barra.setVisible(not ligado)
        self.alerta.setVisible(not ligado and bool(pendentes(self.pagina_premissas.estados)))
        if ligado:
            self.showFullScreen()
        else:
            self.showMaximized()

    def _premissas_mudaram(self) -> None:
        """Valor ou situação de uma premissa mudou: telas recalculam e os avisos se atualizam."""
        e = self.pagina_premissas.estados
        self.alerta.setVisible(bool(pendentes(e)))
        self.alerta.setText(f"⚠ {len(pendentes(e))} premissas a confirmar")
        for pagina in (self.pagina_maes, self.pagina_plano, self.pagina_sugestoes, self.pagina_demandas):
            pagina.aviso_premissas.atualizar(e)
        self.aviso_premissas.atualizar(e)
        self.kpi_parados.rotulo.setText(f"Parados há mais de {limite_aviso_dias()} dias")
        self._aplicar_filtros()
        self.pagina_maes._filtrar()
        self.pagina_sugestoes._mostrar()
        self.pagina_demandas.refilo.setValue(refilo_minimo_mm())
        self.pagina_demandas.excesso.setValue(excesso_max_pct())
        self.pagina_demandas.calcular()
        self.pagina_plano._lote_escolhido()

    def _marcar_botao(self, pagina: int) -> None:
        for posicao, destino in PAGINAS.items():
            self._botoes[posicao].setChecked(destino == pagina)

    def _criar_conteudo(self) -> QWidget:
        area = QWidget()
        caixa = QVBoxLayout(area)
        caixa.setContentsMargins(20, 14, 20, 16)
        caixa.setSpacing(12)

        topo = QHBoxLayout()
        versao = QLabel(f"v{__version__}")
        versao.setObjectName("versao")
        titulo = QLabel("PLANOS DE CORTE AUTOMÁTICO")
        titulo.setObjectName("titulo")
        titulo.setAlignment(Qt.AlignCenter)
        self.alerta = QPushButton("")
        self.alerta.setObjectName("alerta")
        self.alerta.setCursor(Qt.PointingHandCursor)
        self.alerta.setToolTip("Valores que o programa assumiu e ainda ninguém confirmou")
        self.alerta.clicked.connect(lambda: self._ir_para(P_PREMISSAS))
        self.alerta.setVisible(False)
        topo.addWidget(versao, 1)
        topo.addWidget(titulo, 3)
        topo.addWidget(self.alerta, 1, Qt.AlignRight)
        caixa.addLayout(topo)

        self.paginas = QStackedWidget()
        pagina_estoque = QWidget()
        pe = QVBoxLayout(pagina_estoque)
        pe.setContentsMargins(0, 0, 0, 0)
        pe.setSpacing(12)
        self.aviso_premissas = AvisoPremissas(["limite_aviso_dias"])
        pe.addWidget(self.aviso_premissas)
        kpis = QHBoxLayout()
        self.kpi_lotes = Kpi("Lotes em estoque")
        self.kpi_saldo = Kpi("Saldo total")
        self.kpi_parados = Kpi("")
        for k in (self.kpi_lotes, self.kpi_saldo, self.kpi_parados):
            kpis.addWidget(k, 1)
        pe.addLayout(kpis)

        filtros = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar por lote, código, local ou fornecedor")
        self.busca.setClearButtonEnabled(True)
        self.tipo = QComboBox()
        self.tipo.addItem("Todos os tipos", None)
        self.tipo.installEventFilter(self._filtro_roda)
        self.botao_abrir = QPushButton("Abrir estoque")
        self.botao_abrir.setObjectName("secundario")
        self.botao_abrir.setCursor(Qt.PointingHandCursor)
        filtros.addWidget(self.busca, 1)
        filtros.addWidget(self.tipo)
        filtros.addWidget(self.botao_abrir)
        pe.addLayout(filtros)

        self.aviso = QLabel("")
        self.aviso.setObjectName("erro")
        self.aviso.setVisible(False)
        pe.addWidget(self.aviso)

        self.tabela = QTableView()
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setSelectionBehavior(QTableView.SelectRows)
        self.tabela.setEditTriggers(QTableView.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSortingEnabled(False)
        pe.addWidget(self.tabela, 1)
        self.paginas.addWidget(pagina_estoque)
        self.pagina_maes = PaginaMaes()
        self.paginas.addWidget(self.pagina_maes)
        self.pagina_item = PaginaItem(self._pasta_catalogo)
        self.pagina_item.salvo.connect(self._itens_mudaram)
        self.paginas.addWidget(self.pagina_item)
        self.pagina_plano = PaginaPlano()
        self.paginas.addWidget(self.pagina_plano)
        self.pagina_sugestoes = PaginaSugestoes()
        self.pagina_sugestoes.usar_lote.connect(self._usar_no_plano)
        self.paginas.addWidget(self.pagina_sugestoes)
        self.pagina_demandas = PaginaDemandas(self._pasta_catalogo)
        self.pagina_demandas.usar.connect(self._usar_combinacao)
        self.paginas.addWidget(self.pagina_demandas)
        self.pagina_email = PaginaEmail(self._pasta_catalogo, self._plano_para_email)
        self.paginas.addWidget(self.pagina_email)
        self.pagina_controle = PaginaControle(self._pasta_catalogo)
        self.paginas.addWidget(self.pagina_controle)
        self.pagina_premissas = PaginaPremissas(self._pasta_catalogo)
        self.pagina_premissas.mudou.connect(self._premissas_mudaram)
        self.paginas.addWidget(self.pagina_premissas)
        self.pagina_quadro = PaginaQuadro(self._pasta_catalogo)
        self.pagina_quadro.parede_alternada.connect(self._modo_parede)
        self.paginas.addWidget(self.pagina_quadro)
        self.paginas.currentChanged.connect(self._marcar_botao)
        caixa.addWidget(self.paginas, 1)
        return area

    # ---- dados
    def carregar(self, caminho: Path) -> None:
        try:
            self._estoque = carregar_estoque(caminho)
        except (EstoqueInvalido, OSError, ValueError) as erro:
            self.aviso.setText(str(erro))
            self.aviso.setVisible(True)
            return
        self._caminho = caminho
        self._mtime = caminho.stat().st_mtime
        self.aviso.setVisible(False)
        atual = self.tipo.currentData()
        self.tipo.blockSignals(True)
        self.tipo.clear()
        self.tipo.addItem("Todos os tipos", None)
        for t in sorted(self._estoque["tipo"].unique()):
            self.tipo.addItem(t.capitalize(), t)
        i = self.tipo.findData(atual)
        self.tipo.setCurrentIndex(max(i, 0))
        self.tipo.blockSignals(False)
        self._aplicar_filtros()
        self.pagina_maes.definir(None, None, self._estoque)
        self.pagina_plano.definir_estoque(self._estoque)
        self.pagina_sugestoes.definir(None, self._estoque)
        self.pagina_demandas.definir(None, None, self._estoque)

    def carregar_catalogo(self, pasta: Path) -> None:
        try:
            maes = carregar_maes(pasta / "maes.csv")
            filhas = carregar_filhas(pasta / "filhas.csv")
        except (CatalogoInvalido, OSError, ValueError) as erro:
            self.aviso.setText(str(erro))
            self.aviso.setVisible(True)
            return
        self._maes = maes
        self.pagina_item.definir_catalogo(maes, filhas)
        self._itens_mudaram()
        self.pagina_maes.definir(maes, filhas, self._estoque)
        self.pagina_sugestoes.definir(maes, None)
        self.pagina_demandas.definir(maes, filhas, None)

    def _aplicar_filtros(self) -> None:
        if self._estoque is None:
            return
        visivel = filtrar(self._estoque, self.tipo.currentData(), self.busca.text())
        self.modelo.definir(visivel)
        r = resumo(visivel)
        self.kpi_lotes.definir(f"{r['lotes']:,}".replace(",", "."))
        self.kpi_saldo.definir(f"{r['saldo_t']:,.1f} t".replace(",", "X").replace(".", ",").replace("X", "."))
        self.kpi_parados.definir(
            f"{r['parados_lotes']:,}".replace(",", "."),
            f"{r['parados_t']:,.1f} t em aviso".replace(".", ","),
            aviso=r["parados_lotes"] > 0,
        )

    def _escolher_arquivo(self) -> None:
        arquivo, _ = QFileDialog.getOpenFileName(self, "Abrir estoque tratado", "", "CSV (*.csv)")
        if arquivo:
            self.carregar(Path(arquivo))

    def _recarregar_se_mudou(self) -> None:
        if self.paginas.currentIndex() == P_CONTROLE:
            self.pagina_controle.atualizar()  # vê o que os outros salvaram
        if self.paginas.currentIndex() == P_QUADRO:
            self.pagina_quadro.atualizar()
        if self._caminho and self._caminho.exists() and self._caminho.stat().st_mtime != self._mtime:
            self.carregar(self._caminho)


