from datetime import date

import pytest

from planos.dados.estoque import EstoqueInvalido, carregar_estoque
from planos.regras.estoque import esta_parado, filtrar, resumo

CSV = (
    '"lote","codigo","tipo","espessura_mm","largura_mm","entrada_kg","saldo_kg","data","local","fornecedor"\n'
    '"L1","20-01-001","bobina mãe",1.2,1200,5000,4000,2026-01-01,"A-01","Forn Alfa"\n'
    '"L2","SB-001","sobra",1.2,40,100,80,2025-06-01,"B-02","Forn Beta"\n'
    '"L3","SB-001","sobra",0.8,95,200,150,2026-12-01,"B-03","Forn Alfa"\n'
)


@pytest.fixture
def tabela(tmp_path):
    arquivo = tmp_path / "estoque.csv"
    arquivo.write_text(CSV, encoding="utf-8")
    return carregar_estoque(arquivo, hoje=date(2026, 12, 8))


def test_carrega_e_ordena_do_mais_antigo(tabela):
    assert list(tabela["lote"]) == ["L2", "L1", "L3"]


def test_calcula_dias_em_estoque(tabela):
    assert list(tabela["dias_estoque"]) == [555, 341, 7]


def test_arquivo_inexistente(tmp_path):
    with pytest.raises(EstoqueInvalido):
        carregar_estoque(tmp_path / "nao_existe.csv")


def test_colunas_ausentes(tmp_path):
    arquivo = tmp_path / "ruim.csv"
    arquivo.write_text("lote,codigo\nA,B\n", encoding="utf-8")
    with pytest.raises(EstoqueInvalido, match="Colunas ausentes"):
        carregar_estoque(arquivo)


def test_filtro_por_tipo(tabela):
    assert list(filtrar(tabela, tipo="sobra")["lote"]) == ["L2", "L3"]


def test_busca_sem_acento_e_maiuscula(tabela):
    assert list(filtrar(tabela, busca="MAE")["lote"]) == []
    assert list(filtrar(tabela, busca="beta")["lote"]) == ["L2"]
    assert list(filtrar(tabela, busca="b-0")["lote"]) == ["L2", "L3"]


def test_aviso_parado():
    assert esta_parado(181)
    assert not esta_parado(180)
    assert not esta_parado(None)


def test_resumo(tabela):
    r = resumo(tabela)
    assert r["lotes"] == 3
    assert r["saldo_t"] == pytest.approx(4.23)
    assert r["parados_lotes"] == 2
    assert r["parados_t"] == pytest.approx(4.08)
