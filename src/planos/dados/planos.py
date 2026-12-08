"""Registros salvos (um JSON por registro) com versão, quem salvou e quando.

Sem trava do programa inteiro: se alguém salvou o mesmo plano depois de você abri-lo,
`salvar` levanta ConflitoDeEdicao e a tela pergunta o que fazer.
"""

import getpass
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path

STATUS = ("Rascunho", "Enviado", "Em corte", "Cortado")


class ConflitoDeEdicao(Exception):
    """O plano no disco tem versão diferente da que foi aberta."""

    def __init__(self, atual: dict):
        super().__init__("O plano foi salvo por outra pessoa.")
        self.atual = atual


class RepositorioJson:
    """Base: um arquivo JSON por registro; serve para planos e para itens cadastrados."""

    def __init__(self, pasta: Path):
        self.pasta = pasta

    def _arquivo(self, id_plano: str) -> Path:
        return self.pasta / f"{id_plano}.json"

    def novo_id(self, registro: dict) -> str:
        raise NotImplementedError

    def carregar(self, id_plano: str) -> dict:
        return json.loads(self._arquivo(id_plano).read_text(encoding="utf-8"))

    def listar(self) -> list[dict]:
        if not self.pasta.exists():
            return []
        planos = [json.loads(a.read_text(encoding="utf-8")) for a in self.pasta.glob("*.json")]
        return sorted(planos, key=lambda p: p["salvo_em"], reverse=True)

    def salvar(self, plano: dict, id_plano: str | None = None, versao_aberta: int = 0,
               forcar: bool = False, status: str = "Rascunho") -> dict:
        """Grava o plano e devolve-o com id, versão, salvo_por, salvo_em e status."""
        self.pasta.mkdir(parents=True, exist_ok=True)
        id_plano = id_plano or self.novo_id(plano)
        arquivo = self._arquivo(id_plano)
        versao = 1
        if arquivo.exists():
            atual = self.carregar(id_plano)
            if atual["versao"] != versao_aberta and not forcar:
                raise ConflitoDeEdicao(atual)
            versao = atual["versao"] + 1
        registro = {**plano, "id": id_plano, "versao": versao, "status": status,
                    "salvo_por": getpass.getuser(), "salvo_em": datetime.now().isoformat(timespec="seconds")}
        # grava num temporário e troca: nunca deixa o arquivo pela metade (pasta de rede)
        fd, tmp = tempfile.mkstemp(dir=self.pasta, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(registro, f, ensure_ascii=False, indent=2)
        os.replace(tmp, arquivo)
        return registro

    def marcar(self, id_plano: str, status: str) -> dict:
        """Muda o status (Rascunho, Enviado ou Cortado), gerando uma nova versão."""
        if status not in STATUS:
            raise ValueError(f"Status inválido: {status}")
        atual = self.carregar(id_plano)
        resto = {k: v for k, v in atual.items() if k not in ("id", "versao", "status", "salvo_por", "salvo_em")}
        quando = datetime.now().isoformat(timespec="seconds")
        if status == "Em corte":
            resto["em_corte_em"], resto["em_corte_por"] = quando, getpass.getuser()
        if status == "Cortado":
            resto["cortado_em"], resto["cortado_por"] = quando, getpass.getuser()
        return self.salvar(resto, id_plano, atual["versao"], status=status)

    def marcar_enviado(self, id_plano: str) -> dict:
        return self.marcar(id_plano, "Enviado")


def _seguro(texto: str) -> str:
    """Texto que serve de nome de arquivo."""
    return "".join(c if c.isalnum() or c in "-_." else "-" for c in texto)


class RepositorioPlanos(RepositorioJson):
    def novo_id(self, plano: dict) -> str:
        return _seguro(f"{datetime.now():%Y%m%d-%H%M%S}-{plano['lote']}")


class RepositorioItens(RepositorioJson):
    """Itens novos cadastrados no programa, com a receita de corte. O id é o N.Nº."""

    def novo_id(self, item: dict) -> str:
        return _seguro(item["nno"])
