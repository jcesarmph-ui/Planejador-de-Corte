"""Tela 'Quadro': o que antes era papel colado na parede. Três colunas: A cortar, Em corte, Cortados."""

import os
from datetime import datetime, timedelta
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from planos.dados.planos import RepositorioPlanos
from planos.interface.desenho import DesenhoFaixas
from planos.interface.folha import gerar_pdf
from planos.interface.pagina_plano import _br
from planos.regras.plano import Faixa, Preparacao, calcular_preparacao
from planos.regras.premissas import limite_aviso_dias

DIAS_CORTADOS_VISIVEIS = 7
COLUNAS = [("A cortar", "Enviado"), ("Em corte", "Em corte"), ("Cortados", "Cortado")]


def resultado_da_preparacao(plano: dict, prep: dict):
    faixas = [Faixa(f["largura_mm"], f["kg_max_rolo"], f["item"], f["sobra"]) for f in prep["faixas"]]
    return calcular_preparacao(plano["largura_mm"], Preparacao(prep["peso_kg"], faixas))


def _quando(iso: str | None) -> str:
    if not iso:
        return ""
    t = datetime.fromisoformat(iso)
    return t.strftime("%H:%M") if t.date() == datetime.now().date() else t.strftime("%d/%m %H:%M")


class CartaoPlano(QFrame):
    iniciar = Signal(str)
    cortar = Signal(str)
    imprimir = Signal(str)

    def __init__(self, plano: dict, parede: bool):
        super().__init__()
        self.setObjectName("cartao")
        id_ = plano["id"]
        corpo = QVBoxLayout(self)
        corpo.setSpacing(4)
        grande = 20 if parede else 15
        topo = QHBoxLayout()
        titulo = QLabel(f"Lote {plano['lote']}")
        titulo.setStyleSheet(f"font-size:{grande + 4}pt;font-weight:bold;")
        peso = QLabel(f"{_br(plano['peso_total_kg'], 0)} kg")
        peso.setStyleSheet(f"font-size:{grande}pt;font-weight:bold;")
        topo.addWidget(titulo, 1)
        topo.addWidget(peso)
        corpo.addLayout(topo)

        local = QLabel(f"Local {plano.get('local') or '-'}  ·  Bobina {plano['codigo']}"
                       + (f"  ·  {plano['of']}" if plano.get("of") else ""))
        local.setStyleSheet(f"font-size:{grande - 2}pt;")
        corpo.addWidget(local)
        dias = plano.get("dias_estoque")
        if dias is not None and dias > limite_aviso_dias():
            aviso = QLabel(f"Lote parado há {dias} dias: cortar primeiro")
            aviso.setObjectName("kpi_aviso")
            corpo.addWidget(aviso)

        for prep in plano["preparacoes"][:2]:
            desenho = DesenhoFaixas()
            desenho.setMinimumHeight(44 if not parede else 60)
            desenho.definir(plano["largura_mm"], resultado_da_preparacao(plano, prep))
            corpo.addWidget(desenho)
        if len(plano["preparacoes"]) > 2:
            mais = QLabel(f"+ {len(plano['preparacoes']) - 2} preparação(ões) na folha")
            mais.setObjectName("dica")
            corpo.addWidget(mais)

        itens = sorted({f["item"] for p in plano["preparacoes"] for f in p["faixas"] if f["item"]})
        passadas = max((f["passadas"] for p in plano["preparacoes"] for f in p["faixas"]), default=1)
        info = QLabel("Itens: " + (", ".join(itens) or "-") + (f"  ·  até {passadas} passadas" if passadas > 1 else ""))
        info.setWordWrap(True)
        info.setStyleSheet(f"font-size:{grande - 3}pt;")
        corpo.addWidget(info)

        historico = [f"Enviado por {plano['salvo_por']}" if plano["status"] == "Enviado" else ""]
        if plano.get("em_corte_em"):
            historico.append(f"Iniciado por {plano['em_corte_por']} às {_quando(plano['em_corte_em'])}")
        if plano.get("cortado_em"):
            historico.append(f"Cortado por {plano['cortado_por']} em {_quando(plano['cortado_em'])}")
        rodape = QLabel(" · ".join(h for h in historico if h))
        rodape.setObjectName("dica")
        rodape.setWordWrap(True)
        corpo.addWidget(rodape)

        self.botoes = []
        if not parede:  # na TV da parede não tem botão: só se olha
            linha = QHBoxLayout()
            if plano["status"] == "Enviado":
                b = QPushButton("INICIAR CORTE")
                b.setObjectName("principal")
                b.clicked.connect(lambda: self.iniciar.emit(id_))
                linha.addWidget(b)
                self.botoes.append(b)
            if plano["status"] == "Em corte":
                b = QPushButton("MARCAR CORTADO")
                b.setObjectName("principal")
                b.clicked.connect(lambda: self.cortar.emit(id_))
                linha.addWidget(b)
                self.botoes.append(b)
            p = QPushButton("Imprimir folha")
            p.setObjectName("secundario")
            p.clicked.connect(lambda: self.imprimir.emit(id_))
            linha.addWidget(p)
            linha.addStretch()
            self.botoes.append(p)
            for b in self.botoes:
                b.setCursor(Qt.PointingHandCursor)
            corpo.addLayout(linha)


class PaginaQuadro(QWidget):
    parede_alternada = Signal(bool)

    def __init__(self, pasta: Path | None):
        super().__init__()
        self._pasta = pasta
        self._repo = RepositorioPlanos(pasta / "planos") if pasta else None
        self._assinatura = None
        self.parede = False
        self.abrir_arquivo = self._abrir_no_windows
        self.colunas: dict[str, QVBoxLayout] = {}
        self.titulos: dict[str, QLabel] = {}

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(8)
        topo = QHBoxLayout()
        self.resumo = QLabel("")
        self.resumo.setObjectName("dica")
        self.botao_parede = QPushButton("Modo parede")
        self.botao_parede.setObjectName("secundario")
        self.botao_parede.setCursor(Qt.PointingHandCursor)
        self.botao_parede.setToolTip("Tela cheia só para olhar (TV no chão de fábrica). Esc sai.")
        topo.addWidget(self.resumo, 1)
        topo.addWidget(self.botao_parede)
        raiz.addLayout(topo)
        self.retorno = QLabel("")
        self.retorno.setTextFormat(Qt.RichText)
        raiz.addWidget(self.retorno)

        faixa = QHBoxLayout()
        faixa.setSpacing(12)
        for nome, status in COLUNAS:
            lado = QVBoxLayout()
            tit = QLabel(nome.upper())
            tit.setAlignment(Qt.AlignCenter)
            tit.setStyleSheet("font-weight:bold;letter-spacing:2px;background:#1f3d2f;color:#ffffff;"
                              "border-radius:6px;padding:6px;")
            self.titulos[status] = tit
            rolagem = QScrollArea()
            rolagem.setWidgetResizable(True)
            rolagem.setFrameShape(QFrame.NoFrame)
            miolo = QWidget()
            col = QVBoxLayout(miolo)
            col.setContentsMargins(0, 0, 0, 0)
            col.addStretch()
            rolagem.setWidget(miolo)
            self.colunas[status] = col
            lado.addWidget(tit)
            lado.addWidget(rolagem, 1)
            faixa.addLayout(lado, 1)
        raiz.addLayout(faixa, 1)

        self.botao_parede.clicked.connect(lambda: self.definir_parede(not self.parede))

    def definir_parede(self, ligado: bool) -> None:
        self.parede = ligado
        self.botao_parede.setText("Sair do modo parede" if ligado else "Modo parede")
        self._assinatura = None
        self.atualizar()
        self.parede_alternada.emit(ligado)

    def atualizar(self) -> None:
        planos = self._repo.listar() if self._repo else []
        limite = datetime.now() - timedelta(days=DIAS_CORTADOS_VISIVEIS)
        visiveis = [p for p in planos if p["status"] in ("Enviado", "Em corte")
                    or (p["status"] == "Cortado" and datetime.fromisoformat(p["cortado_em"]) >= limite)]
        assinatura = (self.parede, tuple((p["id"], p["versao"]) for p in visiveis),
                      tuple(p["id"] for p in planos if p["status"] == "Rascunho"))
        if assinatura == self._assinatura:
            return  # nada mudou: não redesenha (evita piscar na TV)
        self._assinatura = assinatura
        for status, col in self.colunas.items():
            while col.count() > 1:
                item = col.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            doc = [p for p in visiveis if p["status"] == status]
            if status == "Cortado":
                doc.sort(key=lambda p: p["cortado_em"], reverse=True)
            else:
                doc.sort(key=lambda p: p["salvo_em"])  # mais antigo primeiro: fila
            for p in doc:
                cartao = CartaoPlano(p, self.parede)
                cartao.iniciar.connect(lambda i: self._marcar(i, "Em corte"))
                cartao.cortar.connect(lambda i: self._marcar(i, "Cortado"))
                cartao.imprimir.connect(self._imprimir)
                col.insertWidget(col.count() - 1, cartao)
            nome = next(n for n, s in COLUNAS if s == status)
            self.titulos[status].setText(f"{nome.upper()}  ({len(doc)})")
        rascunhos = sum(1 for p in planos if p["status"] == "Rascunho")
        self.resumo.setText(f"{rascunhos} rascunho(s) ainda não enviados não aparecem aqui."
                            if rascunhos else "Quadro atualizado sozinho a cada 30 segundos.")

    def _marcar(self, id_plano: str, status: str) -> None:
        try:
            self._repo.marcar(id_plano, status)
        except Exception as erro:  # noqa: BLE001 - erro inesperado vira aviso na tela
            self.retorno.setText(f'<span style="color:#c62828"><b>✖ Não marcou: {erro}</b></span>')
            return
        self.retorno.setText("")
        self.atualizar()

    def _imprimir(self, id_plano: str) -> None:
        try:
            plano = self._repo.carregar(id_plano)
            arquivo = gerar_pdf(plano, self._repo.pasta / f"{id_plano}.pdf")
            self.abrir_arquivo(arquivo)
        except Exception as erro:  # noqa: BLE001 - erro inesperado vira aviso na tela
            self.retorno.setText(f'<span style="color:#c62828"><b>✖ Não gerou a folha: {erro}</b></span>')
            return
        self.retorno.setText('<span style="color:#43a047"><b>✔ Folha aberta para imprimir</b></span>')

    @staticmethod
    def _abrir_no_windows(arquivo: Path) -> None:
        if hasattr(os, "startfile"):
            os.startfile(arquivo)
