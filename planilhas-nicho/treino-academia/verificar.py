"""Confere a planilha com a biblioteca formulas (recalcula o xlsx sem Excel).

Uso:  python verificar.py [pasta_temporaria]
1. Arquivo de entrega (só a linha de exemplo): sem erros nas células calculadas e valores do exemplo.
2. Cópia de teste com registros extras (fora de ordem, mesmo dia, sem data, carga 0, exercício
   repetido nos Treinos): toda a Evolução, a série semanal e o resumo do Gráfico conferidos contra
   uma conta feita em Python.
O arquivo de entrega não é alterado: a cópia de teste é gerada do zero por gerar.construir().
"""
import sys
import tempfile
import warnings
from datetime import date, timedelta
from pathlib import Path

warnings.filterwarnings("ignore")
import formulas  # noqa: E402

import gerar  # noqa: E402

BASE = date(1899, 12, 30)
serial = lambda d: (d - BASE).days
ERROS = ("#VALUE!", "#NAME?", "#REF!", "#DIV/0!", "#NUM!", "#NULL!")


class Calc:
    def __init__(self, caminho):
        xl = formulas.ExcelModel().loads(str(caminho)).finish()
        sol = xl.calculate()
        self.v = {}
        for k, val in sol.items():
            k = str(k)
            if "!" not in k or ":" in k.split("!")[1]:
                continue
            folha, cel = k.rsplit("!", 1)
            folha = folha.split("]", 1)[1].rstrip("'")
            x = val.value[0][0] if hasattr(val, "value") else val
            self.v[(folha.upper(), cel.upper())] = x

    def __call__(self, folha, cel):
        x = self.v.get((folha.upper(), cel.upper()), "")
        if type(x).__name__ == "XlEmpty" or str(x) == "empty":
            return ""
        if hasattr(x, "item"):
            x = x.item()
        return x


def referencia(treinos, registros, selecionado):
    """Mesmas contas da planilha, feitas em Python."""
    regs = []
    for d, t, ex, carga, ser, reps, _ in registros:
        vol = carga * ser * reps if None not in (ex, carga, ser, reps) else None
        regs.append(dict(d=d, ex=ex, c=carga, vol=vol))
    datas = [r["d"] for r in regs if r["d"]]
    ult_geral = max(datas) if datas else None
    evo, vistos = [], set()
    for t, ex, _, _ in treinos:
        if ex in vistos:
            evo.append(None)
            continue
        vistos.add(ex)
        val = [r for r in regs if r["ex"] == ex and r["d"] and r["c"] is not None]
        if not val:
            evo.append(dict(ex=ex, n=0))
            continue
        d1 = min(r["d"] for r in val)
        d2 = max(r["d"] for r in val)
        c1 = max(r["c"] for r in regs if r["ex"] == ex and r["d"] == d1 and r["c"] is not None)
        c2 = max(r["c"] for r in regs if r["ex"] == ex and r["d"] == d2 and r["c"] is not None)
        maior = max(r["c"] for r in val)
        v4 = sum(r["vol"] or 0 for r in regs if r["ex"] == ex and r["d"] and ult_geral - timedelta(28) < r["d"] <= ult_geral)
        vt = sum(r["vol"] or 0 for r in regs if r["ex"] == ex and r["d"])
        evo.append(dict(ex=ex, n=len(val), d1=d1, c1=c1, d2=d2, c2=c2, maior=maior, var=c2 - c1,
                        pct=(c2 - c1) / c1 if c1 else "", v4=v4, vt=vt))
    sel = [r for r in regs if r["ex"] == selecionado and r["d"] and r["c"] is not None]
    semanas = []
    if sel:
        ult = max(r["d"] for r in sel)
        seg = ult - timedelta(ult.weekday())
        for i in range(gerar.SEMANAS):
            ini = seg - timedelta(7 * (gerar.SEMANAS - 1 - i))
            fim = ini + timedelta(6)
            na = [r for r in regs if r["ex"] == selecionado and r["d"] and ini <= r["d"] <= fim]
            cargas = [r["c"] for r in na if r["c"] is not None]
            semanas.append(dict(ini=ini, n=len(cargas), c=max(cargas) if cargas else "#N/A",
                                vol=sum(r["vol"] or 0 for r in na)))
    return evo, semanas, ult_geral


class Placar:
    def __init__(self):
        self.ok = self.falhas = 0

    def igual(self, nome, obtido, esperado):
        if isinstance(esperado, date):
            esperado = serial(esperado)
        if isinstance(esperado, (int, float)) and isinstance(obtido, (int, float)):
            bate = abs(obtido - esperado) < 1e-9
        else:
            bate = str(obtido) == str(esperado)
        if bate:
            self.ok += 1
        else:
            self.falhas += 1
            print(f"  FALHOU {nome}: planilha={obtido!r} esperado={esperado!r}")
        return bate


def erros(calc):
    """Todos os erros; quem chama filtra o #N/A proposital da coluna D de Dados do gráfico."""
    achados = []
    for (folha, cel), x in calc.v.items():
        s = str(x)
        if s in ERROS or s == "#N/A":
            achados.append(f"{folha}!{cel}={s}")
    return achados


def conferir(calc, treinos, registros, placar, selecionado):
    evo, semanas, ult_geral = referencia(treinos, registros, selecionado)
    placar.igual("Evolução!B4", calc("EVOLUÇÃO", "B4"), ult_geral if ult_geral else "")
    for i in range(gerar.T_FIM - gerar.T_INI + 1):
        r = gerar.E_INI + i
        e = evo[i] if i < len(evo) else None
        g = lambda col: calc("EVOLUÇÃO", f"{col}{r}")
        if e is None:
            placar.igual(f"Evolução!A{r}", g("A"), "")
            continue
        placar.igual(f"Evolução!A{r}", g("A"), e["ex"])
        placar.igual(f"Evolução!C{r}", g("C"), e["n"])
        if e["n"] == 0:
            for col in "DEFGHIJKL":
                placar.igual(f"Evolução!{col}{r}", g(col), "")
            continue
        for col, chave in zip("DEFGHIJKL", ["d1", "c1", "d2", "c2", "maior", "var", "pct", "v4", "vt"]):
            placar.igual(f"Evolução!{col}{r} ({e['ex']})", g(col), e[chave])
    for i, s in enumerate(semanas):
        r = gerar.S_INI + i
        placar.igual(f"Dados!A{r}", calc("DADOS DO GRÁFICO", f"A{r}"), s["ini"])
        placar.igual(f"Dados!C{r}", calc("DADOS DO GRÁFICO", f"C{r}"), s["n"])
        placar.igual(f"Dados!D{r}", calc("DADOS DO GRÁFICO", f"D{r}"), s["c"])
        placar.igual(f"Dados!E{r}", calc("DADOS DO GRÁFICO", f"E{r}"), s["vol"])
    return evo, semanas


def main():
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
    pasta.mkdir(parents=True, exist_ok=True)
    placar = Placar()

    # 1. Arquivo de entrega, recém-gerado
    gerar.main()
    calc = Calc(gerar.SAIDA)
    print("Entrega:", gerar.SAIDA)
    achados = [a for a in erros(calc) if not a.startswith("DADOS DO GRÁFICO!D")]
    print("  erros nas células calculadas:", achados or "nenhum")
    placar.igual("erros na entrega", len(achados), 0)
    # Conta à mão da linha de exemplo: 40 kg x 4 séries x 10 repetições
    placar.igual("Registro!H5 volume do exemplo", calc("REGISTRO", "H5"), 40 * 4 * 10)
    placar.igual("Registro!D5 alvo", calc("REGISTRO", "D5"), "4 x 8-10")
    placar.igual("Registro!H6 vazio", calc("REGISTRO", "H6"), "")
    conferir(calc, gerar.TREINOS, gerar.REGISTRO_EXEMPLO, placar, "Supino reto (barra)")
    placar.igual("Gráfico!B6 registros", calc("GRÁFICO", "B6"), 1)
    nas = sum(1 for i in range(gerar.SEMANAS) if str(calc("DADOS DO GRÁFICO", f"D{gerar.S_INI + i}")) == "#N/A")
    print(f"  Dados do gráfico: {gerar.SEMANAS - nas} semana(s) com ponto, {nas} #N/A (semana sem registro, esperado)")

    # 2. Cópia de teste com registros extras
    treinos = gerar.TREINOS + [("D", "Supino reto (barra)", 3, "6"), ("D", "Barra fixa", 3, "máx.")]
    sup, aga, bar = "Supino reto (barra)", "Agachamento livre", "Barra fixa"
    registros = gerar.REGISTRO_EXEMPLO + [
        (date(2026, 11, 20), "A", sup, 42.5, 4, 8, None),
        (date(2026, 10, 30), "A", sup, 37.5, 4, 10, "fora de ordem; dia 28 antes do último: fora das 4 semanas"),
        (date(2026, 11, 20), "A", sup, 45, 1, 5, "mesmo dia, carga maior"),
        (date(2026, 11, 10), "C", aga, 60, 4, 8, None),
        (date(2026, 10, 1), "C", aga, 50, 4, 8, "fora das 4 semanas"),
        (date(2026, 11, 25), "C", aga, 70, 4, None, "sem repetições: sem volume"),
        (None, "B", "Puxada frontal", 50, 4, 10, "sem data: não conta"),
        (date(2026, 11, 26), "D", bar, 0, 3, 8, "sem peso"),
        (date(2026, 11, 12), "D", bar, 0, 3, 6, None),
        (date(2026, 11, 4), "A", sup, None, 4, 10, "sem carga: não conta nem vira ponto 0 no gráfico"),
    ]
    teste = pasta / "teste-treino.xlsx"
    gerar.construir(treinos, registros, exercicio_grafico=sup).save(teste)
    calc = Calc(teste)
    print("Cópia de teste:", teste)
    achados = [a for a in erros(calc) if not a.startswith("DADOS DO GRÁFICO!D")]
    print("  erros nas células calculadas:", achados or "nenhum")
    placar.igual("erros no teste", len(achados), 0)
    conferir(calc, treinos, registros, placar, sup)

    # Contas à mão, uma a uma, impressas para conferência
    linha = {ex: gerar.E_INI + i for i, (_, ex, _, _) in reversed(list(enumerate(treinos)))}
    s, a, b = linha[sup], linha[aga], linha[bar]
    mao = [
        ("Supino: registros", f"C{s}", 4),
        ("Supino: primeira carga (30/10)", f"E{s}", 37.5),
        ("Supino: última carga (maior do dia 27/11)", f"G{s}", 40),
        ("Supino: maior carga (45 em 20/11)", f"H{s}", 45),
        ("Supino: variação kg 40-37,5", f"I{s}", 2.5),
        ("Supino: variação % 2,5/37,5", f"J{s}", 2.5 / 37.5),
        ("Supino: volume 4 semanas 1600+1360+225", f"K{s}", 40 * 4 * 10 + 42.5 * 4 * 8 + 45 * 1 * 5),
        ("Supino: volume total (+1500 de 30/10)", f"L{s}", 1600 + 1360 + 225 + 1500),
        ("Agachamento: volume 4 semanas (só 10/11)", f"K{a}", 60 * 4 * 8),
        ("Agachamento: variação 70-50", f"I{a}", 20),
        ("Barra fixa: variação % em branco", f"J{b}", ""),
        ("Supino repetido no treino D: linha vazia", f"A{gerar.E_INI + len(gerar.TREINOS)}", ""),
    ]
    print("  contas à mão:")
    for nome, cel, esperado in mao:
        obtido = calc("EVOLUÇÃO", cel)
        bate = placar.igual(nome, obtido, esperado)
        print(f"    {'ok ' if bate else 'ERR'} {nome}: {obtido}")
    # Série semanal do Supino: semana de 23/11 (40 kg), de 16/11 (45 kg), de 02/11 (37,5 kg)
    semana = {calc("DADOS DO GRÁFICO", f"A{gerar.S_INI + i}"): gerar.S_INI + i for i in range(gerar.SEMANAS)}
    for seg, carga in ((date(2026, 11, 23), 40), (date(2026, 11, 16), 45), (date(2026, 10, 26), 37.5),
                       (date(2026, 11, 2), "#N/A")):  # 04/11 sem carga: semana sem ponto
        r = semana.get(serial(seg))
        obtido = calc("DADOS DO GRÁFICO", f"D{r}") if r else None
        bate = placar.igual(f"semana {seg:%d/%m}", obtido, carga)
        print(f"    {'ok ' if bate else 'ERR'} semana de {seg:%d/%m}: maior carga {obtido}")
    placar.igual("Gráfico!B9 maior carga", calc("GRÁFICO", "B9"), 45)
    placar.igual("Registro!H10 sem reps", calc("REGISTRO", "H11"), "")

    # 3. Planilha totalmente vazia (comprador apagou o exemplo e os treinos)
    vazia = pasta / "vazia-treino.xlsx"
    gerar.construir([], [], exercicio_grafico=None).save(vazia)
    calc = Calc(vazia)
    achados = [a for a in erros(calc) if not a.startswith("DADOS DO GRÁFICO!D")]
    print("Planilha vazia: erros nas células calculadas:", achados or "nenhum")
    placar.igual("erros na vazia", len(achados), 0)
    placar.igual("vazia: Evolução!B4", calc("EVOLUÇÃO", "B4"), "")
    placar.igual("vazia: Gráfico!B6", calc("GRÁFICO", "B6"), "")

    print(f"\nResultado:{placar.ok} conferências ok, {placar.falhas} falha(s)")
    sys.exit(1 if placar.falhas else 0)


if __name__ == "__main__":
    main()
