import pytest

from planos.dados.planos import ConflitoDeEdicao
from planos.dados.premissas import RepositorioPremissas, aplicar
from planos.regras.estoque import esta_parado
from planos.regras.premissas import (
    CATALOGO,
    CONFIRMADA,
    CONTESTADA,
    PARAMETROS,
    PENDENTE,
    POR_ID,
    descrever_valor,
    estado_inicial,
    limite_aviso_dias,
    pendentes,
)


def test_tudo_nasce_pendente():
    estados = estado_inicial()
    assert len(pendentes(estados)) == len(CATALOGO)
    assert all(e["situacao"] == PENDENTE for e in estados.values())


def test_pendentes_por_tela():
    estados = estado_inicial()
    estados["limite_aviso_dias"]["situacao"] = CONFIRMADA
    assert [p.id for p in pendentes(estados, ["limite_aviso_dias", "cabe"])] == ["cabe"]
    estados["cabe"]["situacao"] = CONTESTADA  # contestada continua exigindo decisão
    assert [p.id for p in pendentes(estados, ["cabe"])] == ["cabe"]


def test_descrever_valor():
    assert descrever_valor(POR_ID["refilo_min_mm"], 2.0) == "2,0 mm"
    assert descrever_valor(POR_ID["limite_aviso_dias"], 180) == "180 dias"
    assert descrever_valor(POR_ID["excesso_max_pct"], 0) == "sem limite"
    assert descrever_valor(POR_ID["cabe"], None) == ""


def test_valor_confirmado_muda_o_comportamento():
    assert not esta_parado(150)
    PARAMETROS.definir("limite_aviso_dias", 120)
    assert limite_aviso_dias() == 120 and esta_parado(150)


def test_repositorio_registra_e_aplica(tmp_path):
    repo = RepositorioPremissas(tmp_path)
    estados, versao = repo.carregar_estados()
    assert versao == 0 and estados["refilo_min_mm"]["situacao"] == PENDENTE
    repo.registrar("refilo_min_mm", CONFIRMADA, 3.5, "ok pela produção", "maria")
    repo.registrar("cabe", CONTESTADA, None, "considerar o material", "joao")
    estados, versao = repo.carregar_estados()
    assert versao == 2
    assert estados["refilo_min_mm"]["valor"] == 3.5 and estados["refilo_min_mm"]["por"] == "maria"
    assert estados["cabe"]["situacao"] == CONTESTADA and estados["cabe"]["comentario"]
    assert estados["otimizacao"]["situacao"] == PENDENTE
    aplicar(estados, PARAMETROS)
    assert PARAMETROS.valores["refilo_min_mm"] == 3.5


def test_registrar_resolve_conflito_sozinho(tmp_path, monkeypatch):
    repo = RepositorioPremissas(tmp_path)
    repo.registrar("cabe", CONFIRMADA, None, "", "a")
    original = repo.salvar
    chamadas = {"n": 0}

    def salvar_com_corrida(*args, **kwargs):
        chamadas["n"] += 1
        if chamadas["n"] == 1:  # outra pessoa salvou no meio
            original({"itens": repo.carregar_estados()[0]}, "premissas", 1)
            raise ConflitoDeEdicao({})
        return original(*args, **kwargs)

    monkeypatch.setattr(repo, "salvar", salvar_com_corrida)
    repo.registrar("passadas", CONFIRMADA, None, "", "b")
    estados, _ = repo.carregar_estados()
    assert estados["cabe"]["situacao"] == CONFIRMADA and estados["passadas"]["situacao"] == CONFIRMADA


def test_situacao_invalida(tmp_path):
    with pytest.raises(ValueError):
        RepositorioPremissas(tmp_path).registrar("cabe", "Talvez")
