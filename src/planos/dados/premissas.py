"""Estado das premissas (valor, situação, comentário, quem e quando) num único JSON com versão."""

from datetime import datetime
from pathlib import Path

from planos.dados.planos import ConflitoDeEdicao, RepositorioJson
from planos.regras.premissas import CATALOGO, CONFIRMADA, CONTESTADA, PENDENTE, estado_inicial

ID = "premissas"


class RepositorioPremissas(RepositorioJson):
    def __init__(self, pasta: Path):
        super().__init__(pasta)

    def novo_id(self, registro: dict) -> str:
        return ID

    def carregar_estados(self) -> tuple[dict, int]:
        """(estados completos, versão no disco). Premissas novas no programa entram como Pendente."""
        estados = estado_inicial()
        versao = 0
        if self._arquivo(ID).exists():
            salvo = self.carregar(ID)
            versao = salvo["versao"]
            for chave, valor in salvo.get("itens", {}).items():
                if chave in estados:
                    estados[chave].update(valor)
        return estados, versao

    def registrar(self, id_premissa: str, situacao: str, valor=None, comentario: str = "",
                  por: str = "") -> dict:
        """Grava a decisão de UMA premissa; em conflito, relê e regrava só essa (as linhas são independentes)."""
        if situacao not in (PENDENTE, CONFIRMADA, CONTESTADA):
            raise ValueError(f"Situação inválida: {situacao}")
        for _ in range(3):
            estados, versao = self.carregar_estados()
            item = estados[id_premissa]
            if valor is not None:
                item["valor"] = valor
            item.update(situacao=situacao, comentario=comentario, por=por,
                        em=datetime.now().isoformat(timespec="seconds"))
            try:
                self.salvar({"itens": estados}, ID, versao)
                return estados
            except ConflitoDeEdicao:
                continue
        raise RuntimeError("Não consegui gravar: o arquivo muda o tempo todo. Tente de novo.")


def aplicar(estados: dict, parametros) -> None:
    """Passa os valores guardados para os parâmetros em uso."""
    for p in CATALOGO:
        if p.numerica and estados[p.id]["valor"] is not None:
            parametros.definir(p.id, float(estados[p.id]["valor"]))
