import pytest

from planos.regras.plano import Faixa, Preparacao, calcular_plano, calcular_preparacao


def test_pesos_proporcionais_e_passadas():
    # exemplo do plano A: 785 (máx 450) + 600 (máx 400) em bobina de 1.400 mm, 1.400 kg
    prep = Preparacao(1400, [Faixa(785, 450), Faixa(600, 400)])
    r = calcular_preparacao(1400, prep)
    assert r.erros == []
    assert r.faixas[0].peso_kg == pytest.approx(785.0)
    assert r.faixas[0].passadas == 2 and r.faixas[0].kg_por_rolo == pytest.approx(392.5)
    assert r.faixas[1].passadas == 2
    assert r.refilo_mm == pytest.approx(15.0)
    assert r.refilo_kg == pytest.approx(15.0)
    assert sum(f.peso_kg for f in r.faixas) + r.refilo_kg == pytest.approx(1400)


def test_sem_limite_de_rolo_e_uma_passada():
    r = calcular_preparacao(1000, Preparacao(500, [Faixa(1000)]))
    assert r.faixas[0].passadas == 1


def test_peso_exato_no_limite_nao_sobra_passada():
    r = calcular_preparacao(1000, Preparacao(900, [Faixa(500, 450), Faixa(500, 450)]))
    assert [f.passadas for f in r.faixas] == [1, 1]


def test_faixas_maiores_que_a_mae():
    r = calcular_preparacao(1000, Preparacao(500, [Faixa(600), Faixa(500)]))
    assert any("mais que a bobina" in e for e in r.erros)


def test_erros_basicos():
    assert calcular_preparacao(1000, Preparacao(0, [Faixa(100)])).erros
    assert calcular_preparacao(1000, Preparacao(100, [])).erros
    assert calcular_preparacao(1000, Preparacao(100, [Faixa(0)])).erros


def test_plano_confere_saldo():
    preps = [Preparacao(1400, [Faixa(1400)]), Preparacao(5600, [Faixa(1400)])]
    ok = calcular_plano(1400, 7000, preps)
    assert ok.erros == [] and ok.saldo_restante_kg == pytest.approx(0)
    estoura = calcular_plano(1400, 6000, preps)
    assert any("saldo do lote" in e for e in estoura.erros)
    assert calcular_plano(1400, 100, []).erros
