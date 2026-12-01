"""Monta as prévias do anúncio a partir dos valores CALCULADOS (testes/demo.json, gerado por verificar.py).

Uso: python previa.py  -> previa/estoque.html, previa/validade.html, previa/resumo.html
Depois renderize cada um em PNG com o Chrome headless (ver render.sh).
"""
import json
from datetime import date, timedelta
from html import escape
from pathlib import Path

import gerar

AQUI = Path(__file__).parent
DADOS = json.loads((AQUI / "testes" / "demo.json").read_text(encoding="utf-8"))
OUT = AQUI / "previa"
ABAS = ["Como usar", "Produtos", "Movimentações", "Estoque", "Validade", "Resumo"]


def v(aba, ref):
    return DADOS.get(f"{aba.upper()}!{ref}")


def num(x, casas=None):
    if x is None:
        return ""
    x = round(float(x), 6)
    if casas is None:
        s = f"{x:,.3f}".rstrip("0").rstrip(".")
    else:
        s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def reais(x):
    return "" if x is None else ("-" if abs(x) < 0.005 else "R$ " + num(x, 2))


def data(serial):
    return "" if serial is None else (date(1899, 12, 30) + timedelta(days=int(serial))).strftime("%d/%m/%Y")


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#fff;font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#111}
.wrap{padding:14px 14px 0}
h1{margin:2px 0 2px;font-size:21px;color:#1F3A5F}
.sub{margin:0 0 12px;font-size:13px;color:#475467}
table{border-collapse:collapse}
th{background:#1F3A5F;color:#fff;font-weight:700;font-size:13px;padding:6px 8px;border:1px solid #D0D5DD;line-height:1.2}
td{border:1px solid #D0D5DD;padding:5px 8px;white-space:nowrap;height:27px}
td.n{text-align:right}
td.b{font-weight:700}
td.repor{background:#FDE2E1;color:#B42318;font-weight:700}
td.ok{color:#027A48;font-weight:700}
td.vencido{background:#D92D20;color:#fff;font-weight:700}
td.vence{background:#FEDF89;color:#93370D;font-weight:700}
td.esgotado{color:#667085}
td.red{color:#B42318;font-weight:700}
.tabs{display:flex;gap:2px;margin-top:14px;border-top:1px solid #D0D5DD;background:#F8F9FA;padding:0 10px}
.tabs span{padding:8px 14px;font-size:13px;color:#444}
.tabs span.on{background:#fff;color:#1F3A5F;font-weight:700;border-bottom:3px solid #1F3A5F}
"""


def pagina(titulo, sub, corpo, aba, largura):
    abas = "".join(f'<span class="{"on" if a == aba else ""}">{escape(a)}</span>' for a in ABAS)
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}'
            f'body{{width:{largura}px}}</style></head><body><div class="wrap"><h1>{escape(titulo)}</h1>'
            f'<p class="sub">{escape(sub)}</p>{corpo}</div><div class="tabs">{abas}</div></body></html>')


def linhas_estoque():
    r = gerar.P_INI
    while v("Estoque", f"A{r}"):
        yield r
        r += 1


def estoque_html():
    cab = ["Código", "Produto", "Unidade", "Estoque<br>mínimo", "Entradas", "Saídas", "Saldo atual",
           "Valor em estoque<br>a custo", "Valor a preço<br>de venda", "Situação"]
    linhas = []
    for r in linhas_estoque():
        sit = v("Estoque", f"L{r}")
        linhas.append(
            "<tr>"
            f'<td>{v("Estoque", f"A{r}")}</td><td>{escape(v("Estoque", f"B{r}"))}</td><td>{v("Estoque", f"D{r}")}</td>'
            f'<td class="n">{num(v("Estoque", f"E{r}"))}</td><td class="n">{num(v("Estoque", f"F{r}"))}</td>'
            f'<td class="n">{num(v("Estoque", f"G{r}"))}</td><td class="n b">{num(v("Estoque", f"H{r}"))}</td>'
            f'<td class="n">{reais(v("Estoque", f"J{r}"))}</td><td class="n">{reais(v("Estoque", f"K{r}"))}</td>'
            f'<td class="{"repor" if sit == "Repor" else "ok"}">{sit}</td></tr>')
    corpo = "<table><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr>" + "".join(linhas) + "</table>"
    return pagina("Estoque", "Calculado a partir de Produtos e Movimentações. Não precisa digitar nada aqui.",
                  corpo, "Estoque", 920)


def validade_html():
    cab = ["Código", "Produto", "Lote", "Validade", "Entrou", "Saiu", "Restante<br>no lote", "Dias para<br>vencer", "Situação"]
    classe = {"Vencido": "vencido", "Vence em 30 dias": "vence", "OK": "ok", "Esgotado": "esgotado"}
    linhas = []
    r = gerar.V_INI
    while v("Validade", f"A{r}"):
        sit = v("Validade", f"I{r}")
        linhas.append(
            "<tr>"
            f'<td>{v("Validade", f"A{r}")}</td><td>{escape(v("Validade", f"B{r}"))}</td><td>{v("Validade", f"C{r}")}</td>'
            f'<td class="n">{data(v("Validade", f"D{r}"))}</td><td class="n">{num(v("Validade", f"E{r}"))}</td>'
            f'<td class="n">{num(v("Validade", f"F{r}"))}</td><td class="n b">{num(v("Validade", f"G{r}"))}</td>'
            f'<td class="n">{num(v("Validade", f"H{r}"))}</td><td class="{classe.get(sit, "")}">{sit}</td></tr>')
        r += 1
    corpo = "<table><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr>" + "".join(linhas) + "</table>"
    return pagina("Validade dos lotes", "Cada lote que entrou com validade. Dias contados a partir de hoje.",
                  corpo, "Validade", 810)


def grafico_svg(larg=670, alt=380):
    # O gráfico da planilha aponta para as 15 linhas G5:I19 (gerar.N_GRAF). Com menos produtos, as linhas
    # vazias continuam no gráfico como espaços em branco; a prévia mostra igual.
    itens = []
    for r in range(5, 5 + gerar.N_GRAF):
        nome = v("Resumo", f"G{r}") or ""
        itens.append((nome, float(v("Resumo", f"H{r}") or 0), float(v("Resumo", f"I{r}") or 0)))
    topo = max(max(s, m) for _, s, m in itens)
    passo = 10 if topo <= 60 else 20
    eixo_max = (int(topo // passo) + 1) * passo
    x0, y0, w, h = 120, 34, larg - 136, alt - 34 - 118
    grupo = w / len(itens)
    bw = grupo * 0.32
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{alt}" font-family="Arial" font-size="12">',
              f'<text x="{larg / 2}" y="18" text-anchor="middle" font-size="15" font-weight="700" fill="#1F3A5F">Saldo atual x estoque mínimo</text>']
    for t in range(0, eixo_max + 1, passo):
        y = y0 + h - h * t / eixo_max
        partes.append(f'<line x1="{x0}" x2="{x0 + w}" y1="{y:.1f}" y2="{y:.1f}" stroke="#EAECF0"/>'
                      f'<text x="{x0 - 6}" y="{y + 4:.1f}" text-anchor="end" fill="#475467">{t}</text>')
    for i, (nome, s, m) in enumerate(itens):
        cx = x0 + grupo * i + grupo / 2
        for j, (val, cor) in enumerate(((s, "#1F3A5F"), (m, "#F5B83D"))):
            bh = h * val / eixo_max
            bx = cx - bw + j * bw
            partes.append(f'<rect x="{bx:.1f}" y="{y0 + h - bh:.1f}" width="{bw - 2:.1f}" height="{bh:.1f}" fill="{cor}"/>')
        if nome:  # rótulo inclinado, como o Excel e o Google Planilhas fazem quando não cabe na horizontal
            ty = y0 + h + 14
            partes.append(f'<text x="{cx:.1f}" y="{ty}" text-anchor="end" font-size="11" fill="#344054" '
                          f'transform="rotate(-35 {cx:.1f} {ty})">{escape(nome)}</text>')
    partes.append(f'<line x1="{x0}" x2="{x0 + w}" y1="{y0 + h}" y2="{y0 + h}" stroke="#98A2B3"/>')
    ly = alt - 18
    partes.append(f'<rect x="{larg / 2 - 130}" y="{ly - 10}" width="12" height="12" fill="#1F3A5F"/>'
                  f'<text x="{larg / 2 - 112}" y="{ly}" fill="#344054">Saldo atual</text>'
                  f'<rect x="{larg / 2 + 10}" y="{ly - 10}" width="12" height="12" fill="#F5B83D"/>'
                  f'<text x="{larg / 2 + 28}" y="{ly}" fill="#344054">Estoque mínimo</text></svg>')
    return "".join(partes)


def cards():
    rot = [("Produtos cadastrados", "B4", num), ("Movimentações lançadas", "B5", num),
           ("Total de itens em estoque", "B6", num),
           ("Valor em estoque a custo", "B7", reais), ("Valor em estoque a preço de venda", "B8", reais),
           ("Produtos para repor", "B9", num), ("Lotes vencidos com saldo", "B10", num),
           ("Lotes que vencem em 30 dias", "B11", num)]
    return [(r, f(v("Resumo", ref)), ref) for r, ref, f in rot]


def resumo_html():
    linhas = "".join(
        f'<tr><td class="b" style="background:#F2F4F7">{escape(r)}</td>'
        f'<td class="n b{" red" if ref in ("B9", "B10", "B11") and val != "0" else ""}">{val}</td></tr>'
        for r, val, ref in cards())
    corpo = (f'<div style="display:flex;gap:28px;align-items:flex-start"><table>{linhas}</table>'
             f'<div style="border:1px solid #D0D5DD;padding:6px">{grafico_svg()}</div></div>')
    return pagina("Resumo do estoque", "Tudo calculado. Atualiza sozinho quando você lança produtos e movimentações.",
                  corpo, "Resumo", 1080)


def main():
    OUT.mkdir(exist_ok=True)
    for nome, html in (("estoque", estoque_html()), ("validade", validade_html()), ("resumo", resumo_html())):
        (OUT / f"{nome}.html").write_text(html, encoding="utf-8")
        print(OUT / f"{nome}.html")
    (OUT / "resumo.json").write_text(json.dumps({r: val for r, val, _ in cards()}, ensure_ascii=False, indent=1),
                                     encoding="utf-8")


if __name__ == "__main__":
    main()
