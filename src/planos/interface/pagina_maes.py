"""Tela 'Itens e bobinas': escolhe a bobina e mostra os lotes (FIFO) e os itens que saem dela."""

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from planos.interface.componentes import AvisoPremissas
from planos.interface.modelo import ModeloEstoque, ModeloItens, ModeloMaes
from planos.regras.catalogo import itens_da_mae, lotes_da_mae, resumo_da_mae
from planos.regras.estoque import _simples
from planos.regras.premissas import limite_aviso_dias

COLUNAS_LOTES = [
    ("lote", "Lote"), ("largura_mm", "Largura (mm)"), ("saldo_kg", "Saldo (kg)"), ("data", "Data"),
    ("dias_estoque", "Dias em estoque"), ("local", "Local"),
]


def _tabela(modelo) -> QTableView:
    t = QTableView()
    t.setModel(modelo)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(QTableView.SelectRows)
    t.setEditTriggers(QTableView.NoEditTriggers)
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    t.horizontalHeader().setStretchLastSection(True)
    return t


class PaginaMaes(QWidget):
    def __init__(self):
        super().__init__()
        self._maes = None
        self._filhas = None
        self._estoque = None
        self.modelo_maes = ModeloMaes()
        self.modelo_lotes = ModeloEstoque(colunas=COLUNAS_LOTES)
        self.modelo_itens = ModeloItens()

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(12)

        # esquerda: lista de bobinas
        esquerda = QVBoxLayout()
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar bobina por código ou descrição")
        self.busca.setClearButtonEnabled(True)
        self.so_estoque = QCheckBox("Só com estoque")
        self.so_estoque.setChecked(True)
        self.tabela_maes = _tabela(self.modelo_maes)
        esquerda.addWidget(self.busca)
        esquerda.addWidget(self.so_estoque)
        esquerda.addWidget(self.tabela_maes, 1)
        raiz.addLayout(esquerda, 3)

        # direita: resumo + lotes + itens
        direita = QVBoxLayout()
        self.aviso_premissas = AvisoPremissas(["cabe", "limite_aviso_dias"])
        direita.addWidget(self.aviso_premissas)
        self.cartao = QFrame()
        self.cartao.setObjectName("cartao")
        cx = QVBoxLayout(self.cartao)
        self.titulo_mae = QLabel("Escolha uma bobina na lista")
        self.titulo_mae.setObjectName("kpi_valor")
        self.resumo = QLabel("")
        self.resumo.setObjectName("kpi_rotulo")
        cx.addWidget(self.titulo_mae)
        cx.addWidget(self.resumo)
        direita.addWidget(self.cartao)
        self.rotulo_lotes = QLabel("Lotes em estoque (mais antigo primeiro)")
        self.rotulo_itens = QLabel("Itens que saem desta bobina")
        for r in (self.rotulo_lotes, self.rotulo_itens):
            r.setObjectName("kpi_rotulo")
        self.tabela_lotes = _tabela(self.modelo_lotes)
        self.tabela_itens = _tabela(self.modelo_itens)
        direita.addWidget(self.rotulo_lotes)
        direita.addWidget(self.tabela_lotes, 1)
        direita.addWidget(self.rotulo_itens)
        direita.addWidget(self.tabela_itens, 2)
        raiz.addLayout(direita, 5)

        self.busca.textChanged.connect(self._filtrar)
        self.so_estoque.toggled.connect(self._filtrar)
        self.tabela_maes.clicked.connect(self._escolher)  # clique abre sempre, mesmo já selecionada

    def definir(self, maes: pd.DataFrame | None, filhas: pd.DataFrame | None,
                estoque: pd.DataFrame | None) -> None:
        if maes is not None:
            self._maes = maes
        if filhas is not None:
            self._filhas = filhas
        if estoque is not None:
            self._estoque = estoque
        self._filtrar()

    def _lista(self) -> pd.DataFrame:
        if self._maes is None:
            return pd.DataFrame(columns=["mae", "descricao", "lotes", "saldo_t", "itens"])
        lista = self._maes[["mae", "descricao"]].copy()
        if self._estoque is not None:
            mae_est = self._estoque[self._estoque["tipo"] == "bobina"].groupby("codigo")["saldo_kg"]
            lista["lotes"] = lista["mae"].map(mae_est.count()).fillna(0).astype(int)
            lista["saldo_t"] = lista["mae"].map(mae_est.sum() / 1000).fillna(0.0)
        else:
            lista["lotes"], lista["saldo_t"] = 0, 0.0
        n_itens = self._filhas["mae"].value_counts() if self._filhas is not None else {}
        lista["itens"] = lista["mae"].map(n_itens).fillna(0).astype(int)
        return lista

    def _filtrar(self) -> None:
        lista = self._lista()
        if self.so_estoque.isChecked() and self._estoque is not None:
            lista = lista[lista["lotes"] > 0]
        termo = _simples(self.busca.text()).strip()
        if termo:
            alvo = (lista["mae"] + " " + lista["descricao"]).map(_simples)
            lista = lista[alvo.str.contains(termo, regex=False)]
        self.modelo_maes.definir(lista.sort_values("saldo_t", ascending=False))

    def _escolher(self, indice) -> None:
        self.mostrar(self.modelo_maes.valor(indice.row(), "mae"))

    def mostrar(self, codigo: str) -> None:
        if self._maes is None:
            return
        linha = self._maes[self._maes["mae"] == codigo]
        descricao = linha.iloc[0]["descricao"] if not linha.empty else ""
        self.titulo_mae.setText(f"{codigo} · {descricao}")
        if self._estoque is not None:
            lotes = lotes_da_mae(codigo, self._estoque)
            r = resumo_da_mae(lotes)
            self.modelo_lotes.definir(lotes)
            texto = (f"{r['lotes']} lotes · {r['saldo_t']:.1f} t".replace(".", ",")
                     + (f" · {r['parados_lotes']} parados há mais de {limite_aviso_dias()} dias "
                        f"({r['parados_t']:.1f} t)".replace(".", ",") if r["parados_lotes"] else ""))
        else:
            texto = "Estoque não carregado"
        itens = itens_da_mae(codigo, self._maes, self._filhas) if self._filhas is not None else None
        if itens is not None:
            self.modelo_itens.definir(itens)
            texto += f" · {int(itens['cabe'].sum())} de {len(itens)} itens cabem"
        self.resumo.setText(texto)
        self.resumo.setAlignment(Qt.AlignLeft)
