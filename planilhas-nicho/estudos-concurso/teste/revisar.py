"""Teste independente do revisor: casos de borda numa cópia (teste/revisor.xlsx) + conferência do XML.

Uso (na pasta do produto): python teste/revisar.py
"""
import re
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
import formulas  # noqa: E402
import gerar  # noqa: E402

HOJE = date.today()
BASE = date(1899, 12, 30)
s = lambda d: (d - BASE).days
falhas = []


def calc(caminho):
    sol = formulas.ExcelModel().loads(str(caminho)).finish().calculate()
    out = {}
    for k, v in sol.items():
        if "!" not in k or ":" in k.split("!")[1]:
            continue
        aba, cel = k.split("]")[1].split("!")
        x = v.value[0, 0] if hasattr(v, "value") else v
        if hasattr(x, "item"):
            x = x.item()
        out[(aba.strip("'").upper(), cel.upper())] = x
    return out


def ok(rot, obtido, esperado):
    if isinstance(esperado, str):
        bom = str(obtido) == esperado
    else:
        try:
            bom = abs(float(obtido) - float(esperado)) < 1e-9
        except (TypeError, ValueError):
            bom = False
    print(("OK  " if bom else "ERRO"), rot, "obtido=", repr(obtido), "esperado=", repr(esperado))
    if not bom:
        falhas.append(rot)


# Semana atual (vazio em B5), prova no passado, matéria nova na 9ª linha, peso decimal, matéria sem meta.
seg = HOJE - timedelta(days=HOJE.weekday())
REGS = [
    (seg, "Informática", "Redes", "Teoria", 40, 5, 5),                     # hoje/segunda: dentro da semana
    (seg - timedelta(days=1), "Informática", "Hardware", "Teoria", 80, 0, 0),  # domingo anterior: fora
    (seg + timedelta(days=6), "Atualidades", "Economia", "Questões", 25, 4, 1),  # domingo da semana: dentro
    (date(2026, 10, 1), "Ética", "Código de ética", "Teoria", 30, 3, 2),        # matéria 9 nova
    (None, "Informática", "Sem data", "Teoria", 10, 0, 0),                   # sem data: não gera revisão
    (date(2026, 11, 2), "Informática", "Só acertos", "Questões", 15, None, 3),  # acertos sem questões
]
caminho = AQUI / "revisor.xlsx"
wb = gerar.montar(registros=REGS, data_prova=date(2026, 11, 1))
m = wb["Matérias"]
m["A13"], m["B13"], m["C13"] = "Ética", 1.5, None   # 9ª matéria, peso decimal, sem meta
wb.save(caminho)
v = calc(caminho)
P, R, V = "PAINEL", "REGISTRO", "REVISÕES"
erros = [(k, x) for k, x in v.items() if type(x).__name__ == "XlError" or (isinstance(x, str) and x.startswith("#"))]
print("células com erro:", len(erros), erros[:5])
if erros:
    falhas.append("erros")

ok("B6 = segunda da semana atual", v[(P, "B6")], s(seg))
ok("B8 prova no passado -> 0", v[(P, "B8")], 0)
ok("D19 Informática na semana (40 min)", v[(P, "D19")], 40 / 60)
ok("G19 Informática no total (40+80+10+15)", v[(P, "G19")], 145 / 60)
ok("D23 Atualidades no domingo da semana", v[(P, "D23")], 25 / 60)
ok("A25 9ª matéria aparece no Painel", v[(P, "A25")], "Ética")
ok("F25 matéria sem meta", v[(P, "F25")], "Sem meta")
ok("E25 % da meta vazio sem meta", v[(P, "E25")], "")
ok("I25 % do peso 1,5/14,5", v[(P, "I25")], 1.5 / 14.5)
ok("L25 % acerto Ética 2/3", v[(P, "L25")], 2 / 3)
ok("Registro H10 acertos sem questões -> vazio", v[(R, "H10")], "")
ok("Revisões A9 sem data -> vazio", v[(V, "A9")], "")
ok("Revisões A8 Ética 01/10", v[(V, "A8")], s(date(2026, 10, 1)))
ok("Revisões L8 01/10+30 = 31/10 já passou", v[(V, "L8")], "Pendente")
pend = 0
for d, _, _, tipo, *_ in REGS:
    if tipo == "Teoria" and d:
        pend += sum(1 for n in (1, 7, 30) if d + timedelta(days=n) <= HOJE)
ok("B14 pendentes", v[(P, "B14")], pend)
ok("B10 horas na semana", v[(P, "B10")], (40 + 25) / 60)

# ---- XML: formatos, validações, gráfico ----
z = zipfile.ZipFile(gerar.SAIDA)
nomes = z.namelist()
wbx = z.read("xl/workbook.xml").decode()
print("abas:", re.findall(r'<sheet name="([^"]+)"', wbx))
estilos = z.read("xl/styles.xml").decode()
print("formatos:", re.findall(r'formatCode="([^"]+)"', estilos))
for n in sorted(x for x in nomes if x.startswith("xl/worksheets/sheet")):
    xml = z.read(n).decode()
    for dv in re.findall(r"<dataValidation [^>]*>.*?</dataValidation>", xml):
        tipo = re.search(r'type="(\w+)"', dv).group(1)
        print(n, tipo, re.search(r'sqref="([^"]+)"', dv).group(1), re.findall(r"<formula1>(.*?)</formula1>", dv))
        if tipo == "date":
            falhas.append("validação de data em " + n)
for n in nomes:
    if "charts/chart" in n:
        xml = z.read(n).decode()
        print(n, re.findall(r"<c:f>(.*?)</c:f>", xml))
print("\nFALHAS:", falhas or "nenhuma")
sys.exit(1 if falhas else 0)
