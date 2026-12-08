"""Tela 'E-mail': plano organizado, salvo com versão e aberto como rascunho no Outlook."""

import json
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from planos.dados.planos import ConflitoDeEdicao, RepositorioPlanos
from planos.regras import email as montagem


def _lista(texto: str) -> list[str]:
    return [p.strip() for p in texto.replace(";", ",").split(",") if p.strip()]


class PaginaEmail(QWidget):
    def __init__(self, pasta: Path | None, obter_plano):
        super().__init__()
        self._pasta = pasta
        self._obter_plano = obter_plano  # função que devolve o plano estruturado (ou None)
        self._repo = RepositorioPlanos(pasta / "planos") if pasta else None
        self._registro: dict | None = None  # último salvo (id, versão, status)
        self.abrir_arquivo = self._abrir_no_windows

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(12)

        self.previa = QTextBrowser()
        raiz.addWidget(self.previa, 3)

        lado = QVBoxLayout()
        cartao = QFrame()
        cartao.setObjectName("cartao")
        form = QFormLayout(cartao)
        self.para = QLineEdit()
        self.para.setPlaceholderText("e-mails separados por vírgula")
        self.cc = QLineEdit()
        self.cc.setPlaceholderText("e-mails separados por vírgula")
        self.of = QLineEdit()
        self.of.setPlaceholderText("a definir")
        self.observacoes = QPlainTextEdit()
        self.observacoes.setPlaceholderText("Tolerâncias, instruções de corte, avisos ao PCP")
        self.observacoes.setFixedHeight(110)
        form.addRow("Para", self.para)
        form.addRow("Cc", self.cc)
        form.addRow("OF", self.of)
        form.addRow("Observações", self.observacoes)
        lado.addWidget(cartao)

        status = QFrame()
        status.setObjectName("cartao")
        sx = QVBoxLayout(status)
        self.status = QLabel("Sem plano salvo")
        self.status.setObjectName("kpi_valor")
        self.detalhe = QLabel("Quem monta e aprova é o diretor comercial. O PCP recebe o e-mail pronto.")
        self.detalhe.setObjectName("kpi_rotulo")
        self.detalhe.setWordWrap(True)
        sx.addWidget(self.status)
        sx.addWidget(self.detalhe)
        lado.addWidget(status)

        linha = QHBoxLayout()
        self.botao = QPushButton("CRIAR RASCUNHO NO OUTLOOK")
        self.botao.setObjectName("principal")
        self.botao.setCursor(Qt.PointingHandCursor)
        self.retorno = QLabel("")
        self.retorno.setWordWrap(True)
        linha.addWidget(self.botao)
        linha.addWidget(self.retorno, 1)
        lado.addLayout(linha)
        self.enviado = QPushButton("Marcar como enviado")
        self.enviado.setObjectName("secundario")
        self.enviado.setCursor(Qt.PointingHandCursor)
        self.enviado.setEnabled(False)
        lado.addWidget(self.enviado, alignment=Qt.AlignLeft)
        lado.addStretch()
        raiz.addLayout(lado, 2)

        self._carregar_config()
        self.para.textChanged.connect(self.atualizar)
        self.of.textChanged.connect(self.atualizar)
        self.observacoes.textChanged.connect(self.atualizar)
        self.botao.clicked.connect(self.criar_rascunho)
        self.enviado.clicked.connect(self.marcar_enviado)

    # ---- configuração (destinatários habituais)
    def _arquivo_config(self) -> Path | None:
        return self._pasta / "config.json" if self._pasta else None

    def _carregar_config(self) -> None:
        arq = self._arquivo_config()
        if arq and arq.exists():
            try:
                cfg = json.loads(arq.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return
            self.para.setText(", ".join(cfg.get("para", [])))
            self.cc.setText(", ".join(cfg.get("cc", [])))

    def _guardar_config(self) -> None:
        arq = self._arquivo_config()
        if arq:
            arq.write_text(json.dumps({"para": _lista(self.para.text()), "cc": _lista(self.cc.text())},
                                      ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- plano
    def plano(self) -> dict | None:
        base = self._obter_plano()
        if base is None:
            return None
        return {**base, "of": self.of.text().strip(), "observacoes": self.observacoes.toPlainText().strip()}

    def atualizar(self) -> None:
        plano = self.plano()
        self.botao.setEnabled(plano is not None and self._repo is not None)
        if plano is None:
            self.previa.setHtml("<p style='color:#6b7280'>Monte um plano válido na tela <b>Plano de corte</b> "
                                "(com peso, faixas e sem erros) para ver o e-mail aqui.</p>")
            return
        cab = f"<p><b>Assunto:</b> {montagem.assunto(plano)}</p><hr>"
        self.previa.setHtml(cab + montagem.html(plano))

    def _mostrar_status(self) -> None:
        r = self._registro
        if not r:
            self.status.setText("Sem plano salvo")
            self.enviado.setEnabled(False)
            return
        self.status.setText(r["status"])
        self.detalhe.setText(f"Versão {r['versao']} · salvo por {r['salvo_por']} em {r['salvo_em'].replace('T', ' ')}")
        self.enviado.setEnabled(r["status"] != "Enviado")

    def _retorno(self, ok: bool | None, texto: str) -> None:
        cor = {True: "#43a047", False: "#c62828", None: "#6b7280"}[ok]
        icone = {True: "✔ ", False: "✖ ", None: "⏳ "}[ok]
        self.retorno.setText(f'<span style="color:{cor}"><b>{icone}{texto}</b></span>')
        self.retorno.setTextFormat(Qt.RichText)

    def criar_rascunho(self) -> None:
        plano = self.plano()
        if plano is None or self._repo is None:
            return
        self._retorno(None, "Salvando...")
        try:
            id_plano = self._registro["id"] if self._registro else None
            versao = self._registro["versao"] if self._registro else 0
            try:
                self._registro = self._repo.salvar(plano, id_plano, versao)
            except ConflitoDeEdicao as conflito:
                if not self._resolver_conflito(conflito.atual):
                    self._retorno(False, "Não salvou: outra pessoa alterou este plano.")
                    return
                self._registro = self._repo.salvar(plano, id_plano, versao, forcar=True)
            self._guardar_config()
            arquivo = self._repo.pasta / f"{self._registro['id']}.eml"
            arquivo.write_bytes(montagem.rascunho_eml(plano, _lista(self.para.text()), _lista(self.cc.text())))
            self.abrir_arquivo(arquivo)
        except Exception as erro:  # noqa: BLE001 - nunca deixa o "salvando" girando
            self._retorno(False, f"Não salvou: {erro}")
            return
        self._mostrar_status()
        self._retorno(True, "Plano salvo e rascunho aberto no Outlook")

    def _resolver_conflito(self, atual: dict) -> bool:
        caixa = QMessageBox(self)
        caixa.setWindowTitle("Plano alterado")
        caixa.setText(f"{atual['salvo_por']} salvou este plano em {atual['salvo_em'].replace('T', ' ')} "
                      f"(versão {atual['versao']}).")
        ver = caixa.addButton("Ver o que foi salvo", QMessageBox.ActionRole)
        por_cima = caixa.addButton("Salvar o meu por cima", QMessageBox.DestructiveRole)
        caixa.addButton("Voltar", QMessageBox.RejectRole)
        caixa.exec()
        if caixa.clickedButton() is ver:
            self.previa.setHtml(montagem.html({**atual, "of": atual.get("of", ""),
                                               "observacoes": atual.get("observacoes", "")}))
            return False
        return caixa.clickedButton() is por_cima

    def marcar_enviado(self) -> None:
        if not (self._repo and self._registro):
            return
        try:
            self._registro = self._repo.marcar_enviado(self._registro["id"])
        except Exception as erro:  # noqa: BLE001 - erro inesperado vira aviso na tela
            self._retorno(False, f"Não marcou: {erro}")
            return
        self._mostrar_status()
        self._retorno(True, "Marcado como enviado")

    @staticmethod
    def _abrir_no_windows(arquivo: Path) -> None:
        if hasattr(os, "startfile"):
            os.startfile(arquivo)
