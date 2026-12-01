"""Teste extra da revisão: casos de borda numa cópia separada, conferidos com contas feitas à mão.

Uso: python testes/revisao_extra.py   (gera testes/revisao-extra.xlsx, recalcula com calcular.py e confere)
"""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))
import gerar  # noqa: E402

HOJE = date.today()
d = lambda n: HOJE + timedelta(days=n)

# 16 produtos (gráfico mostra os 15 maiores); um com código numérico; um com mínimo 0 e sem movimento
PRODUTOS = [(f"A{i:02d}", f"Item {i:02d}", "Teste", "un", 5, 2.5 + i, 4.0 + i) for i in range(1, 15)]
PRODUTOS += [(101, "Produto código numérico", "Teste", "cx", 3, 10, 15),
             ("Z00", "Sem movimento mínimo zero", "Teste", "un", 0, 1, 2)]

MOVS = [
    (d(-10), "A01", "Saída", 4, "LX", None, "saída antes da entrada do lote"),
    (d(-9), "A01", "Entrada", 10, "LX", d(0), "vence hoje"),
    (d(-8), "A02", "Entrada", 5, "LY", None, "entrada sem validade"),
    (d(-7), "A02", "Entrada", 7, "LY", d(30), "segunda entrada com validade: 30 dias"),
    (d(-6), "A03", "Entrada", 8, "LZ", d(31), "31 dias: OK"),
    (d(-6), "A03", "Saída", 9, "LZ", None, "saiu mais do que entrou"),
    (d(-5), "A04", "Entrada", 6, None, d(-1), "validade sem lote, venceu ontem"),
    (d(-5), "A04", "Saída", 2, None, None, "saída sem lote"),
    (d(-4), "A05", "Entrada", 3, "TX", "15/12/2026", "validade digitada como texto"),
    (d(-4), "X99", "Entrada", 50, "Q", d(5), "código não cadastrado"),
    (d(-3), 101, "Entrada", 12.5, "N1", d(200), "código numérico, decimal"),
    (d(-3), 101, "Saída", 0.25, "N1", None, ""),
] + [(d(-2), f"A{i:02d}", "Entrada", i, None, None, "") for i in range(6, 15)]

falhas = []


def confere(nome, obtido, esperado):
    if isinstance(esperado, (int, float)) and isinstance(obtido, (int, float)):
        ok = abs(obtido - esperado) < 1e-6
    else:
        ok = obtido == esperado
    print(("OK   " if ok else "FALHA") + f" {nome}: obtido={obtido!r} esperado={esperado!r}")
    if not ok:
        falhas.append(nome)


def main():
    xlsx, js = AQUI / "revisao-extra.xlsx", AQUI / "revisao-extra.json"
    gerar.montar(PRODUTOS, MOVS).save(xlsx)
    subprocess.run([sys.executable, "-W", "ignore", str(RAIZ / "calcular.py"), str(xlsx), str(js)], check=True)
    v = json.loads(js.read_text(encoding="utf-8"))
    g = lambda ref: v.get(ref)

    erros = {k: x for k, x in v.items() if isinstance(x, str) and x.startswith("ERRO")}
    confere("nenhuma célula com erro", len(erros), 0)
    for k, x in list(erros.items())[:10]:
        print("     ", k, x)

    # Estoque, à mão
    saldo = {"A01": 10 - 4, "A02": 12, "A03": 8 - 9, "A04": 6 - 2, "A05": 3, 101: 12.25, "Z00": 0}
    saldo.update({f"A{i:02d}": i for i in range(6, 15)})
    linha = {p[0]: gerar.P_INI + i for i, p in enumerate(PRODUTOS)}
    custo = {p[0]: p[5] for p in PRODUTOS}
    venda = {p[0]: p[6] for p in PRODUTOS}
    minimo = {p[0]: p[4] for p in PRODUTOS}
    for cod in ("A01", "A02", "A03", "A04", "A05", 101, "Z00", "A14"):
        r = linha[cod]
        confere(f"Estoque!H{r} saldo {cod}", g(f"ESTOQUE!H{r}"), saldo[cod])
        confere(f"Estoque!J{r} valor custo {cod}", g(f"ESTOQUE!J{r}"), saldo[cod] * custo[cod])
        confere(f"Estoque!K{r} valor venda {cod}", g(f"ESTOQUE!K{r}"), saldo[cod] * venda[cod])
        confere(f"Estoque!L{r} situação {cod}", g(f"ESTOQUE!L{r}"), "Repor" if saldo[cod] <= minimo[cod] else "OK")
    confere("Estoque!M8 lotes vencidos A04", g(f"ESTOQUE!M{linha['A04']}"), 1)
    confere("Movimentações!C14 código não cadastrado", g("MOVIMENTAÇÕES!C14"), "Código não cadastrado")

    # Validade, à mão (ordem = ordem da primeira entrada com validade)
    lotes = [  # código, lote, entrou, saiu, dias, situação
        ("A01", "LX", 10, 4, 0, "Vence em 30 dias"),
        ("A02", "LY", 12, 0, 30, "Vence em 30 dias"),
        ("A03", "LZ", 8, 9, 31, "Esgotado"),
        ("A04", "(sem lote)", 6, 0, -1, "Vencido"),
        ("A05", "TX", 3, 0, "data?", "Confira a data"),  # validade digitada como texto aparece com aviso
        ("X99", "Q", 50, 0, 5, "Vence em 30 dias"),
        (101, "N1", 12.5, 0.25, 200, "OK"),
    ]
    for i, (cod, lote, e, s, dias, sit) in enumerate(lotes):
        r = gerar.V_INI + i
        confere(f"Validade!A{r} código", g(f"VALIDADE!A{r}"), cod)
        confere(f"Validade!C{r} lote", g(f"VALIDADE!C{r}"), lote)
        confere(f"Validade!E{r} entrou", g(f"VALIDADE!E{r}"), e)
        confere(f"Validade!F{r} saiu", g(f"VALIDADE!F{r}"), s)
        confere(f"Validade!G{r} restante", g(f"VALIDADE!G{r}"), e - s)
        confere(f"Validade!H{r} dias", g(f"VALIDADE!H{r}"), dias)
        confere(f"Validade!I{r} situação", g(f"VALIDADE!I{r}"), sit)
    confere(f"Validade!A{gerar.V_INI + len(lotes)} vazio (fim da lista)",
            g(f"VALIDADE!A{gerar.V_INI + len(lotes)}"), None)

    # Resumo
    confere("Resumo!B4 produtos", g("RESUMO!B4"), len(PRODUTOS))
    confere("Resumo!B5 movimentações", g("RESUMO!B5"), len(MOVS))
    confere("Resumo!B6 itens", g("RESUMO!B6"), sum(saldo.values()))
    confere("Resumo!B7 valor custo", g("RESUMO!B7"), sum(saldo[c] * custo[c] for c in saldo))
    repor = [p[0] for p in PRODUTOS if saldo[p[0]] <= minimo[p[0]]]
    confere("Resumo!B9 repor", g("RESUMO!B9"), len(repor))
    confere("Resumo!B10 vencidos", g("RESUMO!B10"), 1)
    confere("Resumo!B11 vencem em 30 dias", g("RESUMO!B11"), 3)
    for i, cod in enumerate(repor):
        confere(f"Resumo!A{15 + i} repor", g(f"RESUMO!A{15 + i}"), cod)
        confere(f"Resumo!E{15 + i} falta", g(f"RESUMO!E{15 + i}"), minimo[cod] - saldo[cod])
    nomes = {p[0]: p[1] for p in PRODUTOS}
    ordem = sorted(saldo, key=lambda c: (-saldo[c], -linha[c]))[:15]
    for i, cod in enumerate(ordem):
        confere(f"Resumo!G{5 + i} gráfico", g(f"RESUMO!G{5 + i}"), nomes[cod])
        confere(f"Resumo!H{5 + i} gráfico saldo", g(f"RESUMO!H{5 + i}"), saldo[cod])
    print(f"\n{len(falhas)} falha(s)" if falhas else "\nTudo confere.")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
