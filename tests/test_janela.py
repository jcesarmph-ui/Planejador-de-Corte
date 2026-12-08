import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from planos.interface.estilo import folha_de_estilo
from planos.interface.janela import JanelaPrincipal

CSV = (
    '"lote","codigo","tipo","espessura_mm","largura_mm","entrada_kg","saldo_kg","data","local","fornecedor"\n'
    '"L1","20-01-001","bobina mãe",1.2,1200,5000,4000,2020-01-01,"A-01","Forn Alfa"\n'
    '"L2","SB-001","sobra",1.2,40,100,80,2020-06-01,"B-02","Forn Beta"\n'
)


def test_janela_mostra_estoque_e_filtra(tmp_path):
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(folha_de_estilo())
    arquivo = tmp_path / "e.csv"
    arquivo.write_text(CSV, encoding="utf-8")
    janela = JanelaPrincipal(arquivo)
    assert janela.modelo.rowCount() == 2
    assert janela.tipo.count() == 3  # todos + bobina mãe + sobra
    janela.busca.setText("beta")
    assert janela.modelo.rowCount() == 1
    assert janela.kpi_parados.valor.text() == "1"


def test_arquivo_ruim_mostra_erro(tmp_path):
    QApplication.instance() or QApplication([])
    arquivo = tmp_path / "x.csv"
    arquivo.write_text("a,b\n1,2\n", encoding="utf-8")
    janela = JanelaPrincipal(arquivo)
    assert not janela.aviso.isHidden()
    assert "Colunas ausentes" in janela.aviso.text()


def test_pagina_maes_mostra_lotes_e_itens(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV.replace("20-01-001", "20-01-007"), encoding="utf-8")
    (tmp_path / "maes.csv").write_text(
        '"mae","descricao","classificacao","espessura_mm","largura_mm","especificacao"\n'
        '"20-01-007","1,2 X 1200","SAE",1.2,1200,"SAE"\n', encoding="utf-8")
    (tmp_path / "filhas.csv").write_text(
        '"cod_cliente","nno","espessura_mm","esp_min","esp_max","largura_mm","larg_min","larg_max",'
        '"tipo","mae","material","cliente","peso_max_rolo_kg"\n'
        '"A","A",1.2,1.1,1.3,600,600,610,"ROLO","20-01-007","SAE","Cli",450\n', encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    pagina = janela.pagina_maes
    assert pagina.modelo_maes.rowCount() == 1  # só com estoque
    pagina.mostrar("20-01-007")
    assert pagina.modelo_lotes.rowCount() == 1
    assert pagina.modelo_itens.rowCount() == 1
    assert "1 de 1 itens cabem" in pagina.resumo.text()


def test_pagina_plano_calcula(tmp_path):
    QApplication.instance() or QApplication([])
    arquivo = tmp_path / "e.csv"
    arquivo.write_text(CSV, encoding="utf-8")
    janela = JanelaPrincipal(arquivo)
    pagina = janela.pagina_plano
    assert pagina.combo.count() == 2  # bobina mãe + sobra, FIFO
    pagina.combo.setCurrentIndex(0)  # L1: 1200 mm, 4000 kg (o mais antigo)
    cartao = pagina.adicionar_preparacao()
    cartao.peso.setValue(1000)
    a = cartao.adicionar_faixa()
    a.largura.setValue(600)
    a.kg_max.setValue(400)
    b = cartao.adicionar_faixa()
    b.largura.setValue(500)
    assert pagina.resultado.erros == []
    assert "2 passada(s)" in a.resultado.text()
    assert "Refilo: 100,0 mm" in cartao.rodape.text()
    cartao.peso.setValue(9000)  # mais que o saldo do lote
    assert pagina.resultado.erros
    assert pagina.resumo.objectName() == "erro"


def test_sugestao_usa_lote_no_plano(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV.replace("20-01-001", "20-01-007"), encoding="utf-8")
    (tmp_path / "maes.csv").write_text(
        '"mae","descricao","classificacao","espessura_mm","largura_mm","especificacao"\n'
        '"20-01-007","1,2 X 1200","SAE",1.2,1200,"SAE"\n', encoding="utf-8")
    (tmp_path / "filhas.csv").write_text(
        '"cod_cliente","nno","espessura_mm","esp_min","esp_max","largura_mm","larg_min","larg_max",'
        '"tipo","mae","material","cliente","peso_max_rolo_kg"\n', encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    pagina = janela.pagina_sugestoes
    assert pagina.combo.count() == 1
    assert pagina.lote.text() == "Lote L1"
    assert "mais antigo" in pagina.porque.text()
    pagina.usar.click()
    assert janela.paginas.currentIndex() == 3
    assert janela.pagina_plano.lote_atual()["lote"] == "L1"


def test_email_cria_rascunho_e_marca_enviado(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV.replace("20-01-001", "20-01-007"), encoding="utf-8")
    (tmp_path / "maes.csv").write_text(
        '"mae","descricao","classificacao","espessura_mm","largura_mm","especificacao"\n'
        '"20-01-007","1,2 X 1200","SAE",1.2,1200,"SAE"\n', encoding="utf-8")
    (tmp_path / "filhas.csv").write_text(
        '"cod_cliente","nno","espessura_mm","esp_min","esp_max","largura_mm","larg_min","larg_max",'
        '"tipo","mae","material","cliente","peso_max_rolo_kg"\n', encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    email = janela.pagina_email
    abertos = []
    email.abrir_arquivo = abertos.append
    email.atualizar()
    assert not email.botao.isEnabled()  # ainda sem plano
    cartao = janela.pagina_plano.adicionar_preparacao()
    cartao.peso.setValue(1000)
    cartao.adicionar_faixa().largura.setValue(1200)
    email.para.setText("pcp@x.com")
    email.atualizar()
    assert email.botao.isEnabled()
    email.criar_rascunho()
    assert email.status.text() == "Rascunho" and len(abertos) == 1
    assert abertos[0].suffix == ".eml" and abertos[0].exists()
    assert "✔" in email.retorno.text()
    email.criar_rascunho()  # salvar de novo: versão 2
    assert "Versão 2" in email.detalhe.text()
    email.marcar_enviado()
    assert email.status.text() == "Enviado"
    assert (tmp_path / "config.json").exists()


def test_item_novo_salva_e_receita_vai_para_o_plano(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV.replace("20-01-001", "20-01-007"), encoding="utf-8")
    (tmp_path / "maes.csv").write_text(
        '"mae","descricao","classificacao","espessura_mm","largura_mm","especificacao"\n'
        '"20-01-007","1,2 X 1200","SAE","1.2","1200","SAE"\n', encoding="utf-8")
    (tmp_path / "filhas.csv").write_text(
        '"cod_cliente","nno","espessura_mm","esp_min","esp_max","largura_mm","larg_min","larg_max",'
        '"tipo","mae","material","cliente","peso_max_rolo_kg"\n'
        '"X","99-1","1.2","","","600","","","ROLO","20-01-007","SAE","Cliente Alfa",\n', encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    item = janela.pagina_item
    item.nno.setText("99-1500")
    item.cliente.setText("cliente alfa")  # grafia existente: deve virar "Cliente Alfa"
    item.material.setText("SAE")
    item.mae.setCurrentText("20-01-007")
    item.espessura.setValue(1.2)
    cartao = item.cartoes[0]
    cartao.peso.setValue(0)  # = saldo do lote
    linha = cartao.adicionar_faixa()
    linha.largura.setValue(600)
    linha.kg_max.setValue(400)
    item.salvar()
    assert "✔" in item.retorno.text(), item.retorno.text()
    assert item.cliente.text() == "Cliente Alfa"
    assert (tmp_path / "itens" / "99-1500.json").exists()
    item.salvar()  # mesmo item, versão 2
    assert "versão 2" in item.retorno.text()
    plano = janela.pagina_plano
    assert plano.receitas.count() == 1
    plano.aplicar_receita_escolhida()
    assert len(plano.cartoes) == 1 and plano.cartoes[0].peso.value() == 4000  # saldo do lote L1
    assert plano.resultado.erros == []
    item.limpar()
    item.nno.setText("99-1")  # já existe no catálogo
    item.salvar()
    assert "já existe" in item.retorno.text()


def test_demandas_sugere_combinacao_e_usa_no_plano(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV.replace("20-01-001", "20-01-007"), encoding="utf-8")
    (tmp_path / "maes.csv").write_text(
        '"mae","descricao","classificacao","espessura_mm","largura_mm","especificacao"\n'
        '"20-01-007","1,2 X 1200","SAE","1.2","1200","SAE"\n', encoding="utf-8")
    cab = ('"cod_cliente","nno","espessura_mm","esp_min","esp_max","largura_mm","larg_min","larg_max",'
           '"tipo","mae","material","cliente","peso_max_rolo_kg"\n')
    (tmp_path / "filhas.csv").write_text(cab + (
        '"A","62-1","1.2","1.1","1.3","600","","","ROLO","20-01-007","SAE","Cli A","400"\n'
        '"B","62-2","1.2","1.1","1.3","500","","","ROLO","20-01-007","SAE","Cli B",""\n'
        '"C","62-3","1.2","1.1","1.3","450","","","ROLO","20-01-007","SAE","Cli C",""\n'), encoding="utf-8")
    (tmp_path / "carteira.csv").write_text(
        "nno,cliente,kg,prazo\n62-1,Cli A,300,15/12/2026\n62-2,Cli B,200,\n62-3,Cli C,100,\n99-0,Fora,50,\n",
        encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    pagina = janela.pagina_demandas
    pagina.excesso.setValue(0)  # sem limite de excesso (a carteira do teste é pequena)
    pagina.carregar_carteira(tmp_path / "carteira.csv")
    assert pagina.titulo.text() == "2 pedido(s) em 1 passada"  # 600 + 500 = 1100 (melhor que 600+450)
    assert pagina.modelo.rowCount() == 3
    pagina.botao_usar.click()
    assert janela.paginas.currentIndex() == 3
    plano = janela.pagina_plano
    assert [x.item.text() for x in plano.cartoes[0].linhas] == ["62-1", "62-2"]
    assert plano.cartoes[0].peso.value() == 4000
    assert plano.resultado.erros == []


def test_controle_lista_planos_e_marca_cortado(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV, encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    email = janela.pagina_email
    email.abrir_arquivo = lambda a: None
    cartao = janela.pagina_plano.adicionar_preparacao()
    cartao.peso.setValue(1000)
    linha = cartao.adicionar_faixa()
    linha.largura.setValue(1200)
    linha.item.setText("62-025")
    email.of.setText("OF-9")
    email.criar_rascunho()
    controle = janela.pagina_controle
    janela._ir_para(7)
    assert controle.modelo.rowCount() == 1
    assert controle.modelo.valor(0, "status") == "Rascunho" and controle.modelo.valor(0, "itens") == "62-025"
    controle.tela.selectRow(0)
    controle._atualizar_botoes()
    assert controle.botao_enviado.isEnabled() and controle.botao_cortado.isEnabled()
    controle._marcar("Cortado")
    assert controle.modelo.valor(0, "status") == "Cortado"
    assert controle.k_abertos[1].text() == "0"
    controle.busca.setText("OF-9")
    assert controle.modelo.rowCount() == 1
    controle.busca.setText("inexistente")
    assert controle.modelo.rowCount() == 0


def test_tela_premissas_confirma_contesta_e_muda_valor(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV, encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    assert janela.alerta.isVisibleTo(janela) and "premissas a confirmar" in janela.alerta.text()
    assert not janela.pagina_demandas.aviso_premissas.isHidden()
    pagina = janela.pagina_premissas
    linha = pagina.linhas["limite_aviso_dias"]
    linha.valor.setValue(100)
    linha.concordo.click()  # confirma com o valor novo
    assert pagina.estados["limite_aviso_dias"]["situacao"] == "Confirmada"
    from planos.regras.premissas import limite_aviso_dias
    assert limite_aviso_dias() == 100
    assert "100 dias" in janela.kpi_parados.rotulo.text()
    # sem comentário não deixa contestar
    pagina.linhas["cabe"].nao.click()
    assert pagina.estados["cabe"]["situacao"] == "Pendente"
    pagina.linhas["cabe"].comentario.setText("considerar o material")
    pagina.linhas["cabe"].nao.click()
    assert pagina.estados["cabe"]["situacao"] == "Contestada"
    # a resposta fica gravada: outra janela já abre com o valor confirmado
    outra = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    assert outra.pagina_premissas.estados["limite_aviso_dias"]["por"]
    # confirmar todas as ligadas a uma tela esconde o aviso daquela tela
    for pid in ("passadas", "limite_aviso_dias"):
        pagina.linhas[pid].concordo.click()
    assert janela.pagina_plano.aviso_premissas.isHidden()


def test_quadro_fluxo_e_folha_pdf(tmp_path):
    QApplication.instance() or QApplication([])
    (tmp_path / "e.csv").write_text(CSV, encoding="utf-8")
    janela = JanelaPrincipal(tmp_path / "e.csv", tmp_path)
    email, quadro = janela.pagina_email, janela.pagina_quadro
    email.abrir_arquivo = lambda a: None
    abertos = []
    quadro.abrir_arquivo = abertos.append
    cartao = janela.pagina_plano.adicionar_preparacao()
    cartao.peso.setValue(1000)
    linha = cartao.adicionar_faixa()
    linha.largura.setValue(1200)
    linha.item.setText("62-025")
    email.criar_rascunho()
    quadro.atualizar()
    assert "1 rascunho" in quadro.resumo.text()  # rascunho ainda não aparece no quadro
    assert quadro.titulos["Enviado"].text().endswith("(0)")
    email.marcar_enviado()
    quadro.atualizar()
    assert quadro.titulos["Enviado"].text().endswith("(1)")
    id_plano = email._registro["id"]
    quadro._marcar(id_plano, "Em corte")
    assert quadro.titulos["Em corte"].text().endswith("(1)") and quadro.titulos["Enviado"].text().endswith("(0)")
    quadro._imprimir(id_plano)
    assert abertos and abertos[0].suffix == ".pdf" and abertos[0].stat().st_size > 1000
    quadro._marcar(id_plano, "Cortado")
    assert quadro.titulos["Cortado"].text().endswith("(1)")
    salvo = email._repo.carregar(id_plano)
    assert salvo["status"] == "Cortado" and salvo["cortado_por"] and salvo["em_corte_por"]
    quadro.definir_parede(True)  # modo TV: sem botões, sem barra lateral
    assert janela._barra.isHidden()
    quadro.definir_parede(False)
    assert not janela._barra.isHidden()
