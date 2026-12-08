"""E-mail organizado do plano de corte: texto, HTML e rascunho (.eml) que o Outlook abre sem enviar."""

from email.message import EmailMessage
from html import escape

LARGURA_DESENHO = 640  # px; em pixels o desenho fica igual no Outlook e na prévia


def _br(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def assunto(plano: dict) -> str:
    return (f"Plano de corte · Bobina {plano['codigo']} · Lote {plano['lote']} · "
            f"{_br(plano['peso_total_kg'], 0)} kg")


def texto(plano: dict) -> str:
    linhas = [
        "Segue o plano de corte.",
        "",
        f"Bobina mãe: {plano['codigo']} · {plano['descricao']}",
        (f"Lote: {plano['lote']} · {_br(plano['espessura_mm'], 2)} x {_br(plano['largura_mm'], 0)} mm · "
         f"saldo {_br(plano['saldo_kg'])} kg · local {plano.get('local') or '-'}"),
        f"OF: {plano.get('of') or 'a definir'}",
    ]
    for i, p in enumerate(plano["preparacoes"], 1):
        linhas += ["", f"Preparação {i} · {_br(p['peso_kg'])} kg"]
        for j, f in enumerate(p["faixas"], 1):
            nome = f["item"] or ("SOBRA" if f["sobra"] else "-")
            if f["sobra"] and f["item"]:
                nome += " (sobra)"
            linhas.append(
                f"  {j}) {nome}: {_br(f['largura_mm'], 1)} mm · {_br(f['peso_kg'])} kg · "
                f"{f['passadas']} passada(s) · máx. rolo {_br(f['kg_max_rolo'], 0) if f['kg_max_rolo'] else 'sem limite'}")
        linhas.append(f"  Refilo: {_br(p['refilo_mm'])} mm ({_br(p['refilo_kg'])} kg)")
    if plano.get("observacoes"):
        linhas += ["", "Observações: " + plano["observacoes"]]
    return "\n".join(linhas)


def html(plano: dict, introducao: bool = True) -> str:
    e = escape
    partes = [
        "<div style=\"font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#1c2a22\">",
        "<p>Segue o plano de corte.</p>" if introducao else "",
        (f"<p><b>Bobina mãe:</b> {e(plano['codigo'])} · {e(plano['descricao'])}<br>"
         f"<b>Lote:</b> {e(plano['lote'])} · {_br(plano['espessura_mm'], 2)} × {_br(plano['largura_mm'], 0)} mm · "
         f"saldo {_br(plano['saldo_kg'])} kg · local {e(plano.get('local') or '-')}<br>"
         f"<b>OF:</b> {e(plano.get('of') or 'a definir')}</p>"),
    ]
    for i, p in enumerate(plano["preparacoes"], 1):
        partes.append(f"<p><b>Preparação {i}</b> · {_br(p['peso_kg'])} kg</p>")
        # desenho das faixas na proporção da mãe
        def cor(k, f):
            return "#9ccfb0" if f["sobra"] else ("#1f3d2f" if k % 2 == 0 else "#2f6b4f")

        def px(mm):
            return max(round(mm / plano["largura_mm"] * LARGURA_DESENHO), 1)

        barra = "".join(
            f'<td width="{px(f["largura_mm"])}" bgcolor="{cor(k, f)}" style="background:{cor(k, f)};'
            f'color:{"#1f3d2f" if f["sobra"] else "#ffffff"};text-align:center;font-size:12px;height:36px">'
            f'{_br(f["largura_mm"], 1)}</td>' for k, f in enumerate(p["faixas"]))
        if p["refilo_mm"] > 0:
            barra += f'<td width="{px(p["refilo_mm"])}" bgcolor="#bdb8a4" style="background:#bdb8a4"></td>'
        partes.append(f'<table width="{LARGURA_DESENHO}" style="border-collapse:collapse"><tr>{barra}</tr></table>')
        cab = "".join(f'<th style="border:1px solid #ddd8c4;background:#e8e3cf;padding:4px 8px">{c}</th>'
                      for c in ("Faixa", "Item", "Largura", "Peso estimado", "Máx. rolo", "Passadas"))
        linhas = ""
        for j, f in enumerate(p["faixas"], 1):
            nome = e(f["item"]) + (" (sobra)" if f["sobra"] else "") if f["item"] else ("SOBRA" if f["sobra"] else "-")
            max_rolo = f"{_br(f['kg_max_rolo'], 0)} kg" if f["kg_max_rolo"] else "sem limite"
            celulas = [str(j), nome, f"{_br(f['largura_mm'], 1)} mm", f"{_br(f['peso_kg'])} kg",
                       max_rolo, str(f["passadas"])]
            linhas += "<tr>" + "".join(
                f'<td style="border:1px solid #ddd8c4;padding:4px 8px">{c}</td>' for c in celulas) + "</tr>"
        partes.append(f'<table style="border-collapse:collapse;margin-top:6px"><tr>{cab}</tr>{linhas}</table>')
        partes.append(f"<p>Refilo: {_br(p['refilo_mm'])} mm ({_br(p['refilo_kg'])} kg)</p>")
    if plano.get("observacoes"):
        partes.append(f"<p><b>Observações:</b> {e(plano['observacoes'])}</p>")
    partes.append("</div>")
    return "".join(partes)


def rascunho_eml(plano: dict, para: list[str], cc: list[str]) -> bytes:
    """Arquivo .eml com `X-Unsent: 1`: o Outlook abre como rascunho, pronto para revisar e enviar."""
    msg = EmailMessage()
    msg["Subject"] = assunto(plano)
    msg["To"] = ", ".join(para)
    if cc:
        msg["Cc"] = ", ".join(cc)
    msg["X-Unsent"] = "1"
    msg.set_content(texto(plano))
    msg.add_alternative(html(plano), subtype="html")
    return msg.as_bytes()
