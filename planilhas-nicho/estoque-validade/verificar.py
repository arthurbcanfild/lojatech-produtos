"""Confere a planilha recalculada pela biblioteca formulas contra contas feitas à mão em Python.

Uso: python verificar.py
  1. gera saida/ (entrega) e testes/estoque-demo.xlsx (8 produtos, 21 movimentações)
  2. recalcula os dois com calcular.py (JSON em testes/)
  3. confere valores e procura erros (#VALUE!, #NAME?, #REF!, #DIV/0!...)
"""
import json
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import gerar

AQUI = Path(__file__).parent
TESTES = AQUI / "testes"
DEMO = TESTES / "estoque-demo.xlsx"
falhas = []


def recalcular(xlsx, js):
    subprocess.run([sys.executable, "-W", "ignore", str(AQUI / "calcular.py"), str(xlsx), str(js)], check=True)
    return json.loads(js.read_text(encoding="utf-8"))


def confere(nome, obtido, esperado):
    ok = (abs(float(obtido) - float(esperado)) < 1e-6) if isinstance(esperado, (int, float)) and isinstance(obtido, (int, float)) \
        else obtido == esperado
    print(("OK   " if ok else "FALHA") + f" {nome}: obtido={obtido!r} esperado={esperado!r}")
    if not ok:
        falhas.append(nome)


def erros(d, rotulo):
    achados = {k: v for k, v in d.items() if isinstance(v, str) and v.startswith("ERRO")}
    confere(f"{rotulo}: nenhuma célula com erro", len(achados), 0)
    for k, v in list(achados.items())[:10]:
        print("     ", k, v)


def esperado_demo():
    hoje = date.today()
    prod = {p[0]: p for p in gerar.DEMO_PRODUTOS}
    ent, sai = defaultdict(float), defaultdict(float)
    lotes = {}  # chave -> [codigo, lote, validade, entrou, saiu]
    for i, (dt, cod, tipo, qtd, lote, val, obs) in enumerate(gerar.DEMO_MOVS):
        chave = f"{cod}|{lote}" if lote else f"{cod}|#{gerar.M_INI + i}"
        (ent if tipo == "Entrada" else sai)[cod] += qtd
        if tipo == "Entrada" and val and chave not in lotes:
            lotes[chave] = [cod, lote, val, 0.0, 0.0]
    for dt, cod, tipo, qtd, lote, val, obs in gerar.DEMO_MOVS:
        chave = f"{cod}|{lote}"
        if chave in lotes:
            lotes[chave][3 if tipo == "Entrada" else 4] += qtd
    estoque = {}
    for cod, p in prod.items():
        saldo = ent[cod] - sai[cod]
        estoque[cod] = dict(saldo=saldo, minimo=p[4], valor_custo=saldo * p[5], valor_venda=saldo * p[6],
                            situacao="Repor" if saldo <= p[4] else "OK")
    validade = []
    for cod, lote, val, e, s in lotes.values():
        dias = (val - hoje).days
        resto = e - s
        sit = "Esgotado" if resto <= 0 else "Vencido" if dias < 0 else "Vence em 30 dias" if dias <= 30 else "OK"
        validade.append(dict(cod=cod, lote=lote, val=val, entrou=e, saiu=s, resto=resto, dias=dias, sit=sit))
    return estoque, validade


def main():
    subprocess.run([sys.executable, str(AQUI / "gerar.py")], check=True)
    subprocess.run([sys.executable, str(AQUI / "gerar.py"), "--demo", str(DEMO)], check=True)

    print("\n== Planilha de entrega (só a linha de exemplo) ==")
    d = recalcular(gerar.SAIDA, TESTES / "entrega.json")
    erros(d, "entrega")
    confere("Estoque!H5 saldo do exemplo", d.get("ESTOQUE!H5"), 24)
    confere("Estoque!J5 valor a custo do exemplo", d.get("ESTOQUE!J5"), round(24 * 4.89, 2))
    confere("Estoque!L5 situação do exemplo", d.get("ESTOQUE!L5"), "OK")
    confere("Validade!A6 vazio (só 1 lote)", d.get("VALIDADE!A6"), None)
    confere("Resumo!B4 produtos cadastrados", d.get("RESUMO!B4"), 1)
    confere("Resumo!B5 movimentações", d.get("RESUMO!B5"), 1)
    confere("Estoque!A6 vazio", d.get("ESTOQUE!A6"), None)

    print("\n== Cópia de teste (8 produtos, 21 movimentações) ==")
    d = recalcular(DEMO, TESTES / "demo.json")
    erros(d, "demo")
    est, val = esperado_demo()
    for i, (cod, e) in enumerate(est.items()):
        r = gerar.P_INI + i
        confere(f"Estoque!H{r} saldo {cod}", d.get(f"ESTOQUE!H{r}"), e["saldo"])
        confere(f"Estoque!J{r} valor a custo {cod}", d.get(f"ESTOQUE!J{r}"), e["valor_custo"])
        confere(f"Estoque!L{r} situação {cod}", d.get(f"ESTOQUE!L{r}"), e["situacao"])
    n_lotes = sum(1 for r in range(gerar.V_INI, gerar.V_FIM + 1) if d.get(f"VALIDADE!A{r}"))
    confere("Validade: quantidade de lotes", n_lotes, len(val))
    for i, v in enumerate(val):
        r = gerar.V_INI + i
        confere(f"Validade!C{r} lote", d.get(f"VALIDADE!C{r}"), v["lote"])
        confere(f"Validade!G{r} restante {v['lote']}", d.get(f"VALIDADE!G{r}"), v["resto"])
        confere(f"Validade!H{r} dias {v['lote']}", d.get(f"VALIDADE!H{r}"), v["dias"])
        confere(f"Validade!I{r} situação {v['lote']}", d.get(f"VALIDADE!I{r}"), v["sit"])

    tot_itens = sum(e["saldo"] for e in est.values())
    confere("Resumo!B4 produtos", d.get("RESUMO!B4"), len(gerar.DEMO_PRODUTOS))
    confere("Resumo!B5 movimentações", d.get("RESUMO!B5"), len(gerar.DEMO_MOVS))
    confere("Resumo!B6 total de itens", d.get("RESUMO!B6"), tot_itens)
    confere("Resumo!B7 valor a custo", d.get("RESUMO!B7"), sum(e["valor_custo"] for e in est.values()))
    confere("Resumo!B8 valor a preço de venda", d.get("RESUMO!B8"), sum(e["valor_venda"] for e in est.values()))
    repor = [c for c, e in est.items() if e["situacao"] == "Repor"]
    confere("Resumo!B9 produtos para repor", d.get("RESUMO!B9"), len(repor))
    confere("Resumo!B10 lotes vencidos", d.get("RESUMO!B10"), sum(v["sit"] == "Vencido" for v in val))
    confere("Resumo!B11 lotes a vencer em 30 dias", d.get("RESUMO!B11"), sum(v["sit"] == "Vence em 30 dias" for v in val))
    for i, cod in enumerate(repor):
        r = 15 + i
        confere(f"Resumo!A{r} repor", d.get(f"RESUMO!A{r}"), cod)
        confere(f"Resumo!E{r} falta", d.get(f"RESUMO!E{r}"), est[cod]["minimo"] - est[cod]["saldo"])
    confere(f"Resumo!A{15 + len(repor)} vazio", d.get(f"RESUMO!A{15 + len(repor)}"), None)
    nomes = {p[0]: p[1] for p in gerar.DEMO_PRODUTOS}
    ordem = sorted(est, key=lambda c: est[c]["saldo"], reverse=True)
    for i, cod in enumerate(ordem):
        r = 5 + i
        confere(f"Resumo!G{r} gráfico", d.get(f"RESUMO!G{r}"), nomes[cod])
        confere(f"Resumo!H{r} gráfico saldo", d.get(f"RESUMO!H{r}"), est[cod]["saldo"])
    vencidos_p001 = sum(1 for v in val if v["cod"] == "P001" and v["sit"] == "Vencido")
    confere("Estoque!M5 lotes vencidos P001", d.get("ESTOQUE!M5"), vencidos_p001)

    print(f"\n{len(falhas)} falha(s)" if falhas else "\nTudo confere.")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
