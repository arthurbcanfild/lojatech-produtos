"""Recalcula um xlsx com a biblioteca formulas (sem Excel) e grava os valores calculados em JSON.

Uso: python calcular.py <arquivo.xlsx> <saida.json>
JSON: {"Aba!A1": valor, ...} só para células com valor (vazias e "" ficam de fora).
"""
import json
import re
import sys
import time
from datetime import date, datetime

import formulas
import schedula as sh
from formulas.tokens.operand import XlError
import numpy as np


def limpar(v):
    if isinstance(v, np.ndarray):
        v = v.ravel()[0] if v.size else None
    if isinstance(v, (np.generic,)):
        v = v.item()
    if v is None or v is sh.EMPTY or (isinstance(v, str) and v == ""):
        return None
    if isinstance(v, XlError):
        return "ERRO:" + str(v)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    if isinstance(v, (int, float, bool, str)):
        return v
    return str(v)


def main(arq, saida):
    import warnings; warnings.simplefilter("ignore")
    t = time.time()
    xl = formulas.ExcelModel().loads(arq).finish()
    sol = xl.calculate()
    out = {}
    for chave, rng in sol.items():
        m = re.match(r"^'?\[(?P<livro>[^\]]+)\](?P<aba>.+?)'?!(?P<ref>[A-Z]+\d+(:[A-Z]+\d+)?)$", chave)
        if not m or ":" in m.group("ref"):
            continue
        v = limpar(rng.value)
        if v is None:
            continue
        aba = m.group("aba").upper()
        out[f"{aba}!{m.group('ref')}"] = v
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print(f"{len(out)} células, {time.time() - t:.0f}s -> {saida}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
