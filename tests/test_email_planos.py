import email
from email import policy

import pytest

from planos.dados.planos import ConflitoDeEdicao, RepositorioPlanos
from planos.regras.email import assunto, html, rascunho_eml, texto
from planos.regras.plano import Faixa, Preparacao, calcular_plano, plano_para_dict


@pytest.fixture
def plano():
    preps = [Preparacao(1000, [Faixa(600, 400, "62-025"), Faixa(500, None, "SB", True)])]
    res = calcular_plano(1200, 4000, preps)
    lote = {"lote": "L1", "codigo": "20-01-007", "descricao": "1,2 X 1200", "espessura_mm": 1.2,
            "largura_mm": 1200.0, "saldo_kg": 4000.0, "local": "F/6"}
    return {**plano_para_dict(lote, preps, res), "of": "OF-123", "observacoes": "tol. ±0,07"}


def test_plano_estruturado(plano):
    assert plano["peso_total_kg"] == 1000
    assert plano["preparacoes"][0]["faixas"][0]["passadas"] == 2
    assert plano["preparacoes"][0]["refilo_mm"] == pytest.approx(100)


def test_textos(plano):
    assert "L1" in assunto(plano)
    t = texto(plano)
    assert "OF: OF-123" in t and "2 passada(s)" in t and "Refilo: 100,0 mm" in t
    assert "62-025" in html(plano) and "(sobra)" in html(plano)


def test_rascunho_eml_abre_como_nao_enviado(plano):
    msg = email.message_from_bytes(rascunho_eml(plano, ["pcp@x.com"], ["q@x.com"]), policy=policy.default)
    assert msg["X-Unsent"] == "1"
    assert msg["To"] == "pcp@x.com" and msg["Cc"] == "q@x.com"
    assert msg.get_body(("html",)) is not None


def test_html_escapa_texto_digitado(plano):
    plano["preparacoes"][0]["faixas"][0]["item"] = "<script>x</script>"
    assert "<script>" not in html(plano)


def test_repositorio_versao_e_conflito(tmp_path, plano):
    repo = RepositorioPlanos(tmp_path / "planos")
    a = repo.salvar(plano)
    assert a["versao"] == 1 and a["status"] == "Rascunho" and a["salvo_por"]
    b = repo.salvar(plano, a["id"], versao_aberta=1)
    assert b["versao"] == 2
    with pytest.raises(ConflitoDeEdicao):
        repo.salvar(plano, a["id"], versao_aberta=1)  # alguém salvou a 2 antes
    assert repo.salvar(plano, a["id"], versao_aberta=1, forcar=True)["versao"] == 3
    assert repo.marcar_enviado(a["id"])["status"] == "Enviado"
    assert len(repo.listar()) == 1
