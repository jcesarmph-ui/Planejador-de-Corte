"""Nomes que se repetem (cliente, material, bobina): nunca deixar o mesmo nome virar dois."""

import difflib
from collections import Counter

from planos.regras.estoque import _simples


def chave(nome: str) -> str:
    """Nome sem acento, maiúscula nem espaço sobrando: 'Lâmina  de Folga' == 'lamina de folga'."""
    return " ".join(_simples(nome).split())


def grafia_conhecida(nome: str, conhecidos: list[str]) -> str | None:
    """Se já existe o mesmo nome (sem ligar para acento/maiúscula), devolve a grafia da maioria.

    Empate: a que começa com maiúscula e tem acento.
    """
    alvo = chave(nome)
    iguais = [c for c in conhecidos if chave(c) == alvo]
    if not iguais:
        return None
    contagem = Counter(iguais)
    return max(contagem, key=lambda g: (contagem[g], g[:1].isupper(), any(not c.isascii() for c in g)))


def parecidos(nome: str, conhecidos: list[str], quantos: int = 3) -> list[str]:
    """Nomes conhecidos que parecem com o digitado (para o aviso 'parece com: ...')."""
    alvo = chave(nome)
    if not alvo:
        return []
    unicos = sorted(set(conhecidos))
    pontuados = []
    for c in unicos:
        k = chave(c)
        nota = difflib.SequenceMatcher(None, alvo, k).ratio()
        if alvo in k or k in alvo:
            nota = max(nota, 0.7)
        if nota >= 0.6:
            pontuados.append((nota, c))
    return [c for _, c in sorted(pontuados, reverse=True)[:quantos]]
