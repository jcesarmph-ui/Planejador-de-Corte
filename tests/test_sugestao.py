from datetime import date

import pytest

from planos.dados.estoque import carregar_estoque
from planos.regras.sugestao import faixa_de_risco, sugerir_lote, tabela_de_lotes

CSV = (
    '"lote","codigo","tipo","espessura_mm","largura_mm","entrada_kg","saldo_kg","data","local","fornecedor"\n'
    '"RES","20-01-007","bobina mãe",1.2,1200,10,5,2024-01-01,"A","F"\n'      # resíduo
    '"EST","20-01-007","bobina mãe",1.2,1000,500,400,2024-06-01,"A","F"\n'    # estreito
    '"VEL","20-01-007","bobina mãe",1.2,1200,900,800,2025-01-01,"A","F"\n'    # o escolhido
    '"NOV","20-01-007","bobina mãe",1.2,1200,900,700,2026-11-01,"A","F"\n'
)


@pytest.fixture
def lotes(tmp_path):
    arq = tmp_path / "e.csv"
    arq.write_text(CSV, encoding="utf-8")
    return carregar_estoque(arq, hoje=date(2026, 12, 8))


def test_faixas():
    assert faixa_de_risco(10).nome == "até 30 dias"
    assert faixa_de_risco(180).nome == "91 a 180 dias"
    assert faixa_de_risco(181).nome == "181 a 365 dias"
    assert faixa_de_risco(900).nome == "mais de 365 dias"


def test_sugere_mais_antigo_util_com_largura_da_mae(lotes):
    s = sugerir_lote(lotes, largura_mae=1200)
    assert s.lote["lote"] == "VEL"
    assert s.recentes_lotes == 1 and s.recentes_t == pytest.approx(0.7)
    assert s.parados_lotes == 3  # RES, EST e VEL têm mais de 180 dias
    assert any("mais antigo" in m for m in s.motivos)


def test_sem_largura_aceita_o_estreito(lotes):
    assert sugerir_lote(lotes).lote["lote"] == "EST"


def test_sem_lote_util(lotes):
    assert sugerir_lote(lotes[lotes["lote"] == "RES"]) is None
    assert sugerir_lote(lotes.iloc[0:0]) is None


def test_tabela_com_leitura(lotes):
    t = tabela_de_lotes(lotes, 1200, "VEL").set_index("lote")
    assert t.loc["RES", "leitura"] == "Saldo residual"
    assert t.loc["EST", "leitura"] == "Largura 1.000 mm"
    assert t.loc["VEL", "leitura"].startswith("Sugerido")
    assert t.loc["NOV", "leitura"] == "Mais novo"
    assert list(t.index) == ["RES", "EST", "VEL", "NOV"]
