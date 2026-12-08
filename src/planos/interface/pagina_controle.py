"""Tela 'Controle': todos os planos gerados (o que foi montado, enviado e cortado, e quando)."""

from pathlib import Path

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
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

from planos.dados.planos import RepositorioPlanos
from planos.interface.componentes import FiltroRodaDoMouse
from planos.interface.modelo import AMARELO, VERDE, ModeloTabela
from planos.interface.pagina_plano import _br
from planos.regras.estoque import _simples

COLUNAS = [
    ("salvo_em", "Salvo em"), ("lote", "Lote"), ("codigo", "Bobina"), ("itens", "Itens"),
    ("peso_total_kg", "Peso (kg)"), ("of", "OF"), ("status", "Status"), ("cortado_em", "Cortado em"),
    ("salvo_por", "Salvo por"), ("versao", "Versão"),
]
FORMATOS = {"salvo_em": "data_hora", "cortado_em": "data_hora", "peso_total_kg": 1, "versao": 0}


class ModeloControle(ModeloTabela):
    def __init__(self):
        super().__init__(COLUNAS, FORMATOS)

    def destaque(self, campo, valor, linha):
        if campo == "status":
            cores = {"Rascunho": (AMARELO, QColor("#000000")), "Enviado": (QColor("#e8e3cf"), QColor("#1c2a22")),
                     "Em corte": (QColor("#bbdefb"), QColor("#0d47a1")),
                     "Cortado": (VERDE, QColor("#1b5e20"))}
            fundo, texto = cores.get(valor, (QColor("#ffffff"), QColor("#000000")))
            return fundo, texto, ""
        return None


def tabela_de_planos(planos: list[dict]) -> pd.DataFrame:
    linhas = []
    for p in planos:
        itens = sorted({f["item"] for prep in p["preparacoes"] for f in prep["faixas"] if f["item"]})
        linhas.append({
            "salvo_em": pd.Timestamp(p["salvo_em"]), "lote": p["lote"], "codigo": p["codigo"],
            "itens": ", ".join(itens), "peso_total_kg": p["peso_total_kg"], "of": p.get("of") or "",
            "status": p["status"], "cortado_em": pd.Timestamp(p["cortado_em"]) if p.get("cortado_em") else pd.NaT,
            "salvo_por": p["salvo_por"], "versao": p["versao"], "id": p["id"]})
    return pd.DataFrame(linhas, columns=[c for c, _ in COLUNAS] + ["id"])


class PaginaControle(QWidget):
    def __init__(self, pasta: Path | None):
        super().__init__()
        self._repo = RepositorioPlanos(pasta / "planos") if pasta else None
        self._tabela = pd.DataFrame(columns=[c for c, _ in COLUNAS] + ["id"])
        self._filtro_roda = FiltroRodaDoMouse(self)

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(10)
        kpis = QHBoxLayout()
        self.k_planos, self.k_peso, self.k_abertos = self._kpi("Planos gerados"), self._kpi("Peso planejado"), \
            self._kpi("Ainda não cortados")
        for k in (self.k_planos, self.k_peso, self.k_abertos):
            kpis.addWidget(k[0], 1)
        raiz.addLayout(kpis)

        filtros = QHBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar por lote, bobina, item, OF ou quem salvou")
        self.busca.setClearButtonEnabled(True)
        self.status = QComboBox()
        self.status.addItem("Todos os status", None)
        for st in ("Rascunho", "Enviado", "Em corte", "Cortado"):
            self.status.addItem(st, st)
        self.status.installEventFilter(self._filtro_roda)
        self.botao_enviado = QPushButton("Marcar como enviado")
        self.botao_cortado = QPushButton("Marcar como cortado")
        for b in (self.botao_enviado, self.botao_cortado):
            b.setObjectName("secundario")
            b.setCursor(Qt.PointingHandCursor)
            b.setEnabled(False)
        filtros.addWidget(self.busca, 1)
        filtros.addWidget(self.status)
        filtros.addWidget(self.botao_enviado)
        filtros.addWidget(self.botao_cortado)
        raiz.addLayout(filtros)

        self.modelo = ModeloControle()
        self.tela = QTableView()
        self.tela.setModel(self.modelo)
        self.tela.setAlternatingRowColors(True)
        self.tela.setSelectionBehavior(QTableView.SelectRows)
        self.tela.setSelectionMode(QTableView.SingleSelection)
        self.tela.setEditTriggers(QTableView.NoEditTriggers)
        self.tela.verticalHeader().setVisible(False)
        self.tela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tela.horizontalHeader().setStretchLastSection(True)
        raiz.addWidget(self.tela, 1)
        self.retorno = QLabel("")
        self.retorno.setTextFormat(Qt.RichText)
        raiz.addWidget(self.retorno)

        self.busca.textChanged.connect(self._filtrar)
        self.status.currentIndexChanged.connect(self._filtrar)
        self.tela.clicked.connect(lambda _: self._atualizar_botoes())
        self.botao_enviado.clicked.connect(lambda: self._marcar("Enviado"))
        self.botao_cortado.clicked.connect(lambda: self._marcar("Cortado"))

    def _kpi(self, rotulo: str):
        cartao = QFrame()
        cartao.setObjectName("cartao")
        v, r = QLabel("-"), QLabel(rotulo)
        v.setObjectName("kpi_valor")
        r.setObjectName("kpi_rotulo")
        cx = QVBoxLayout(cartao)
        cx.addWidget(r)
        cx.addWidget(v)
        return cartao, v

    def atualizar(self) -> None:
        """Relê os planos salvos (chamado ao abrir a tela e a cada 30 s)."""
        planos = self._repo.listar() if self._repo else []
        self._tabela = tabela_de_planos(planos)
        self._filtrar()

    def _filtrar(self) -> None:
        t = self._tabela
        if self.status.currentData():
            t = t[t["status"] == self.status.currentData()]
        termo = _simples(self.busca.text()).strip()
        if termo and not t.empty:
            alvo = t[["lote", "codigo", "itens", "of", "salvo_por"]].astype(str).agg(" ".join, axis=1)
            t = t[alvo.map(_simples).str.contains(termo, regex=False)]
        self.modelo.definir(t)
        self.k_planos[1].setText(str(len(t)))
        self.k_peso[1].setText(f"{_br(float(t['peso_total_kg'].sum()) / 1000)} t" if len(t) else "0 t")
        self.k_abertos[1].setText(str(int((t["status"] != "Cortado").sum())) if len(t) else "0")
        self._atualizar_botoes()

    def _escolhido(self) -> dict | None:
        i = self.tela.currentIndex()
        if not i.isValid():
            return None
        return {"id": self.modelo.valor(i.row(), "id"), "status": self.modelo.valor(i.row(), "status")}

    def _atualizar_botoes(self) -> None:
        e = self._escolhido()
        self.botao_enviado.setEnabled(bool(e) and e["status"] == "Rascunho")
        self.botao_cortado.setEnabled(bool(e) and e["status"] != "Cortado")

    def _marcar(self, status: str) -> None:
        e = self._escolhido()
        if not (e and self._repo):
            return
        try:
            self._repo.marcar(e["id"], status)
        except Exception as erro:  # noqa: BLE001 - erro inesperado vira aviso na tela
            self.retorno.setText(f'<span style="color:#c62828"><b>✖ Não marcou: {erro}</b></span>')
            return
        self.atualizar()
        self.retorno.setText(f'<span style="color:#43a047"><b>✔ Marcado como {status.lower()}</b></span>')
