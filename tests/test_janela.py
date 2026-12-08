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
