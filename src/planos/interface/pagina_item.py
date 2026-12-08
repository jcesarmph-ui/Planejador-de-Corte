"""Tela 'Item novo': cadastro do item e da receita de corte (feito uma vez)."""

from pathlib import Path

import pandas as pd
from PySide6.QtCore import QStringListModel, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from planos.dados.planos import ConflitoDeEdicao, RepositorioItens
from planos.interface.componentes import FiltroRodaDoMouse
from planos.interface.pagina_plano import CartaoPreparacao, _spin
from planos.regras.item import TIPOS, receita_vazia, validar_item
from planos.regras.padronizacao import grafia_conhecida, parecidos
from planos.regras.plano import Preparacao, calcular_preparacao


class CampoNome(QLineEdit):
    """Campo de nome que se repete: sugere os já usados e avisa quando o nome é novo."""

    def __init__(self, aviso: QLabel):
        super().__init__()
        self._aviso = aviso
        self._conhecidos: list[str] = []
        self._completer = QCompleter([], self)
        self._completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchContains)  # contém em qualquer parte
        self._completer.popup().setObjectName("sugestoes")
        self.setCompleter(self._completer)
        self.textChanged.connect(self._avisar)
        aviso.setObjectName("kpi_aviso")
        aviso.setVisible(False)

    def definir_conhecidos(self, nomes: list[str]) -> None:
        self._conhecidos = sorted({n for n in nomes if n})
        self._completer.setModel(QStringListModel(self._conhecidos, self._completer))
        self._avisar()

    def e_novo(self) -> bool:
        t = self.text().strip()
        return bool(t) and grafia_conhecida(t, self._conhecidos) is None

    def _avisar(self) -> None:
        t = self.text().strip()
        if not t or not self._conhecidos or not self.e_novo():
            self._aviso.setVisible(False)
            return
        iguais = parecidos(t, self._conhecidos)
        self._aviso.setText("Nome novo" + (f" · parece com: {', '.join(iguais)}" if iguais else ""))
        self._aviso.setVisible(True)


class PaginaItem(QWidget):
    salvo = Signal()  # um item foi salvo (a tela do plano atualiza a lista de receitas)

    def __init__(self, pasta: Path | None):
        super().__init__()
        self._repo = RepositorioItens(pasta / "itens") if pasta else None
        self._filtro = FiltroRodaDoMouse(self)
        self._maes = pd.DataFrame(columns=["mae", "largura_mm"])
        self._nnos: set[str] = set()
        self._registro: dict | None = None
        self.cartoes: list[CartaoPreparacao] = []

        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(12)

        # ---- coluna da identificação
        esq = QVBoxLayout()
        ident = QFrame()
        ident.setObjectName("cartao")
        g = QGridLayout(ident)
        self.aviso_cliente, self.aviso_material = QLabel(), QLabel()
        self.nno = QLineEdit()
        self.cod_cliente = QLineEdit()
        self.cod_cliente.setPlaceholderText("mesmo do N.Nº se vier sem código")
        self.cliente = CampoNome(self.aviso_cliente)
        self.material = CampoNome(self.aviso_material)
        self.tipo = QComboBox()
        self.tipo.addItems(TIPOS)
        self.tipo.installEventFilter(self._filtro)
        self.mae = QComboBox()
        self.mae.setEditable(True)
        self.mae.installEventFilter(self._filtro)
        self.espessura = _spin(" mm", 50, 3, self._filtro)
        self.largura = _spin(" mm", 5000, 2, self._filtro)
        self.peso_rolo = _spin(" kg", 50000, 0, self._filtro)
        campos = [("N.Nº (nosso número)", self.nno), ("Cód. cliente (parceiro)", self.cod_cliente),
                  ("Cliente", self.cliente), ("Tipo", self.tipo), ("Espessura", self.espessura),
                  ("Largura", self.largura), ("Material", self.material), ("Bobina mãe", self.mae),
                  ("Peso máx. do rolo", self.peso_rolo)]
        for i, (rot, w) in enumerate(campos):
            g.addWidget(QLabel(rot), i * 2, 0)
            g.addWidget(w, i * 2, 1)
            if w is self.cliente:
                g.addWidget(self.aviso_cliente, i * 2 + 1, 1)
            if w is self.material:
                g.addWidget(self.aviso_material, i * 2 + 1, 1)
        esq.addWidget(ident)

        instr = QFrame()
        instr.setObjectName("cartao")
        ix = QVBoxLayout(instr)
        t = QLabel("Instruções do cliente")
        t.setObjectName("kpi_valor")
        self.corte_direto = QCheckBox("Corte direto, sem parada")
        self.sem_refilo = QCheckBox("Sem refilo")
        self.passadas_fixas = QCheckBox("Passadas fixas")
        self.tol_largura = _spin(" mm", 5, 2, self._filtro)
        self.tol_largura.setValue(0.2)
        linha_tol = QHBoxLayout()
        linha_tol.addWidget(QLabel("Tolerância de largura ±"))
        linha_tol.addWidget(self.tol_largura)
        linha_tol.addStretch()
        for w in (t, self.corte_direto, self.sem_refilo, self.passadas_fixas):
            ix.addWidget(w)
        ix.addLayout(linha_tol)
        esq.addWidget(instr)
        esq.addStretch()
        raiz.addLayout(esq, 2)

        # ---- coluna da receita
        dir_ = QVBoxLayout()
        abrir = QHBoxLayout()
        self.salvos = QComboBox()
        self.salvos.installEventFilter(self._filtro)
        self.botao_abrir = QPushButton("Abrir item salvo")
        self.botao_abrir.setObjectName("secundario")
        self.botao_novo = QPushButton("Novo item")
        self.botao_novo.setObjectName("secundario")
        for b in (self.botao_abrir, self.botao_novo):
            b.setCursor(Qt.PointingHandCursor)
        abrir.addWidget(self.salvos, 1)
        abrir.addWidget(self.botao_abrir)
        abrir.addWidget(self.botao_novo)
        dir_.addLayout(abrir)
        rolagem = QScrollArea()
        rolagem.setWidgetResizable(True)
        rolagem.setFrameShape(QFrame.NoFrame)
        miolo = QWidget()
        self.lista = QVBoxLayout(miolo)
        self.lista.setContentsMargins(0, 0, 0, 0)
        self.lista.addStretch()
        rolagem.setWidget(miolo)
        dir_.addWidget(rolagem, 1)
        self.nova_prep = QPushButton("Adicionar preparação")
        self.nova_prep.setObjectName("secundario")
        self.nova_prep.setCursor(Qt.PointingHandCursor)
        rodape = QHBoxLayout()
        self.botao_salvar = QPushButton("SALVAR ITEM")
        self.botao_salvar.setObjectName("principal")
        self.botao_salvar.setCursor(Qt.PointingHandCursor)
        self.retorno = QLabel("")
        self.retorno.setWordWrap(True)
        self.retorno.setTextFormat(Qt.RichText)
        rodape.addWidget(self.nova_prep)
        rodape.addWidget(self.botao_salvar)
        rodape.addWidget(self.retorno, 1)
        dir_.addLayout(rodape)
        raiz.addLayout(dir_, 3)

        self.nova_prep.clicked.connect(lambda: self.adicionar_preparacao())
        self.botao_salvar.clicked.connect(self.salvar)
        self.botao_abrir.clicked.connect(self._abrir_escolhido)
        self.botao_novo.clicked.connect(self.limpar)
        self.mae.currentTextChanged.connect(self._recalcular)
        self.adicionar_preparacao()

    # ---- dados de apoio
    def definir_catalogo(self, maes: pd.DataFrame | None, filhas: pd.DataFrame | None) -> None:
        if maes is not None:
            self._maes = maes
            atual = self.mae.currentText()
            self.mae.clear()
            self.mae.addItems(list(maes["mae"]))
            self.mae.setCurrentText(atual)
            self.material.definir_conhecidos(list(maes["classificacao"]) + list(maes["especificacao"]))
        if filhas is not None:
            self._nnos |= set(filhas["nno"])
            self.cliente.definir_conhecidos(list(filhas["cliente"]))
            self.material.definir_conhecidos(self.material._conhecidos + list(filhas["material"]))
        self.atualizar_salvos()

    def atualizar_salvos(self) -> None:
        self.salvos.clear()
        if self._repo:
            for it in self._repo.listar():
                self.salvos.addItem(f"{it['nno']} · {it['cliente']} · v{it['versao']}", it["id"])

    def _largura_mae(self) -> float | None:
        achada = self._maes[self._maes["mae"] == self.mae.currentText().strip()]
        if achada.empty or pd.isna(achada.iloc[0]["largura_mm"]):
            return None
        return float(achada.iloc[0]["largura_mm"])

    # ---- receita
    def adicionar_preparacao(self) -> CartaoPreparacao:
        c = CartaoPreparacao(len(self.cartoes) + 1, self._filtro)
        c.peso.setSpecialValueText("saldo do lote")
        c.mudou.connect(self._recalcular)
        c.remover.connect(self._tirar_preparacao)
        self.cartoes.append(c)
        self.lista.insertWidget(self.lista.count() - 1, c)
        return c

    def _tirar_preparacao(self, c) -> None:
        self.cartoes.remove(c)
        c.setParent(None)
        c.deleteLater()
        for i, x in enumerate(self.cartoes, 1):
            x.titulo.setText(f"Preparação {i}")
        self._recalcular()

    def _recalcular(self) -> None:
        largura = self._largura_mae()
        for c in self.cartoes:
            if not largura:
                c.rodape.setText("Escolha uma bobina mãe do catálogo para conferir as larguras.")
                c.desenho.definir(0, None)
                continue
            prep = Preparacao(c.peso.value() or 1000.0, [x.faixa() for x in c.linhas])
            res = calcular_preparacao(largura, prep)
            c.desenho.definir(largura, res if res.faixas else None)
            for linha in c.linhas:
                linha.resultado.setText("")
            erros = [e for e in res.erros if "peso" not in e.lower()]
            partes = [f"Refilo: {res.refilo_mm:.1f} mm".replace(".", ",")] if res.faixas and res.refilo_mm >= 0 else []
            partes += [f'<span style="color:#c62828"><b>{e}</b></span>' for e in erros]
            c.rodape.setText(" · ".join(partes))

    # ---- item
    def item(self) -> dict:
        receita = receita_vazia()
        receita["instrucoes"] = {
            "corte_direto": self.corte_direto.isChecked(), "sem_refilo": self.sem_refilo.isChecked(),
            "tol_largura_mm": self.tol_largura.value(), "passadas_fixas": self.passadas_fixas.isChecked()}
        for c in self.cartoes:
            receita["preparacoes"].append({"peso_kg": c.peso.value() or None, "faixas": [
                {"largura_mm": f.largura_mm, "kg_max_rolo": f.kg_max_rolo, "item": f.item, "sobra": f.sobra}
                for f in (x.faixa() for x in c.linhas)]})
        return {
            "nno": self.nno.text().strip(), "cod_cliente": self.cod_cliente.text().strip() or self.nno.text().strip(),
            "cliente": self.cliente.text().strip(), "tipo": self.tipo.currentText(),
            "espessura_mm": self.espessura.value(), "largura_mm": self.largura.value() or None,
            "material": self.material.text().strip(), "mae": self.mae.currentText().strip(),
            "peso_max_rolo_kg": self.peso_rolo.value() or None, "receita": receita}

    def _retorno(self, ok: bool | None, texto: str) -> None:
        cor = {True: "#43a047", False: "#c62828", None: "#6b7280"}[ok]
        icone = {True: "✔ ", False: "✖ ", None: "⏳ "}[ok]
        self.retorno.setText(f'<span style="color:{cor}"><b>{icone}{texto}</b></span>')

    def salvar(self) -> None:
        if self._repo is None:
            return
        self._retorno(None, "Salvando...")
        item = self.item()
        e_novo = self._registro is None
        erros = validar_item(item, self._nnos | {i["nno"] for i in self._repo.listar()}, self._largura_mae(), e_novo)
        if erros:
            self._retorno(False, " ".join(erros))
            return
        for campo in (self.cliente, self.material):  # nunca deixar o mesmo nome virar dois
            conhecida = grafia_conhecida(campo.text(), campo._conhecidos)
            if conhecida:
                campo.setText(conhecida)
            elif not self._confirmar_nome_novo(campo):
                self._retorno(False, "Não salvou: escolha o nome da lista.")
                return
        item = self.item()
        try:
            try:
                self._registro = self._repo.salvar(
                    item, self._registro["id"] if self._registro else None,
                    self._registro["versao"] if self._registro else 0)
            except ConflitoDeEdicao as c:
                if not self._por_cima(c.atual):
                    self._retorno(False, "Não salvou: outra pessoa alterou este item.")
                    return
                self._registro = self._repo.salvar(item, c.atual["id"], c.atual["versao"], forcar=True)
        except Exception as erro:  # noqa: BLE001 - erro inesperado vira aviso na tela
            self._retorno(False, f"Não salvou: {erro}")
            return
        self._nnos.add(item["nno"])
        self.atualizar_salvos()
        self.salvo.emit()
        self._retorno(True, f"Item salvo (versão {self._registro['versao']})")

    def _confirmar_nome_novo(self, campo: CampoNome) -> bool:
        similares = parecidos(campo.text(), campo._conhecidos)
        if not campo._conhecidos:
            return True
        caixa = QMessageBox(self)
        caixa.setWindowTitle("Nome novo")
        caixa.setText(f"“{campo.text()}” ainda não existe."
                      + (f" Parece com: {', '.join(similares)}." if similares else ""))
        criar = caixa.addButton("Criar novo", QMessageBox.AcceptRole)
        caixa.addButton("Voltar e escolher da lista", QMessageBox.RejectRole)
        caixa.exec()
        return caixa.clickedButton() is criar

    def _por_cima(self, atual: dict) -> bool:
        caixa = QMessageBox(self)
        caixa.setWindowTitle("Item alterado")
        caixa.setText(f"{atual['salvo_por']} salvou este item em {atual['salvo_em'].replace('T', ' ')} "
                      f"(versão {atual['versao']}).")
        caixa.addButton("Ver o que foi salvo", QMessageBox.ActionRole)
        por_cima = caixa.addButton("Salvar o meu por cima", QMessageBox.DestructiveRole)
        caixa.addButton("Voltar", QMessageBox.RejectRole)
        caixa.exec()
        return caixa.clickedButton() is por_cima

    # ---- abrir / limpar
    def limpar(self) -> None:
        self._registro = None
        for w in (self.nno, self.cod_cliente, self.cliente, self.material):
            w.clear()
        self.espessura.setValue(0)
        self.largura.setValue(0)
        self.peso_rolo.setValue(0)
        self.mae.setCurrentText("")
        for c in list(self.cartoes):
            self._tirar_preparacao(c)
        self.adicionar_preparacao()
        self.retorno.setText("")

    def _abrir_escolhido(self) -> None:
        if self._repo and self.salvos.currentData():
            self.abrir(self._repo.carregar(self.salvos.currentData()))

    def abrir(self, it: dict) -> None:
        self.limpar()
        self._registro = it
        self.nno.setText(it["nno"])
        self.cod_cliente.setText(it.get("cod_cliente", ""))
        self.cliente.setText(it["cliente"])
        self.material.setText(it["material"])
        self.tipo.setCurrentText(it.get("tipo", TIPOS[0]))
        self.mae.setCurrentText(it["mae"])
        self.espessura.setValue(it["espessura_mm"])
        self.largura.setValue(it.get("largura_mm") or 0)
        self.peso_rolo.setValue(it.get("peso_max_rolo_kg") or 0)
        ins = it["receita"]["instrucoes"]
        self.corte_direto.setChecked(ins["corte_direto"])
        self.sem_refilo.setChecked(ins["sem_refilo"])
        self.passadas_fixas.setChecked(ins["passadas_fixas"])
        self.tol_largura.setValue(ins["tol_largura_mm"])
        for c in list(self.cartoes):
            self._tirar_preparacao(c)
        for p in it["receita"]["preparacoes"]:
            c = self.adicionar_preparacao()
            c.peso.setValue(p.get("peso_kg") or 0)
            for f in p["faixas"]:
                linha = c.adicionar_faixa()
                linha.largura.setValue(f["largura_mm"])
                linha.kg_max.setValue(f.get("kg_max_rolo") or 0)
                linha.item.setText(f.get("item", ""))
                linha.sobra.setChecked(bool(f.get("sobra")))
        self._recalcular()

