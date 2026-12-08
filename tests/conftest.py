import pytest

from planos.regras.premissas import PARAMETROS


@pytest.fixture(autouse=True)
def parametros_padrao():
    """Cada teste começa (e termina) com os valores padrão das premissas."""
    PARAMETROS.restaurar()
    yield
    PARAMETROS.restaurar()
