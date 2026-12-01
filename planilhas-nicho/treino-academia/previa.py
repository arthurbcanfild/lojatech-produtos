"""Gera as prévias do anúncio a partir de uma cópia de demonstração da planilha.

Uso:  python previa.py
1. gerar.construir() com 12 semanas de treino de demonstração -> previa/Treino-demonstracao.xlsx
2. Recalcula com a biblioteca formulas (os números das imagens são os que a planilha calcula)
3. Escreve previa/*.html (Evolução, gráfico, Registro e a prévia completa) e renderiza em PNG com o Chrome
"""
import subprocess
import tempfile
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from pathlib import Path

import gerar
from verificar import BASE, Calc, Placar, conferir

PASTA = Path(__file__).parent / "previa"
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
EXERCICIO = "Supino reto (barra)"

# (exercício, carga inicial, aumento, a cada N semanas, repetições na semana do aumento / na seguinte)
PROGRESSAO = {
    "Supino reto (barra)": (40, 2.5, 2),
    "Supino inclinado (halteres)": (14, 2, 4),
    "Tríceps na polia": (20, 2.5, 3),
    "Puxada frontal": (45, 5, 3),
    "Remada curvada": (30, 2.5, 2),
    "Rosca direta": (20, 2, 4),
    "Agachamento livre": (50, 5, 2),
    "Leg press 45°": (120, 10, 2),
    "Cadeira extensora": (35, 5, 3),
}
# Semana de carga mais leve no supino (deixa a demonstração parecida com um treino de verdade)
AJUSTE = {("Supino reto (barra)", 8): -5}
REPS_ALVO = {"8-10": (8, 10), "10-12": (10, 12), "12": (12, 12), "10": (10, 10), "8": (8, 8), "12-15": (12, 15)}


def dados_demo():
    """12 semanas: treino A na segunda, B na quarta, C na sexta. Uma sexta faltou."""
    inicio = date(2026, 9, 7)  # segunda-feira
    regs = []
    for semana in range(12):
        for treino, dia in (("A", 0), ("B", 2), ("C", 4)):
            if semana == 5 and treino == "C":
                continue
            d = inicio + timedelta(7 * semana + dia)
            for t, ex, series, reps in gerar.TREINOS:
                if t != treino:
                    continue
                base, passo, cada = PROGRESSAO[ex]
                carga = base + passo * (semana // cada) + AJUSTE.get((ex, semana), 0)
                baixo, alto = REPS_ALVO[reps]
                feitas = baixo if semana % cada == 0 else min(alto, baixo + (semana % cada) * 2)
                regs.append((d, treino, ex, carga, series, feitas, None))
    return regs


def br(x, casas=1):
    """Número no formato brasileiro, arredondando como a planilha (0,5 para cima)."""
    x = Decimal(str(x)).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def data_br(serial):
    return (BASE + timedelta(int(serial))).strftime("%d/%m/%Y")


def kg(x, casas=1, sinal=False):
    if x == "":
        return ""
    s = br(x, casas)
    return ("+" if sinal and x > 0 else "") + s + " kg"


def pct(x):
    return "" if x == "" else ("+" if x > 0 else "") + br(x * 100, 1) + "%"


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#ffffff;font-family:Arial,Helvetica,sans-serif;color:#101828}
table{border-collapse:collapse;font-size:13px}
th{background:#1F3A5F;color:#fff;font-weight:700;padding:6px 8px;border:1px solid #D0D5DD;line-height:1.2;text-align:center}
td{border:1px solid #D0D5DD;padding:0 8px;height:26px;white-space:nowrap}
td.n{text-align:right}
td.c{text-align:center}
td.in{background:#FFF2B3;color:#0000FF}
td.b{font-weight:700}
td.pos{color:#027A48;font-weight:700}
td.neg{color:#B42318;font-weight:700}
.aba{font-size:12px;color:#475467;margin:0 0 6px 2px}
.aba b{color:#1F3A5F}
"""


def tabela_evolucao(calc):
    linhas = []
    for i in range(len(gerar.TREINOS)):
        r = gerar.E_INI + i
        g = lambda col: calc("EVOLUÇÃO", f"{col}{r}")
        var, p = g("I"), g("J")
        classe = "pos" if var != "" and var > 0 else ("neg" if var != "" and var < 0 else "n")
        linhas.append(
            f"<tr><td>{escape(g('A'))}</td><td class=c>{g('B')}</td><td class=n>{g('C')}</td>"
            f"<td class=n>{kg(g('E'))}</td><td class=n>{kg(g('G'))}</td><td class='n b'>{kg(g('H'))}</td>"
            f"<td class='n {classe}'>{kg(var, sinal=True)}</td><td class='n {classe}'>{pct(p)}</td>"
            f"<td class=n>{kg(g('K'), 0)}</td></tr>")
    cab = ("<tr><th style='width:230px'>Exercício</th><th>Treino</th><th>Registros</th><th>Primeira<br>carga</th>"
           "<th>Última<br>carga</th><th>Maior<br>carga</th><th>Variação<br>(kg)</th><th>Variação<br>(%)</th>"
           "<th>Volume últimas<br>4 semanas</th></tr>")
    return f"<table>{cab}{''.join(linhas)}</table>"


def tabela_registro(calc, n=9):
    ultimas = list(range(gerar.R_INI + len(dados_demo()) - n, gerar.R_INI + len(dados_demo())))
    linhas = []
    for r in ultimas:
        g = lambda col: calc("REGISTRO", f"{col}{r}")
        linhas.append(
            f"<tr><td class='in n'>{data_br(g('A'))}</td><td class='in c'>{g('B')}</td><td class=in>{escape(g('C'))}</td>"
            f"<td class=c>{g('D')}</td><td class='in n'>{br(g('E'))}</td><td class='in n'>{g('F')}</td>"
            f"<td class='in n'>{g('G')}</td><td class=n>{br(g('H'), 0)}</td><td class=in></td></tr>")
    cab = ("<tr><th>Data</th><th>Treino</th><th style='width:220px'>Exercício</th><th>Alvo<br>(séries x reps)</th>"
           "<th>Carga<br>(kg)</th><th>Séries</th><th>Repetições<br>feitas</th><th>Volume<br>(kg)</th>"
           "<th style='width:150px'>Observação</th></tr>")
    return f"<table>{cab}{''.join(linhas)}</table>"


def semanas(calc):
    out = []
    for i in range(gerar.SEMANAS):
        r = gerar.S_INI + i
        out.append((calc("DADOS DO GRÁFICO", f"A{r}"), calc("DADOS DO GRÁFICO", f"D{r}"), calc("DADOS DO GRÁFICO", f"E{r}")))
    return out


def svg_grafico(pontos, largura=560, altura=300, titulo=True):
    """Linha da maior carga por semana, desenhada com os números calculados na aba Dados do gráfico."""
    validos = [(i, c) for i, (_, c, _) in enumerate(pontos) if isinstance(c, (int, float))]
    cargas = [c for _, c in validos]
    lo = (min(cargas) // 5) * 5 - 5
    hi = -(-max(cargas) // 5) * 5 + 5
    esq, dir_, topo, base = 52, 16, 48 if titulo else 16, 44
    w, h = largura - esq - dir_, altura - topo - base
    x = lambda i: esq + w * i / (len(pontos) - 1)
    y = lambda c: topo + h * (1 - (c - lo) / (hi - lo))
    partes = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{largura}' height='{altura}' font-family='Arial' font-size='12'>"]
    if titulo:
        partes.append(f"<text x='{largura / 2}' y='24' text-anchor='middle' font-size='15' font-weight='700' fill='#101828'>"
                      f"Maior carga por semana (kg): {escape(EXERCICIO)}</text>")
    passo = 5 if hi - lo <= 30 else 10
    v = lo
    while v <= hi:
        partes.append(f"<line x1='{esq}' x2='{esq + w}' y1='{y(v):.1f}' y2='{y(v):.1f}' stroke='#E4E7EC'/>")
        partes.append(f"<text x='{esq - 8}' y='{y(v) + 4:.1f}' text-anchor='end' fill='#475467'>{br(v, 0)}</text>")
        v += passo
    for i, (seg, _, _) in enumerate(pontos):
        if i % 2 == 0:
            partes.append(f"<text x='{x(i):.1f}' y='{topo + h + 20}' text-anchor='middle' fill='#475467'>"
                          f"{(BASE + timedelta(int(seg))).strftime('%d/%m')}</text>")
    partes.append(f"<polyline fill='none' stroke='#1F3A5F' stroke-width='3' points='"
                  + " ".join(f"{x(i):.1f},{y(c):.1f}" for i, c in validos) + "'/>")
    for i, c in validos:
        partes.append(f"<circle cx='{x(i):.1f}' cy='{y(c):.1f}' r='4.5' fill='#1F3A5F'/>")
    i, c = validos[-1]
    partes.append(f"<text x='{x(i) - 8:.1f}' y='{y(c) - 12:.1f}' text-anchor='end' font-weight='700' fill='#1F3A5F'>{br(c)} kg</text>")
    i, c = validos[0]
    partes.append(f"<text x='{x(i) + 8:.1f}' y='{y(c) + 20:.1f}' font-weight='700' fill='#1F3A5F'>{br(c)} kg</text>")
    partes.append(f"<text x='{esq + w / 2}' y='{altura - 6}' text-anchor='middle' fill='#475467'>semana (segunda-feira)</text>")
    partes.append("</svg>")
    return "".join(partes)


def pagina(corpo, largura):
    return (f"<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><style>{CSS}"
            f"body{{width:{largura}px}}</style></head><body>{corpo}</body></html>")


def renderizar(html, png, largura, altura):
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--window-size={largura},{altura}", "--virtual-time-budget=8000", f"--user-data-dir={perfil}",
                        f"--screenshot={png}", html.resolve().as_uri()], check=True, capture_output=True)
    print(png)


CAPA = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,100..900&display=swap">
<style>
body{{margin:0}}
.tag{{padding:8px 15px;border-radius:999px;border:2px solid rgba(255,255,255,0.35);font-size:17px;font-weight:600}}
.card{{position:absolute;background:#fff;border-radius:14px;box-shadow:0 24px 60px rgba(0,0,0,0.35);overflow:hidden}}
.card img{{display:block;width:100%;height:auto}}
</style></head><body>
<div style="position:relative;width:1280px;height:760px;overflow:hidden;background:#123b33;color:#fff;font-family:Archivo,system-ui,sans-serif">
 <div style="position:absolute;left:64px;top:68px;width:660px;display:flex;flex-direction:column;gap:20px">
  <h1 style="margin:0;font-size:56px;line-height:1;font-weight:800;font-stretch:112%;letter-spacing:-0.02em">Treino com evolução de carga</h1>
  <p style="margin:0;font-size:23px;line-height:1.4;color:#cfe3dc;max-width:38ch">Planilha para registrar cada treino e ver quanto a carga subiu em cada exercício.</p>
  <div style="display:flex;flex-wrap:wrap;gap:10px">
   <span class="tag">Google Planilhas e Excel</span><span class="tag">Entrega automática</span><span class="tag">Gráfico de evolução</span>
  </div>
 </div>
 <div class="card" style="right:56px;top:60px;width:490px"><img src="grafico.png" alt="Gráfico da maior carga por semana no supino reto"></div>
 <div class="card" style="left:64px;bottom:44px;width:840px"><img src="evolucao.png" alt="Aba Evolução com nove exercícios"></div>
 <div style="position:absolute;right:56px;bottom:44px;width:296px;height:293px;box-sizing:border-box;padding:22px 24px;border-radius:14px;background:#ffe37a;color:#123b33;display:flex;flex-direction:column;justify-content:space-between;box-shadow:0 24px 60px rgba(0,0,0,0.35)">
  <p style="margin:0;font-size:20px;font-weight:700;line-height:1.3">{exercicio}<br><span style="font-size:17px;font-weight:500">em {semanas} semanas de treino</span></p>
  <div style="display:flex;justify-content:space-between;font-size:19px;font-weight:500"><span>Primeira carga</span><b>{primeira}</b></div>
  <div style="display:flex;justify-content:space-between;font-size:19px;font-weight:500"><span>Última carga</span><b>{ultima}</b></div>
  <div style="border-top:2px solid rgba(18,59,51,0.2);padding-top:12px;display:flex;justify-content:space-between;align-items:baseline">
   <span style="font-size:19px;font-weight:500">Subiu</span>
   <span style="font-size:40px;font-weight:800;font-stretch:112%;letter-spacing:-0.02em">{variacao}</span>
  </div>
  <div style="text-align:right;font-size:20px;font-weight:700">{pct}</div>
 </div>
</div></body></html>"""


def main():
    PASTA.mkdir(exist_ok=True)
    regs = dados_demo()
    demo = PASTA / "Treino-demonstracao.xlsx"
    gerar.construir(gerar.TREINOS, regs, exercicio_grafico=EXERCICIO).save(demo)
    calc = Calc(demo)
    # Os números da demonstração também são conferidos contra a conta em Python
    placar = Placar()
    conferir(calc, gerar.TREINOS, regs, placar, EXERCICIO)
    print(f"Demonstração conferida: {placar.ok} ok, {placar.falhas} falha(s)")
    if placar.falhas:
        raise SystemExit(1)
    pts = semanas(calc)

    # Peças usadas na capa (fundo branco, tamanho exato)
    pecas = {
        "evolucao": (f"<div style='padding:10px'>{tabela_evolucao(calc)}</div>", 860, 300),
        "grafico": (f"<div style='padding:4px'>{svg_grafico(pts, 560, 300)}</div>", 568, 308),
        "registro": (f"<div style='padding:10px'>{tabela_registro(calc)}</div>", 904, 300),
    }
    # Prévia completa para a galeria do anúncio
    pecas["previa"] = (
        "<div style='padding:24px 28px'>"
        "<p class=aba>Aba <b>Evolução</b>, com 12 semanas de treino de demonstração</p>"
        f"{tabela_evolucao(calc)}"
        "<div style='display:flex;gap:28px;margin-top:22px;align-items:flex-start'>"
        f"<div><p class=aba>Aba <b>Gráfico</b></p><div style='border:1px solid #D0D5DD'>{svg_grafico(pts, 560, 300)}</div></div>"
        "<div style='font-size:13px;color:#344054;line-height:1.55;padding-top:26px;width:300px'>"
        "<p style='margin:0 0 10px'><b>Você preenche:</b> os treinos (aba Treinos) e o que fez em cada dia (aba Registro), nas células amarelas.</p>"
        "<p style='margin:0 0 10px'><b>A planilha calcula:</b> volume de cada exercício, primeira, última e maior carga, variação em kg e em %, volume das últimas 4 semanas e o gráfico do exercício escolhido.</p>"
        "<p style='margin:0'>Números desta imagem: calculados pela própria planilha.</p></div></div></div>",
        906, 704)
    for nome, (corpo, w, h) in pecas.items():
        html = PASTA / f"{nome}.html"
        html.write_text(pagina(corpo, w), encoding="utf-8")
        renderizar(html, PASTA / f"{nome}.png", w, h)

    # Números da capa
    linha = gerar.E_INI + [ex for _, ex, _, _ in gerar.TREINOS].index(EXERCICIO)
    g = lambda col: calc("EVOLUÇÃO", f"{col}{linha}")
    print("Capa:", EXERCICIO, kg(g("E")), "->", kg(g("G")), kg(g("I"), sinal=True), pct(g("J")))
    capa = PASTA / "capa.html"
    capa.write_text(CAPA.format(exercicio=escape(EXERCICIO), semanas=gerar.SEMANAS, primeira=kg(g("E")),
                                ultima=kg(g("G")), variacao=kg(g("I"), sinal=True), pct=pct(g("J")) + " na carga"),
                    encoding="utf-8")
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1280,760",
                        "--virtual-time-budget=8000", f"--user-data-dir={perfil}", f"--screenshot={PASTA / 'capa.png'}",
                        capa.resolve().as_uri()], check=True, capture_output=True)
    print(PASTA / "capa.png")


if __name__ == "__main__":
    main()
