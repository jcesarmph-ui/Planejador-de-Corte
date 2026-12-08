from datetime import date

import pandas as pd
import pytest

from planos.dados.catalogo import CatalogoInvalido, carregar_filhas, carregar_maes
from planos.dados.estoque import carregar_estoque
from planos.regras.catalogo import itens_da_mae, lotes_da_mae, resumo_da_mae

MAES = (
    '"mae","descricao","classificacao","espessura_mm","largura_mm","especificacao"\n'
    '"20-01-007","1,2 X 1200","SAE","1.2","1200","SAE"\n'
    '"20-01-008","sem largura","SAE","1.2","","SAE"\n'
)
CAB = '"cod_cliente","nno","espessura_mm","esp_min","esp_max","largura_mm","larg_min","larg_max","tipo","mae","material","cliente","peso_max_rolo_kg"\n'
FILHAS = CAB + (
    '"A","A",1.2,1.1,1.3,600,600,610,"ROLO","20-01-007","SAE","Cli X",450\n'
    '"B","B",1.2,1.1,1.3,1500,1500,1510,"ROLO","20-01-007","SAE","Cli Y",\n'
    '"C","C",1.2,1.1,1.3,100,100,110,"ROLO","20-01-008","SAE","Cli Z",\n'
    '"D","D",1.2,1.1,1.3,100,100,110,"ROLO","","SAE","Cli Z",\n'
)
ESTOQUE = (
    '"lote","codigo","tipo","espessura_mm","largura_mm","entrada_kg","saldo_kg","data","local","fornecedor"\n'
    '"L1","20-01-007","bobina mãe",1.2,1200,5000,4000,2020-01-01,"A","F"\n'
    '"L2","20-01-007","bobina mãe",1.2,1200,5000,1000,2026-12-01,"A","F"\n'
    '"L3","SB-001","sobra",1.2,40,10,10,2020-01-01,"A","F"\n'
)


@pytest.fixture
def dados(tmp_path):
    (tmp_path / "m.csv").write_text(MAES, encoding="utf-8")
    (tmp_path / "f.csv").write_text(FILHAS, encoding="utf-8")
    (tmp_path / "e.csv").write_text(ESTOQUE, encoding="utf-8")
    return (carregar_maes(tmp_path / "m.csv"), carregar_filhas(tmp_path / "f.csv"),
            carregar_estoque(tmp_path / "e.csv", hoje=date(2026, 12, 8)))


def test_itens_da_mae_marca_quem_cabe(dados):
    maes, filhas, _ = dados
    itens = itens_da_mae("20-01-007", maes, filhas)
    assert list(itens["nno"]) == ["A", "B"]  # quem cabe primeiro
    assert list(itens["cabe"]) == [True, False]
    assert itens["motivo"].iloc[1] == "Mais largo que a mãe"


def test_espessura_diferente_nao_cabe(dados):
    maes, filhas, _ = dados
    filhas.loc[filhas["nno"] == "A", ["esp_min", "esp_max"]] = [2.0, 2.2]
    itens = itens_da_mae("20-01-007", maes, filhas).set_index("nno")
    assert not itens.loc["A", "cabe"]
    assert itens.loc["A", "motivo"] == "Espessura diferente da mãe"


def test_mae_sem_largura_nao_afirma_que_cabe(dados):
    maes, filhas, _ = dados
    assert not itens_da_mae("20-01-008", maes, filhas)["cabe"].any()


def test_filha_sem_mae_nao_aparece(dados):
    maes, filhas, _ = dados
    assert "D" not in set(itens_da_mae("20-01-007", maes, filhas)["nno"])


def test_lotes_da_mae_fifo_e_resumo(dados):
    _, _, estoque = dados
    lotes = lotes_da_mae("20-01-007", estoque)
    assert list(lotes["lote"]) == ["L1", "L2"]
    r = resumo_da_mae(lotes)
    assert r["lotes"] == 2 and r["saldo_t"] == pytest.approx(5.0)
    assert r["parados_lotes"] == 1 and r["parados_t"] == pytest.approx(4.0)


def test_arquivo_ruim(tmp_path):
    with pytest.raises(CatalogoInvalido):
        carregar_maes(tmp_path / "nao.csv")
    (tmp_path / "r.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(CatalogoInvalido, match="Colunas ausentes"):
        carregar_filhas(tmp_path / "r.csv")


def test_tipos_numericos(dados):
    maes, filhas, _ = dados
    assert isinstance(maes["largura_mm"].iloc[0], float) and pd.isna(maes["largura_mm"].iloc[1])
    assert filhas["peso_max_rolo_kg"].iloc[0] == 450
