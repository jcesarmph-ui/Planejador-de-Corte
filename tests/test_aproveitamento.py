from datetime import date

import pandas as pd
import pytest

from planos.dados.carteira import CarteiraInvalida, carregar_carteira
from planos.regras.aproveitamento import Pedido, melhor_combinacao, pedidos_da_carteira

HOJE = date(2026, 12, 8)


def pedido(nno, larg, kg=100, prazo=None):
    return Pedido(nno, "Cli", larg, kg, prazo)


def test_maximiza_largura_usada():
    ps = [pedido("A", 600), pedido("B", 500), pedido("C", 450), pedido("D", 300)]
    c = melhor_combinacao(ps, 1200, 1000, refilo_min_mm=2, hoje=HOJE)
    assert c.usado_mm == pytest.approx(1100)  # 600+500; nenhuma outra soma chega mais perto de 1198
    assert c.aproveitamento == pytest.approx(1100 / 1200)


def test_exemplo_exato():
    ps = [pedido("A", 624), pedido("B", 306.5), pedido("C", 175), pedido("D", 94)]
    c = melhor_combinacao(ps, 1200, 771, refilo_min_mm=0.5, hoje=HOJE)
    assert c.usado_mm == pytest.approx(1199.5)
    assert {p.nno for p in c.escolhidos} == {"A", "B", "C", "D"}
    assert c.sobra_mm == pytest.approx(0.5)


def test_refilo_minimo_corta_combinacao():
    ps = [pedido("A", 624), pedido("B", 306.5), pedido("C", 175), pedido("D", 94)]
    c = melhor_combinacao(ps, 1200, 771, refilo_min_mm=2, hoje=HOJE)
    assert c.usado_mm <= 1198
    assert "D" not in {p.nno for p in c.escolhidos} or "C" not in {p.nno for p in c.escolhidos}


def test_empate_prefere_menos_faixas_e_prazo_curto():
    ps = [pedido("X", 600), pedido("Y", 300), pedido("Z", 300)]
    c = melhor_combinacao(ps, 600, 600, refilo_min_mm=0, hoje=HOJE)
    assert [p.nno for p in c.escolhidos] == ["X"]  # mesma largura, 1 faixa em vez de 2
    ps2 = [pedido("P1", 300, prazo=date(2026, 12, 30)), pedido("P2", 300, prazo=date(2026, 12, 10))]
    c2 = melhor_combinacao(ps2, 300, 300, refilo_min_mm=0, hoje=HOJE)
    assert [p.nno for p in c2.escolhidos] == ["P2"]


def test_max_facas_e_sem_pedido_que_caiba():
    ps = [pedido("A", 400), pedido("B", 400), pedido("C", 400)]
    assert len(melhor_combinacao(ps, 1200, 900, 0, max_facas=2, hoje=HOJE).escolhidos) == 2
    assert melhor_combinacao([pedido("G", 2000)], 1200, 900, hoje=HOJE) is None
    assert melhor_combinacao([], 1200, 900, hoje=HOJE) is None


def test_atendimento_por_peso():
    c = melhor_combinacao([pedido("A", 600, kg=500), pedido("B", 600, kg=100)], 1200, 1000, 0, hoje=HOJE)
    assert c.kg_por_pedido["A"] == pytest.approx(500)
    assert c.atendidos == 2


def test_carteira_csv_e_catalogo(tmp_path):
    arq = tmp_path / "c.csv"
    arq.write_text("N.Nº;Cliente;Quantidade;Entrega\n62-025;Tessin;1.200,5;15/12/2026\n99-9;X;10;\n",
                   encoding="utf-8")
    cart = carregar_carteira(arq)
    assert list(cart["kg"]) == [1200.5, 10.0]
    assert cart.loc[0, "prazo"] == pd.Timestamp(2026, 12, 15)
    filhas = pd.DataFrame({"nno": ["62-025"], "largura_mm": [624.0], "cliente": ["Tessin"],
                           "peso_max_rolo_kg": [400.0]})
    pedidos, sem = pedidos_da_carteira(cart, filhas)
    assert [p.nno for p in pedidos] == ["62-025"] and pedidos[0].peso_max_rolo_kg == 400
    assert sem == ["99-9"]


def test_carteira_invalida(tmp_path):
    with pytest.raises(CarteiraInvalida):
        carregar_carteira(tmp_path / "nao.csv")
    ruim = tmp_path / "r.csv"
    ruim.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(CarteiraInvalida, match="obrigatória"):
        carregar_carteira(ruim)


def test_excesso_maximo_barra_faixa_que_viraria_estoque():
    # faixa de 1000 mm em lote de 771 kg rende ~642 kg; o pedido é de 60 kg
    ps = [pedido("GRANDE", 1000, kg=60), pedido("P1", 175, kg=120)]
    livre = melhor_combinacao(ps, 1200, 771, 2, hoje=HOJE)
    assert {p.nno for p in livre.escolhidos} == {"GRANDE", "P1"}
    limitado = melhor_combinacao(ps, 1200, 771, 2, hoje=HOJE, excesso_max=1.0)
    assert [p.nno for p in limitado.escolhidos] == ["P1"]
    assert melhor_combinacao([pedido("GRANDE", 1000, kg=60)], 1200, 771, 2, hoje=HOJE, excesso_max=1.0) is None
