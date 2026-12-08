"""Folha impressa do plano de corte (para quem ainda quer papel no chão de fábrica)."""

from html import escape

from planos.regras import email as montagem


def _br(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def folha_html(plano: dict) -> str:
    e = escape
    cab = (
        f"<h1 style='margin:0'>PLANO DE CORTE</h1>"
        f"<p style='font-size:15pt;margin:4px 0'><b>Lote {e(plano['lote'])}</b> · Bobina {e(plano['codigo'])} · "
        f"<b>Local {e(plano.get('local') or '-')}</b></p>"
        f"<p style='margin:2px 0'>{e(plano.get('descricao', ''))} · {_br(plano['espessura_mm'], 2)} × "
        f"{_br(plano['largura_mm'], 0)} mm · saldo do lote {_br(plano['saldo_kg'])} kg</p>"
        f"<p style='margin:2px 0'><b>OF:</b> {e(plano.get('of') or 'a definir')} · "
        f"<b>Peso a cortar:</b> {_br(plano['peso_total_kg'])} kg · <b>Plano:</b> {e(plano.get('id', ''))}</p><hr>"
    )
    campos = (
        "<p><b>Conferência do corte</b></p>"
        "<table border='1' cellspacing='0' cellpadding='8' style='border-collapse:collapse;width:100%'>"
        "<tr><td width='50%'>Operador: ______________________</td><td>Data: ____/____/______</td></tr>"
        "<tr><td>Início: ____:____</td><td>Fim: ____:____</td></tr>"
        "<tr><td>Peso real cortado: __________ kg</td><td>Sobra gerada (SB): __________ kg</td></tr>"
        "<tr><td colspan='2'>Ocorrências: <br><br><br></td></tr></table>"
    )
    return f"<div style='font-family:Segoe UI,Arial'>{cab}{montagem.html(plano, introducao=False)}{campos}</div>"
