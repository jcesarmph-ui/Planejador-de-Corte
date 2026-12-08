import planos


def test_versao_em_desenvolvimento():
    assert planos.__version__.startswith("0.")
