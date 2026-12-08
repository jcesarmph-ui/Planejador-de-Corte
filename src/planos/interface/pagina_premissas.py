"""Tela 'Premissas': cada valor/regra assumido pelo programa, para o comercial/PCP concordar ou não."""

import getpass
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from planos.dados.premissas import RepositorioPremissas, aplicar
from planos.interface.componentes import FiltroRodaDoMouse
from planos.interface.pagina_plano import _spin
from planos.regras.premissas import (
    CATALOGO,
    CONFIRMADA,
    CONTESTADA,
    PARAMETROS,
    PENDENTE,
    descrever_valor,
    estado_inicial,
    pendentes,
)

COR = {PENDENTE: ("#ffd54f", "#000000", "Aguardando confirmação"),
       CONFIRMADA: ("#c8e6c9", "#1b5e20", "Confirmada"),
       CONTESTADA: ("#ffcdd2", "#b71c1c", "Não concordam")}


class LinhaPremissa(QFrame):
    decidiu = Signal(str, str, object, str)  # id, situação, valor, comentário

    def __init__(self, premissa, filtro):
        super().__init__()
        self.premissa = premissa
        self.setObjectName("cartao")
        raiz = QVBoxLayout(self)
        topo = QHBoxLayout()
        self.titulo = QLabel(premissa.titulo)
        self.titulo.setObjectName("kpi_valor")
        self.chip = QLabel("")
        topo.addWidget(self.titulo, 1)
        topo.addWidget(self.chip)
        raiz.addLayout(topo)
        desc = QLabel(premissa.descricao + "  Usada em: " + premissa.usada_em + ".")
        desc.setObjectName("kpi_rotulo")
        desc.setWordWrap(True)
        raiz.addWidget(desc)

        meio = QHBoxLayout()
        if premissa.numerica:
            self.valor = _spin(" " + premissa.unidade, premissa.maximo, premissa.casas, filtro)
            self.valor.setMinimum(premissa.minimo)
            if premissa.id == "excesso_max_pct":
                self.valor.setSpecialValueText("sem limite")
            self.sugerido = QLabel("")
            self.sugerido.setObjectName("dica")
            meio.addWidget(QLabel("Valor em uso"))
            meio.addWidget(self.valor)
            meio.addWidget(self.sugerido, 1)
        else:
            self.valor = None
            regra = QLabel(premissa.texto_valor)
            regra.setWordWrap(True)
            meio.addWidget(regra, 1)
        raiz.addLayout(meio)

        baixo = QHBoxLayout()
        self.comentario = QLineEdit()
        self.comentario.setPlaceholderText("Comentário (obrigatório se não concordar): qual seria o valor/regra certa?")
        self.concordo = QPushButton("Concordo")
        self.concordo.setObjectName("principal")
        self.nao = QPushButton("Não concordo")
        self.nao.setObjectName("secundario")
        for b in (self.concordo, self.nao):
            b.setCursor(Qt.PointingHandCursor)
        baixo.addWidget(self.comentario, 1)
        baixo.addWidget(self.concordo)
        baixo.addWidget(self.nao)
        raiz.addLayout(baixo)
        self.rodape = QLabel("")
        self.rodape.setObjectName("dica")
        raiz.addWidget(self.rodape)

        self.concordo.clicked.connect(lambda: self.decidiu.emit(
            premissa.id, CONFIRMADA, self._valor(), self.comentario.text().strip()))
        self.nao.clicked.connect(self._nao_concordo)

    def _valor(self):
        return self.valor.value() if self.valor is not None else None

    def _nao_concordo(self) -> None:
        if not self.comentario.text().strip():
            self.rodape.setText("✖ Escreva no comentário o que seria o certo, para eu ajustar.")
            return
        self.decidiu.emit(self.premissa.id, CONTESTADA, self._valor(), self.comentario.text().strip())

    def mostrar(self, estado: dict) -> None:
        fundo, texto, rotulo = COR[estado["situacao"]]
        self.chip.setText(f" {rotulo} ")
        self.chip.setStyleSheet(f"background:{fundo};color:{texto};border-radius:6px;padding:2px 8px;font-weight:bold;")
        if self.valor is not None:
            self.valor.blockSignals(True)
            self.valor.setValue(float(estado["valor"]))
            self.valor.blockSignals(False)
            self.sugerido.setText(f"Valor sugerido pelo programa: {descrever_valor(self.premissa, self.premissa.padrao)}")
        self.comentario.setText(estado["comentario"])
        if estado["por"]:
            self.rodape.setText(f"{rotulo} por {estado['por']} em {estado['em'].replace('T', ' ')}")
        else:
            self.rodape.setText("Ninguém respondeu ainda: o programa está usando o valor sugerido.")


class PaginaPremissas(QWidget):
    mudou = Signal()  # valores ou situações mudaram: as outras telas recalculam

    def __init__(self, pasta: Path | None):
        super().__init__()
        self._repo = RepositorioPremissas(pasta) if pasta else None
        self.estados = estado_inicial()
        self._filtro = FiltroRodaDoMouse(self)
        self.linhas: dict[str, LinhaPremissa] = {}

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(10)
        self.faixa = QLabel("")
        self.faixa.setObjectName("kpi_aviso")
        self.faixa.setWordWrap(True)
        raiz.addWidget(self.faixa)
        intro = QLabel("Estes são os valores e regras que o programa assumiu por conta própria. "
                       "Nenhum foi confirmado ainda: quem conhece a operação diz se concorda ou não.")
        intro.setObjectName("dica")
        intro.setWordWrap(True)
        raiz.addWidget(intro)

        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        miolo = QWidget()
        lista = QVBoxLayout(miolo)
        lista.setContentsMargins(0, 0, 0, 0)
        for p in CATALOGO:
            linha = LinhaPremissa(p, self._filtro)
            linha.decidiu.connect(self._registrar)
            self.linhas[p.id] = linha
            lista.addWidget(linha)
        lista.addStretch()
        rolagem.setWidget(miolo)
        raiz.addWidget(rolagem, 1)
        self.retorno = QLabel("")
        self.retorno.setTextFormat(Qt.RichText)
        raiz.addWidget(self.retorno)
        self.recarregar()

    def recarregar(self) -> None:
        """Lê o arquivo (outros podem ter respondido), aplica os valores e atualiza a tela."""
        if self._repo:
            self.estados, _ = self._repo.carregar_estados()
        aplicar(self.estados, PARAMETROS)
        for id_, linha in self.linhas.items():
            linha.mostrar(self.estados[id_])
        falta = pendentes(self.estados)
        contestadas = [p for p in CATALOGO if self.estados[p.id]["situacao"] == CONTESTADA]
        self.faixa.setText(
            f"⚠ {len(falta)} de {len(CATALOGO)} premissas ainda não confirmadas"
            + (f" · {len(contestadas)} contestada(s): ajustar com o comentário" if contestadas else "")
            if falta else "✔ Todas as premissas foram confirmadas.")
        self.faixa.setObjectName("kpi_aviso" if falta else "dica")
        self.faixa.style().unpolish(self.faixa)
        self.faixa.style().polish(self.faixa)

    def _registrar(self, id_premissa: str, situacao: str, valor, comentario: str) -> None:
        if self._repo is None:
            return
        try:
            self._repo.registrar(id_premissa, situacao, valor, comentario, getpass.getuser())
        except Exception as erro:  # noqa: BLE001 - erro inesperado vira aviso na tela
            self.retorno.setText(f'<span style="color:#c62828"><b>✖ Não salvou: {erro}</b></span>')
            return
        self.recarregar()
        self.mudou.emit()
        self.retorno.setText('<span style="color:#43a047"><b>✔ Resposta salva</b></span>')
