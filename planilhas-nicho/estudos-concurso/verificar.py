"""Confere a planilha com a biblioteca formulas (recalcula sem Excel).

1. Arquivo de entrega (só a linha de exemplo): nenhuma célula calculada com erro; valores do exemplo.
2. Cópia de teste (teste/teste.xlsx) com registros extras e semana fixa: confere contra contas à mão.
Uso: python verificar.py
"""
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import formulas

import gerar

AQUI = Path(__file__).parent
HOJE = date.today()
BASE = date(1899, 12, 30)
ERROS = ("#VALUE!", "#NAME?", "#REF!", "#DIV/0!", "#N/A", "#NUM!", "#NULL!")


def calcular(caminho):
    t = time.time()
    xl = formulas.ExcelModel().loads(str(caminho)).finish()
    sol = xl.calculate()
    print(f"  calculado em {time.time() - t:.0f}s")
    nome = caminho.name.upper()
    vals = {}
    for k, v in sol.items():
        if "!" not in k or ":" in k.split("!")[1]:
            continue
        aba, cel = k.split("]")[1].split("!")
        vals[(aba.strip("'").upper(), cel.upper())] = v.value[0, 0] if hasattr(v, "value") else v
    assert vals, nome
    return vals


def num(v):
    return float(v) if v not in ("", None) else 0.0


def serial(d):
    return (d - BASE).days


falhas = []


def confere(rotulo, obtido, esperado, tol=1e-6):
    if isinstance(esperado, str):
        ok = str(obtido) == esperado
    else:
        try:
            ok = abs(float(obtido) - float(esperado)) <= tol
        except (TypeError, ValueError):
            ok = False
    print(f"  {'OK ' if ok else 'ERRO'} {rotulo}: obtido={obtido!r} esperado={esperado!r}")
    if not ok:
        falhas.append(rotulo)


def sem_erros(vals, rotulo):
    ruins = [(k, v) for k, v in vals.items() if isinstance(v, str) and v in ERROS
             or (hasattr(v, "__class__") and type(v).__name__ == "XlError")]
    ruins = [(k, str(v)) for k, v in ruins]
    print(f"  {rotulo}: {len(ruins)} células com erro")
    for k, v in ruins[:10]:
        print("   ", k, v)
    if ruins:
        falhas.append(rotulo + " com erro")


# ---------- 1. Arquivo de entrega ----------
print("1. Arquivo de entrega:", gerar.SAIDA.name)
v = calcular(gerar.SAIDA)
sem_erros(v, "entrega")
P, R, V = "PAINEL", "REGISTRO", "REVISÕES"
confere("Registro H5 (% acerto 7/10)", v[(R, "H5")], 0.7)
confere("Registro I5 (90 min = 1,5 h)", v[(R, "I5")], 1.5)
confere("Registro H6 vazio", v[(R, "H6")], "")
confere("Painel B9 total de horas", v[(P, "B9")], 1.5)
confere("Painel B8 dias até a prova", v[(P, "B8")], max(0, (gerar.DATA_PROVA - HOJE).days))
seg = HOJE - timedelta(days=HOJE.weekday())
confere("Painel B6 segunda da semana atual", v[(P, "B6")], serial(seg))
confere("Painel G20 Dir. Constitucional total", v[(P, "G20")], 1.5)
confere("Painel L20 % acerto Dir. Constitucional", v[(P, "L20")], 0.7)
confere("Painel A25 (linha vazia, 9ª matéria)", v[(P, "A25")], "")
confere("Revisões D5 (28/11 + 1)", v[(V, "D5")], serial(date(2026, 11, 29)))
confere("Revisões J5 (28/11 + 30)", v[(V, "J5")], serial(date(2026, 12, 28)))
sit = lambda d: "Pendente" if d <= HOJE else "Agendada"
confere("Revisões F5", v[(V, "F5")], sit(date(2026, 11, 29)))
confere("Revisões L5", v[(V, "L5")], sit(date(2026, 12, 28)))
confere("Revisões A6 vazio", v[(V, "A6")], "")
pend_ex = sum(1 for d in (1, 7, 30) if date(2026, 11, 28) + timedelta(days=d) <= HOJE)
confere("Painel B14 revisões pendentes", v[(P, "B14")], pend_ex)

# ---------- 2. Cópia de teste ----------
print("\n2. Cópia de teste com registros extras")
SEMANA = date(2026, 11, 25)              # quarta: semana 23/11 a 29/11
REGS = [
    (date(2026, 11, 22), "Língua Portuguesa", "Crase", "Teoria", 60, 0, 0),           # domingo: fora da semana
    (date(2026, 11, 23), "Língua Portuguesa", "Concordância verbal", "Teoria", 120, 20, 15),
    (date(2026, 11, 24), "Raciocínio Lógico", "Proposições", "Questões", 45, 30, 18),
    (date(2026, 11, 29), "Língua Portuguesa", "Crase", "Revisão", 30, 10, 9),          # domingo: dentro
    (date(2026, 11, 30), "Informática", "Excel", "Teoria", 50, 0, 0),                  # segunda seguinte: fora
    (date(2026, 11, 26), "Raciocínio Lógico", "Questões mistas", "Questões", 60, 12, 14),  # acertos > questões
]
teste = AQUI / "teste" / "teste.xlsx"
teste.parent.mkdir(exist_ok=True)
gerar.montar(registros=REGS, data_prova=date(2027, 1, 10), semana=SEMANA,
             feitas=[(5, "E"), (6, "H")]).save(teste)
t = calcular(teste)
sem_erros({k: x for k, x in t.items() if k != (R, "H10")}, "teste")

ini, fim = date(2026, 11, 23), date(2026, 11, 29)


def horas(mat, so_semana):
    return sum(m for d, mt, _, _, m, _, _ in REGS if mt == mat and (not so_semana or ini <= d <= fim)) / 60


confere("Painel B6 início da semana", t[(P, "B6")], serial(ini))
confere("Painel C6 fim da semana", t[(P, "C6")], serial(fim))
confere("Painel D17 Português na semana", t[(P, "D17")], horas("Língua Portuguesa", True))   # 2,5 h
confere("Painel G17 Português no total", t[(P, "G17")], horas("Língua Portuguesa", False))   # 3,5 h
confere("Painel D18 Raciocínio na semana", t[(P, "D18")], horas("Raciocínio Lógico", True))  # 1,75 h
confere("Painel F17 situação Português (meta 4)", t[(P, "F17")], "Abaixo da meta")
confere("Painel E18 % da meta Raciocínio (1,75/2)", t[(P, "E18")], 1.75 / 2)
confere("Painel L17 % acerto Português", t[(P, "L17")], (15 + 9) / (20 + 10))
total_h = sum(r[4] for r in REGS) / 60
confere("Painel B9 total de horas", t[(P, "B9")], total_h)
confere("Painel H17 % das horas Português", t[(P, "H17")], horas("Língua Portuguesa", False) / total_h)
confere("Painel I17 % do peso Português (2/13)", t[(P, "I17")], 2 / 13)
confere("Painel B10 horas na semana", t[(P, "B10")], sum(r[4] for r in REGS if ini <= r[0] <= fim) / 60)
confere("Painel B11 meta da semana", t[(P, "B11")], sum(m[2] for m in gerar.MATERIAS))
confere("Painel B12 questões", t[(P, "B12")], sum(r[5] for r in REGS))
confere("Painel B13 % acerto geral", t[(P, "B13")], sum(r[6] for r in REGS) / sum(r[5] for r in REGS))
confere("Painel B8 dias até 10/01/2027", t[(P, "B8")], max(0, (date(2027, 1, 10) - HOJE).days))
confere("Registro H10 acertos > questões", t[(R, "H10")], "Confira")
confere("Registro H7 (18/30)", t[(R, "H7")], 0.6)
confere("Revisões A7 (Questões não gera revisão)", t[(V, "A7")], "")
confere("Revisões G6 (23/11 + 7)", t[(V, "G6")], serial(date(2026, 11, 30)))
confere("Revisões F5 marcada Sim", t[(V, "F5")], "Feita")
confere("Revisões I6 marcada Sim", t[(V, "I6")], "Feita")
confere("Revisões F6 (24/11 já passou)", t[(V, "F6")], "Pendente" if date(2026, 11, 24) <= HOJE else "Agendada")
# Pendentes esperadas: revisões de Teoria cuja data <= hoje e não marcadas
pend = 0
for i, (d, _, _, tipo, *_r) in enumerate(REGS):
    if tipo != "Teoria":
        continue
    for dias, col in ((1, "E"), (7, "H"), (30, "K")):
        if (5 + i, col) in [(5, "E"), (6, "H")]:
            continue
        if d + timedelta(days=dias) <= HOJE:
            pend += 1
confere("Painel B14 revisões pendentes", t[(P, "B14")], pend)

print("\nFALHAS:", falhas if falhas else "nenhuma")
sys.exit(1 if falhas else 0)
