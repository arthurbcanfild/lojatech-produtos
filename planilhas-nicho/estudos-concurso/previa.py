"""Gera as prévias do anúncio a partir de uma cópia de demonstração da planilha real.

A cópia (teste/demo.xlsx) é a mesma planilha de gerar.py com registros de duas semanas
preenchidos. Os valores das tabelas e do gráfico são os calculados pela biblioteca formulas.
Saída: previa/painel.html, previa/registro.html, previa/revisoes.html, previa/tabela.html e capa.html
(a partir de capa_modelo.html). Renderizar com o Chrome (render.sh).
Uso: python previa.py
"""
import html
from datetime import date, timedelta
from pathlib import Path

import formulas

import gerar

AQUI = Path(__file__).parent
BASE = date(1899, 12, 30)
d = lambda dia, mes=11: date(2026, mes, dia)

# Duas semanas de estudo (16/11 a 29/11/2026). A semana mostrada no Painel é a de 23 a 29/11.
REGS = [
    (d(16), "Língua Portuguesa", "Classes de palavras", "Teoria", 120, 0, 0),
    (d(17), "Direito Constitucional", "Princípios fundamentais", "Teoria", 90, 12, 9),
    (d(18), "Conhecimentos Específicos", "Lei 8.112/90: provimento", "Teoria", 120, 0, 0),
    (d(19), "Raciocínio Lógico", "Porcentagem", "Questões", 60, 20, 13),
    (d(20), "Direito Administrativo", "Princípios da administração", "Teoria", 90, 10, 8),
    (d(23), "Língua Portuguesa", "Concordância verbal", "Teoria", 90, 0, 0),
    (d(23), "Direito Constitucional", "Direitos e garantias fundamentais", "Teoria", 100, 0, 0),
    (d(23), "Conhecimentos Específicos", "Lei 8.112/90: vacância", "Teoria", 120, 0, 0),
    (d(24), "Raciocínio Lógico", "Proposições e conectivos", "Teoria", 60, 10, 6),
    (d(24), "Direito Administrativo", "Atos administrativos", "Teoria", 120, 10, 7),
    (d(25), "Língua Portuguesa", "Concordância verbal", "Questões", 60, 25, 19),
    (d(25), "Atualidades", "Meio ambiente", "Teoria", 45, 0, 0),
    (d(25), "Conhecimentos Específicos", "Lei 8.112/90: direitos", "Teoria", 90, 0, 0),
    (d(26), "Informática", "Excel: fórmulas básicas", "Teoria", 50, 8, 7),
    (d(26), "Direito Constitucional", "Direitos e garantias fundamentais", "Questões", 50, 20, 15),
    (d(27), "Raciocínio Lógico", "Proposições e conectivos", "Questões", 75, 30, 21),
    (d(27), "Direito Administrativo", "Atos administrativos", "Questões", 60, 25, 16),
    (d(28), "Língua Portuguesa", "Concordância verbal", "Revisão", 40, 15, 13),
    (d(28), "Direito Constitucional", "Nacionalidade", "Teoria", 50, 0, 0),
    (d(28), "Conhecimentos Específicos", "Lei 8.112/90", "Questões", 60, 30, 22),
    (d(29), "Legislação Específica", "Regimento interno", "Teoria", 60, 0, 0),
]
# Revisões marcadas como feitas (linha da aba, coluna Feita?)
FEITAS = [(5, "E"), (6, "E"), (7, "E"), (9, "E"), (5, "H"), (6, "H"), (7, "H"),
          (10, "E"), (11, "E"), (12, "E"), (13, "E"), (14, "E"), (16, "E"), (17, "E")]
SEMANA = d(23)
PROVA = date(2027, 3, 14)


def calcular():
    caminho = AQUI / "teste" / "demo.xlsx"
    caminho.parent.mkdir(exist_ok=True)
    gerar.montar(registros=REGS, data_prova=PROVA, semana=SEMANA, feitas=FEITAS).save(caminho)
    sol = formulas.ExcelModel().loads(str(caminho)).finish().calculate()
    vals = {}
    for k, v in sol.items():
        if "!" not in k or ":" in k.split("!")[1]:
            continue
        aba, cel = k.split("]")[1].split("!")
        vals[(aba.strip("'").upper(), cel.upper())] = v.value[0, 0] if hasattr(v, "value") else v
    return vals


V = calcular()


def val(aba, cel):
    x = V.get((aba.upper(), cel.upper()), "")
    if hasattr(x, "item"):
        x = x.item()
    if type(x) is not str and str(x) == "empty":
        x = ""  # célula de entrada em branco
    if type(x).__name__ == "XlError":
        raise SystemExit(f"Erro em {aba}!{cel}: {x}")
    return x


def br(n, casas=1):
    return f"{n:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt(x, tipo):
    if x in ("", None):
        return ""
    if isinstance(x, str):
        return html.escape(x)
    if tipo == "data":
        return (BASE + timedelta(days=int(x))).strftime("%d/%m/%Y")
    if tipo == "h":
        return br(float(x), 1)
    if tipo == "pct":
        return f"{round(float(x) * 100):.0f}%"
    if tipo == "int":
        return f"{int(round(float(x)))}"
    if tipo == "peso":
        f = float(x)
        return str(int(f)) if f == int(f) else br(f, 1)
    return html.escape(str(x))


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#fff;font-family:Arial,Helvetica,sans-serif;color:#000}
.folha{padding:14px 16px}
h1{margin:0 0 2px;font-size:21px;color:#1F3A5F}
.sub{font-size:13px;color:#475467;margin:0 0 12px}
table{border-collapse:collapse;font-size:13px}
td,th{border:1px solid #D0D5DD;padding:4px 7px;height:24px;white-space:nowrap}
th{background:#1F3A5F;color:#fff;font-weight:700;text-align:center;line-height:1.2;height:44px}
.ent{background:#FFF2B3;color:#0000FF}
.cinza{background:#F2F4F7}
.b{font-weight:700}
.r{text-align:right}
.c{text-align:center}
.abaixo td{background:#FDE2E1;color:#B42318}
.ok{color:#027A48;font-weight:700}
.pend{background:#FEF0C7;color:#B54708;font-weight:700}
.agend{color:#667085}
"""


def pagina(corpo, largura):
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}'
            f'body{{width:{largura}px}}</style></head><body><div class="folha">{corpo}</div>'
            "<script>document.body.setAttribute('data-altura',"
            "Math.ceil(document.body.getBoundingClientRect().height))</script></body></html>")


def painel():
    P = "Painel"
    cards = [(8, "Dias até a prova", "int"), (9, "Total de horas estudadas", "h"),
             (10, "Horas na semana mostrada", "h"), (11, "Meta da semana (h)", "h"),
             (12, "Questões feitas", "int"), (13, "% de acerto geral", "pct"), (14, "Revisões pendentes", "int")]
    topo = ['<table style="width:430px">',
            f'<tr><td class="b">Data da prova</td><td class="ent r">{fmt(val(P, "B4"), "data")}</td><td style="border:none"></td></tr>',
            f'<tr><td class="b">Ver a semana do dia (vazio = hoje)</td><td class="ent r">{fmt(val(P, "B5"), "data")}</td><td style="border:none"></td></tr>',
            f'<tr><td class="b cinza">Semana mostrada (seg. a dom.)</td><td class="r">{fmt(val(P, "B6"), "data")}</td>'
            f'<td class="r">{fmt(val(P, "C6"), "data")}</td></tr>',
            '<tr><td style="border:none;height:10px" colspan="3"></td></tr>']
    for r, rot, t in cards:
        topo.append(f'<tr><td class="b cinza">{rot}</td><td class="b cinza r">{fmt(val(P, f"B{r}"), t)}</td>'
                    f'<td style="border:none"></td></tr>')
    topo.append("</table>")

    # tabela por matéria
    cols = [("A", "Matéria", ""), ("B", "Peso", "peso"), ("C", "Meta<br>(h/semana)", "h"), ("D", "Horas na<br>semana", "h"),
            ("E", "% da<br>meta", "pct"), ("F", "Situação na<br>semana", ""), ("G", "Horas no<br>total", "h"),
            ("H", "% das<br>horas", "pct"), ("I", "% do<br>peso", "pct"), ("J", "Questões", "int"),
            ("K", "Acertos", "int"), ("L", "% de<br>acerto", "pct")]
    larg = [230, 56, 84, 80, 62, 124, 76, 62, 62, 76, 66, 62]
    tab = ['<table style="table-layout:fixed">', "<tr>"]
    tab += [f'<th style="width:{w}px">{n}</th>' for (_, n, _), w in zip(cols, larg)]
    tab.append("</tr>")
    barras = []
    for r in range(gerar.PAI_INI, gerar.PAI_FIM + 1):
        nome = val(P, f"A{r}")
        if nome == "":
            # O gráfico da planilha lê A17:A31 inteiro: linhas sem matéria viram espaços vazios no fim.
            barras.append(("", 0.0, 0.0))
            continue
        sit = val(P, f"F{r}")
        cls = ' class="abaixo"' if sit == "Abaixo da meta" else ""
        tab.append(f"<tr{cls}>")
        for col, _, t in cols:
            x = val(P, f"{col}{r}")
            alin = "" if col == "A" else (' class="ok"' if col == "F" and x == "Meta cumprida" else
                                          ' class="c"' if col == "F" else ' class="r"')
            tab.append(f"<td{alin}>{fmt(x, t)}</td>")
        tab.append("</tr>")
        barras.append((nome, float(val(P, f"D{r}")), float(val(P, f"C{r}"))))
    tab.append("</table>")
    return topo, tab, barras


def grafico(barras, larg=760, alt=420, fs=12):
    """Gráfico de barras agrupadas (horas na semana x meta), mesmas cores do gráfico da planilha.

    Mostra as 15 posições da faixa do gráfico (Painel!A17:A31), como na planilha: as linhas
    sem matéria ficam vazias. Com 15 posições os nomes ficam inclinados.
    """
    esq, dir_, cima, baixo = 84, 14, 40, 170
    w, h = larg - esq - dir_, alt - cima - baixo
    topo = max(max(a, b) for _, a, b in barras)
    passo = 1 if topo <= 6 else 2
    ymax = (int(topo // passo) + 1) * passo
    y = lambda v: cima + h - v / ymax * h
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{alt}" font-family="Arial" font-size="{fs}">',
         f'<rect width="{larg}" height="{alt}" fill="#fff"/>',
         f'<text x="{larg / 2}" y="24" text-anchor="middle" font-size="16" font-weight="700" fill="#1F3A5F">Horas na semana x meta</text>']
    for v in range(0, ymax + 1, passo):
        g.append(f'<line x1="{esq}" x2="{esq + w}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#E4E7EC"/>')
        g.append(f'<text x="{esq - 8}" y="{y(v) + 4:.1f}" text-anchor="end" fill="#475467">{v}</text>')
    n = len(barras)
    grupo = w / n
    bw = grupo * 0.32
    for i, (nome, horas, meta) in enumerate(barras):
        x0 = esq + i * grupo + grupo / 2
        g.append(f'<rect x="{x0 - bw - 1:.1f}" y="{y(horas):.1f}" width="{bw:.1f}" height="{y(0) - y(horas):.1f}" fill="#2E6FD8"/>')
        g.append(f'<rect x="{x0 + 1:.1f}" y="{y(meta):.1f}" width="{bw:.1f}" height="{y(0) - y(meta):.1f}" fill="#C9D3E0"/>')
        if nome:
            ty = y(0) + 14
            g.append(f'<text x="{x0 + 4:.1f}" y="{ty:.1f}" text-anchor="end" fill="#344054" '
                     f'transform="rotate(-45 {x0 + 4:.1f} {ty:.1f})">{html.escape(nome)}</text>')
    g.append(f'<line x1="{esq}" x2="{esq + w}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#98A2B3"/>')
    g.append(f'<text x="24" y="{cima + h / 2:.1f}" text-anchor="middle" fill="#475467" '
             f'transform="rotate(-90 24 {cima + h / 2:.1f})">Horas</text>')
    ly = alt - 22
    cx = larg / 2
    g.append(f'<rect x="{cx - 120}" y="{ly - 10}" width="12" height="12" fill="#2E6FD8"/>'
             f'<text x="{cx - 102}" y="{ly}" fill="#344054">Horas na semana</text>'
             f'<rect x="{cx + 30}" y="{ly - 10}" width="12" height="12" fill="#C9D3E0"/>'
             f'<text x="{cx + 48}" y="{ly}" fill="#344054">Meta</text>')
    g.append("</svg>")
    return "".join(g)


def registro(linhas=12):
    R = "Registro"
    cols = [("A", "Data", "data", True), ("B", "Matéria", "", True), ("C", "Assunto", "", True), ("D", "Tipo", "", True),
            ("E", "Tempo<br>(minutos)", "int", True), ("F", "Questões<br>feitas", "int", True), ("G", "Acertos", "int", True),
            ("H", "% de<br>acerto", "pct", False), ("I", "Horas", "h2", False)]
    t = ["<tr>" + "".join(f"<th>{n}</th>" for _, n, _, _ in cols) + "</tr>"]
    ini = gerar.REG_INI + len(REGS) - linhas
    for r in range(ini, gerar.REG_INI + len(REGS)):
        cel = []
        for col, _, tp, ent in cols:
            x = val(R, f"{col}{r}")
            txt = br(float(x), 2) if tp == "h2" and x != "" else fmt(x, tp)
            cls = ("ent " if ent else "") + ("r" if tp in ("data", "int", "pct", "h2") else "")
            cel.append(f'<td class="{cls}">{txt}</td>')
        t.append("<tr>" + "".join(cel) + "</tr>")
    return "<table>" + "".join(t) + "</table>"


def revisoes():
    Rv = "Revisões"
    cols = [("A", "Estudado em", "data"), ("B", "Matéria", ""), ("C", "Assunto", ""),
            ("D", "Revisão 1<br>(1 dia)", "data"), ("E", "Feita?", "e"), ("F", "Situação", "s"),
            ("G", "Revisão 2<br>(7 dias)", "data"), ("H", "Feita?", "e"), ("I", "Situação", "s"),
            ("J", "Revisão 3<br>(30 dias)", "data"), ("K", "Feita?", "e"), ("L", "Situação", "s")]
    t = ["<tr>" + "".join(f"<th>{n}</th>" for _, n, _ in cols) + "</tr>"]
    for r in range(gerar.REG_INI, gerar.REG_INI + len(REGS)):
        if val(Rv, f"A{r}") == "":
            continue
        cel = []
        for col, _, tp in cols:
            x = val(Rv, f"{col}{r}")
            if tp == "e":
                cel.append(f'<td class="ent c">{fmt(x, "")}</td>')
            elif tp == "s":
                cls = {"Pendente": "pend", "Feita": "ok", "Agendada": "agend"}.get(x, "")
                cel.append(f'<td class="{cls} c">{fmt(x, "")}</td>')
            else:
                cel.append(f'<td class="{"r" if tp == "data" else ""}">{fmt(x, tp)}</td>')
        t.append("<tr>" + "".join(cel) + "</tr>")
    return "<table>" + "".join(t) + "</table>"


def main():
    out = AQUI / "previa"
    out.mkdir(exist_ok=True)
    topo, tab, barras = painel()
    sub = '<p class="sub">Digite a data da prova. O resto vem das abas Matérias e Registro.</p>'
    corpo = (f'<h1>Painel</h1>{sub}<div style="display:flex;gap:22px;align-items:flex-start">'
             f'{"".join(topo)}<div style="border:1px solid #D0D5DD">{grafico(barras)}</div></div>'
             f'<div style="height:16px"></div>{"".join(tab)}')
    (out / "painel.html").write_text(pagina(corpo, 1260), encoding="utf-8")
    # versão só com gráfico e tabela, para a capa
    (out / "tabela.html").write_text(pagina("".join(tab), 1110), encoding="utf-8")
    (out / "registro.html").write_text(pagina(
        '<h1>Registro de estudos</h1><p class="sub">Uma linha por sessão de estudo. Preencha só as células amarelas.</p>'
        + registro(), 885), encoding="utf-8")
    (out / "revisoes.html").write_text(pagina(
        '<h1>Revisões</h1><p class="sub">Cada registro de Teoria gera revisões em 1, 7 e 30 dias. '
        'Ao revisar, escolha Sim em Feita?.</p>' + revisoes(), 1135), encoding="utf-8")
    # capa: cartão amarelo com os números do Painel
    P = "Painel"
    troca = {"INI": fmt(val(P, "B6"), "data")[:5], "FIM": fmt(val(P, "C6"), "data")[:5],
             "HORAS": fmt(val(P, "B10"), "h"), "META": fmt(val(P, "B11"), "h"),
             "ACERTO": fmt(val(P, "B13"), "pct"), "PEND": fmt(val(P, "B14"), "int"), "DIAS": fmt(val(P, "B8"), "int")}
    capa = (AQUI / "capa_modelo.html").read_text(encoding="utf-8")
    for k, x in troca.items():
        capa = capa.replace("{{" + k + "}}", x)
    (AQUI / "capa.html").write_text(capa, encoding="utf-8")
    # números usados, para conferência
    for nome, hs, meta in barras:
        print(f"{nome:28s} semana={hs:.2f} meta={meta}")
    print("cards:", [val("Painel", f"B{r}") for r in range(8, 15)])


if __name__ == "__main__":
    main()
