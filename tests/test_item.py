import pytest

from planos.dados.planos import ConflitoDeEdicao, RepositorioItens
from planos.regras.item import aplicar_receita, receita_vazia, validar_item
from planos.regras.padronizacao import grafia_conhecida, parecidos


def item_ok():
    r = receita_vazia()
    r["preparacoes"] = [
        {"peso_kg": 1400, "faixas": [{"largura_mm": 785, "kg_max_rolo": 450, "item": "", "sobra": False},
                                     {"largura_mm": 600, "kg_max_rolo": 400, "item": "", "sobra": False}]},
        {"peso_kg": 0, "faixas": [{"largura_mm": 1000, "kg_max_rolo": None, "item": "", "sobra": True}]},
    ]
    return {"nno": "99-1500", "cliente": "Cli X", "material": "SAE 1006", "mae": "20-01-007",
            "espessura_mm": 1.2, "receita": r}


def test_item_valido():
    assert validar_item(item_ok(), {"99-1"}, 1400) == []


def test_erros_de_cadastro():
    item = item_ok()
    assert any("já existe" in e for e in validar_item(item, {"99-1500"}, 1400))
    item["nno"], item["cliente"] = "", ""
    erros = validar_item(item, set(), 1400)
    assert any("N.Nº" in e for e in erros) and any("cliente" in e for e in erros)
    item = item_ok()
    item["receita"]["preparacoes"][0]["faixas"][0]["largura_mm"] = 900
    assert any("mais que a bobina" in e for e in validar_item(item, set(), 1400))
    item["receita"]["preparacoes"] = []
    assert any("ao menos uma preparação" in e for e in validar_item(item, set(), 1400))


def test_editar_nao_acusa_duplicado():
    assert validar_item(item_ok(), {"99-1500"}, 1400, e_novo=False) == []


def test_aplicar_receita_usa_saldo_na_ultima():
    preps = aplicar_receita(item_ok(), 7000)
    assert [p.peso_kg for p in preps] == [1400, 5600]
    assert preps[0].faixas[0].item == "99-1500" and preps[1].faixas[0].sobra


def test_padronizacao():
    conhecidos = ["Lâmina de Folga", "Lâmina de Folga", "Lâmina de folga", "CT-01"]
    assert grafia_conhecida("lamina  de folga", conhecidos) == "Lâmina de Folga"
    assert grafia_conhecida("outra coisa", conhecidos) is None
    assert parecidos("CT - 1", conhecidos) == ["CT-01"]
    assert parecidos("", conhecidos) == []


def test_repositorio_de_itens_bloqueia_nno_repetido(tmp_path):
    repo = RepositorioItens(tmp_path)
    item = item_ok()
    a = repo.salvar(item)
    assert a["id"] == "99-1500" and a["versao"] == 1
    with pytest.raises(ConflitoDeEdicao):
        repo.salvar(item)  # criar de novo o mesmo N.Nº sem abrir a versão atual
    assert repo.salvar(item, a["id"], 1)["versao"] == 2
