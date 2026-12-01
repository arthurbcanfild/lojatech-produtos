"""Gera a "Planilha de Controle de Estoque com Validade" (produto de entrega automática da LojaTech).

Uso (precisa de openpyxl):
  python gerar.py                      -> saida/Controle-de-Estoque-com-Validade.xlsx (entrega: 1 linha de exemplo)
  python gerar.py --demo <arquivo>     -> cópia com 8 produtos e 21 movimentações (prévia e testes)

Capacidade: 200 produtos, 1000 movimentações, 500 lotes com validade.
"""
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

SAIDA = Path(__file__).parent / "saida" / "Controle-de-Estoque-com-Validade.xlsx"

P_INI, P_FIM = 5, 204        # Produtos / Estoque (200 produtos)
M_INI, M_FIM = 5, 1004       # Movimentações (1000)
V_INI, V_FIM = 5, 504        # Validade (500 lotes)
N_REPOR = 20                 # linhas da lista "Produtos para repor" no Resumo
N_GRAF = 15                  # produtos no gráfico

ARIAL = "Arial"
AZUL_ESCURO = "1F3A5F"
AMARELO = PatternFill("solid", fgColor="FFF2B3")
CINZA = PatternFill("solid", fgColor="F2F4F7")
CAB = PatternFill("solid", fgColor=AZUL_ESCURO)
FINA = Side(style="thin", color="D0D5DD")
BORDA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
REAIS = '"R$" #,##0.00;-"R$" #,##0.00;"-"'
DATA = "dd/mm/yyyy"
QTD = "General"
PCT = "0.0%"

MOV = "'Movimentações'"
EST = "Estoque"
VAL = "Validade"


def faixa(aba, col, ini, fim):
    return f"{aba}!${col}${ini}:${col}${fim}"


M = lambda col: faixa(MOV, col, M_INI, M_FIM)
E = lambda col: faixa(EST, col, P_INI, P_FIM)
V = lambda col: faixa(VAL, col, V_INI, V_FIM)
PR = lambda col: faixa("Produtos", col, P_INI, P_FIM)


def fonte(**kw):
    return Font(name=ARIAL, **kw)


def titulo(ws, texto, sub=None):
    ws["A1"] = texto
    ws["A1"].font = fonte(size=16, bold=True, color=AZUL_ESCURO)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = fonte(size=10, color="475467")


def cabecalho(ws, linha, nomes, col_ini=1, altura=48):
    for i, nome in enumerate(nomes, start=col_ini):
        c = ws.cell(linha, i, nome)
        c.font = fonte(bold=True, color="FFFFFF")
        c.fill = CAB
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDA
    ws.row_dimensions[linha].height = altura


def entrada(c, valor=None, fmt=None):
    """Célula que o usuário preenche: fundo amarelo, texto azul."""
    if valor is not None:
        c.value = valor
    c.fill = AMARELO
    c.font = fonte(color="0000FF")
    c.border = BORDA
    if fmt:
        c.number_format = fmt


def calculada(c, formula, fmt=None, negrito=False):
    c.value = formula
    c.font = fonte(bold=negrito)
    c.border = BORDA
    if fmt:
        c.number_format = fmt


def larguras(ws, valores, col_ini=1):
    for i, w in enumerate(valores, start=col_ini):
        ws.column_dimensions[get_column_letter(i)].width = w


def texto_cor(cor, negrito=True, fundo=None):
    kw = {"font": Font(name=ARIAL, color=cor, bold=negrito)}
    if fundo:
        kw["fill"] = PatternFill("solid", fgColor=fundo, bgColor=fundo)
    return kw


# ---------------------------------------------------------------- abas

def aba_como_usar(wb):
    ws = wb.active
    ws.title = "Como usar"
    titulo(ws, "Controle de Estoque com Validade")
    linhas = [
        ("O que a planilha faz", True),
        ("Soma as entradas e saídas de cada produto, mostra o saldo atual, o valor parado em estoque e avisa", False),
        ("quando um produto chega no estoque mínimo. Também lista cada lote com validade e diz quantos dias faltam.", False),
        ("", False),
        ("Como preencher (só as células amarelas)", True),
        ("1. Produtos: um produto por linha, com um código que não se repete (ex.: P001), o estoque mínimo, o custo", False),
        ("   e o preço de venda. Até 200 produtos.", False),
        ("2. Movimentações: uma linha por entrada ou saída. Código e Tipo têm lista: clique na célula e escolha.", False),
        ("   Até 1000 movimentações. Datas no formato dd/mm/aaaa.", False),
        ("3. Lote e validade (em Movimentações): na entrada, informe o lote e a validade. Nas saídas, informe o", False),
        ("   mesmo lote para a planilha saber quanto sobrou dele. Saída sem lote baixa o estoque do produto,", False),
        ("   mas não baixa nenhum lote.", False),
        ("4. As abas Estoque, Validade e Resumo são calculadas. Não precisa digitar nada nelas.", False),
        ("5. A primeira linha de Produtos e de Movimentações é um exemplo. Pode escrever por cima ou apagar.", False),
        ("", False),
        ("Alertas", True),
        ("Estoque: \"Repor\" quando o saldo fica igual ou abaixo do estoque mínimo.", False),
        ("Validade: \"Vencido\" (passou da data e ainda tem saldo), \"Vence em 30 dias\", \"OK\" ou \"Esgotado\" (lote zerado).", False),
        ("Os dias para vencer contam a partir da data de hoje, que a planilha atualiza sozinha.", False),
        ("", False),
        ("Funciona no Google Planilhas, no Excel e no LibreOffice.", False),
    ]
    for i, (txt, negrito) in enumerate(linhas, start=3):
        c = ws.cell(i, 1, txt)
        c.font = fonte(size=12 if negrito else 10, bold=negrito, color=AZUL_ESCURO if negrito else "000000")
    ws.column_dimensions["A"].width = 110
    ws.sheet_view.showGridLines = False


def aba_produtos(wb):
    ws = wb.create_sheet("Produtos")
    titulo(ws, "Produtos", "Cadastre cada produto uma vez. O código não pode se repetir (fica vermelho se repetir).")
    cabecalho(ws, 4, ["Código", "Produto", "Categoria", "Unidade\n(un, kg, cx...)", "Estoque\nmínimo",
                      "Custo unitário\n(R$)", "Preço de venda\n(R$)", "Margem"])
    larguras(ws, [11, 36, 18, 13, 11, 15, 15, 10])
    dv_num = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                            error="Digite um número (sem R$).", showErrorMessage=True)
    ws.add_data_validation(dv_num)
    for col in "EFG":
        dv_num.add(f"{col}{P_INI}:{col}{P_FIM}")
    for r in range(P_INI, P_FIM + 1):
        for col in (1, 2, 3, 4):
            entrada(ws.cell(r, col))
        entrada(ws.cell(r, 5), fmt=QTD)
        entrada(ws.cell(r, 6), fmt=REAIS)
        entrada(ws.cell(r, 7), fmt=REAIS)
        calculada(ws.cell(r, 8), f'=IF(OR(F{r}="",G{r}=""),"",IF(G{r}=0,"",(G{r}-F{r})/G{r}))', PCT)
    rng = f"A{P_INI}:A{P_FIM}"
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'AND(A{P_INI}<>"",COUNTIF($A${P_INI}:$A${P_FIM},A{P_INI})>1)'],
                                                    **texto_cor("B42318", fundo="FDE2E1")))
    ws.freeze_panes = f"C{P_INI}"


def aba_movimentacoes(wb):
    ws = wb.create_sheet("Movimentações")
    titulo(ws, "Movimentações", "Uma linha por entrada ou saída. Preencha só as células amarelas.")
    cabecalho(ws, 4, ["Data", "Código", "Produto", "Tipo", "Quantidade", "Lote", "Validade do lote\n(opcional)",
                      "Observação", "chave do lote\n(uso interno)", "nº do lote\n(uso interno)",
                      "entrada com validade\n(uso interno)"])
    larguras(ws, [12, 11, 34, 11, 12, 13, 15, 34, 14, 10, 12])
    dv_cod = DataValidation(type="list", formula1=PR("A"), allow_blank=True)  # sem "=": é o formato do xlsx
    dv_tipo = DataValidation(type="list", formula1='"Entrada,Saída"', allow_blank=True)
    dv_qtd = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                            error="Digite a quantidade (número).", showErrorMessage=True)
    # Sem validação de data: o Google Planilhas recusa datas digitadas com ela.
    for dv in (dv_cod, dv_tipo, dv_qtd):
        ws.add_data_validation(dv)
    dv_cod.add(f"B{M_INI}:B{M_FIM}")
    dv_tipo.add(f"D{M_INI}:D{M_FIM}")
    dv_qtd.add(f"E{M_INI}:E{M_FIM}")
    for r in range(M_INI, M_FIM + 1):
        entrada(ws.cell(r, 1), fmt=DATA)
        entrada(ws.cell(r, 2))
        calculada(ws.cell(r, 3), f'=IF(B{r}="","",IFERROR(INDEX({PR("B")},MATCH(B{r},{PR("A")},0)),"Código não cadastrado"))')
        entrada(ws.cell(r, 4))
        entrada(ws.cell(r, 5), fmt=QTD)
        entrada(ws.cell(r, 6))
        entrada(ws.cell(r, 7), fmt=DATA)
        entrada(ws.cell(r, 8))
        # chave do lote: código|lote (sem lote, cada linha é um lote próprio)
        calculada(ws.cell(r, 9), f'=IF(B{r}="","",B{r}&"|"&IF(F{r}="","#"&ROW(),F{r}))')
        # 1 = entrada com validade preenchida (data ou texto). Texto também conta, para o lote aparecer na aba
        # Validade como "Confira a data" em vez de sumir (COUNTIFS ">0" ignora texto no Excel e no Google Planilhas).
        calculada(ws.cell(r, 11), f'=IF(AND(B{r}<>"",D{r}="Entrada",G{r}<>""),1,0)', "0")
        # nº sequencial dado à primeira entrada com validade de cada lote; a aba Validade lê por esse nº
        calculada(ws.cell(r, 10),
                  f'=IF(K{r}=1,IF(COUNTIFS(I${M_INI}:I{r},I{r},K${M_INI}:K{r},1)=1,MAX(J$4:J{r - 1})+1,""),"")',
                  "0")
        for col in (9, 10, 11):
            ws.cell(r, col).font = fonte(color="98A2B3", size=9)
    ws.conditional_formatting.add(f"C{M_INI}:C{M_FIM}", CellIsRule(operator="equal", formula=['"Código não cadastrado"'],
                                                                   **texto_cor("B42318")))
    ws.conditional_formatting.add(f"D{M_INI}:D{M_FIM}", CellIsRule(operator="equal", formula=['"Saída"'],
                                                                   font=Font(name=ARIAL, color="B54708")))
    ws.column_dimensions["I"].hidden = True
    ws.column_dimensions["J"].hidden = True
    ws.column_dimensions["K"].hidden = True
    ws.freeze_panes = f"D{M_INI}"


def aba_estoque(wb):
    ws = wb.create_sheet("Estoque")
    titulo(ws, "Estoque", "Calculado a partir de Produtos e Movimentações. Não precisa digitar nada aqui.")
    cabecalho(ws, 4, ["Código", "Produto", "Categoria", "Unidade", "Estoque\nmínimo", "Entradas", "Saídas",
                      "Saldo atual", "Custo unitário\n(R$)", "Valor em estoque\na custo (R$)",
                      "Valor em estoque\na preço de venda (R$)", "Situação", "Lotes vencidos\ncom saldo",
                      "ordem\n(uso interno)", "repor\n(uso interno)"])
    larguras(ws, [11, 34, 16, 10, 10, 11, 11, 12, 14, 17, 19, 11, 14, 10, 10])
    for r in range(P_INI, P_FIM + 1):
        p = f"Produtos!"
        calculada(ws.cell(r, 1), f'=IF({p}A{r}="","",{p}A{r})')
        calculada(ws.cell(r, 2), f'=IF(A{r}="","",{p}B{r}&"")')
        calculada(ws.cell(r, 3), f'=IF(A{r}="","",{p}C{r}&"")')
        calculada(ws.cell(r, 4), f'=IF(A{r}="","",{p}D{r}&"")')
        calculada(ws.cell(r, 5), f'=IF(A{r}="","",N({p}E{r}))', QTD)
        calculada(ws.cell(r, 6), f'=IF(A{r}="","",SUMIFS({M("E")},{M("B")},A{r},{M("D")},"Entrada"))', QTD)
        calculada(ws.cell(r, 7), f'=IF(A{r}="","",SUMIFS({M("E")},{M("B")},A{r},{M("D")},"Saída"))', QTD)
        calculada(ws.cell(r, 8), f'=IF(A{r}="","",F{r}-G{r})', QTD, negrito=True)
        calculada(ws.cell(r, 9), f'=IF(A{r}="","",N({p}F{r}))', REAIS)
        calculada(ws.cell(r, 10), f'=IF(A{r}="","",H{r}*I{r})', REAIS)
        calculada(ws.cell(r, 11), f'=IF(A{r}="","",H{r}*N({p}G{r}))', REAIS)
        calculada(ws.cell(r, 12), f'=IF(A{r}="","",IF(H{r}<=E{r},"Repor","OK"))')
        calculada(ws.cell(r, 13), f'=IF(A{r}="","",COUNTIFS({V("A")},A{r},{V("I")},"Vencido"))', "0")
        # ordem: saldo com desempate pela linha, para o gráfico dos maiores saldos
        calculada(ws.cell(r, 14), f'=IF(A{r}="","",H{r}+ROW()/10000000)')
        calculada(ws.cell(r, 15), f'=IF(L{r}="Repor",COUNTIF(L${P_INI}:L{r},"Repor"),"")', "0")
        for col in (14, 15):
            ws.cell(r, col).font = fonte(color="98A2B3", size=9)
    rng = f"L{P_INI}:L{P_FIM}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Repor"'], **texto_cor("B42318", fundo="FDE2E1")))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"OK"'], **texto_cor("027A48")))
    ws.conditional_formatting.add(f"M{P_INI}:M{P_FIM}", CellIsRule(operator="greaterThan", formula=["0"], **texto_cor("B42318")))
    ws.column_dimensions["N"].hidden = True
    ws.column_dimensions["O"].hidden = True
    ws.freeze_panes = f"C{P_INI}"


def aba_validade(wb):
    ws = wb.create_sheet("Validade")
    titulo(ws, "Validade dos lotes",
           "Cada lote que entrou com validade. Dias contados a partir de hoje. Não precisa digitar nada aqui.")
    cabecalho(ws, 4, ["Código", "Produto", "Lote", "Validade", "Entrou", "Saiu", "Restante no lote",
                      "Dias para\nvencer", "Situação", "linha\n(uso interno)"])
    larguras(ws, [11, 34, 13, 12, 10, 10, 12, 11, 18, 10])
    for r in range(V_INI, V_FIM + 1):
        n = r - V_INI + 1
        pos = f"$J{r}"
        calculada(ws.cell(r, 10), f'=IFERROR(MATCH({n},{M("J")},0),"")', "0")
        ws.cell(r, 10).font = fonte(color="98A2B3", size=9)
        calculada(ws.cell(r, 1), f'=IF({pos}="","",INDEX({M("B")},{pos}))')
        calculada(ws.cell(r, 2), f'=IF({pos}="","",INDEX({M("C")},{pos}))')
        calculada(ws.cell(r, 3), f'=IF({pos}="","",IF(INDEX({M("F")},{pos})="","(sem lote)",INDEX({M("F")},{pos})))')
        calculada(ws.cell(r, 4), f'=IF({pos}="","",INDEX({M("G")},{pos}))', DATA)
        chave = f'INDEX({M("I")},{pos})'
        calculada(ws.cell(r, 5), f'=IF({pos}="","",SUMIFS({M("E")},{M("I")},{chave},{M("D")},"Entrada"))', QTD)
        calculada(ws.cell(r, 6), f'=IF({pos}="","",SUMIFS({M("E")},{M("I")},{chave},{M("D")},"Saída"))', QTD)
        calculada(ws.cell(r, 7), f'=IF({pos}="","",E{r}-F{r})', QTD, negrito=True)
        calculada(ws.cell(r, 8), f'=IF({pos}="","",IFERROR(D{r}-TODAY(),"data?"))', "0")
        calculada(ws.cell(r, 9),
                  f'=IF({pos}="","",IF(NOT(ISNUMBER(H{r})),"Confira a data",IF(G{r}<=0,"Esgotado",'
                  f'IF(H{r}<0,"Vencido",IF(H{r}<=30,"Vence em 30 dias","OK")))))')
    rng = f"I{V_INI}:I{V_FIM}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Vencido"'], **texto_cor("FFFFFF", fundo="D92D20")))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Vence em 30 dias"'], **texto_cor("93370D", fundo="FEDF89")))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"OK"'], **texto_cor("027A48")))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Esgotado"'], **texto_cor("667085", negrito=False)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Confira a data"'], **texto_cor("B42318")))
    ws.column_dimensions["J"].hidden = True
    ws.freeze_panes = f"C{V_INI}"


def aba_resumo(wb):
    ws = wb.create_sheet("Resumo")
    titulo(ws, "Resumo do estoque", "Tudo calculado. Atualiza sozinho quando você lança produtos e movimentações.")
    cards = [
        ("Produtos cadastrados", f'=COUNTA({PR("A")})', "0"),
        ("Movimentações lançadas", f'=COUNTA({M("B")})', "0"),
        ("Total de itens em estoque", f'=SUM({E("H")})', QTD),
        ("Valor em estoque a custo", f'=SUM({E("J")})', REAIS),
        ("Valor em estoque a preço de venda", f'=SUM({E("K")})', REAIS),
        ("Produtos para repor", f'=COUNTIF({E("L")},"Repor")', "0"),
        ("Lotes vencidos com saldo", f'=COUNTIF({V("I")},"Vencido")', "0"),
        ("Lotes que vencem em 30 dias", f'=COUNTIF({V("I")},"Vence em 30 dias")', "0"),
    ]
    for i, (rot, f, fmt) in enumerate(cards):
        r = 4 + i
        c = ws.cell(r, 1, rot)
        c.font = fonte(bold=True)
        c.fill = CINZA
        c.border = BORDA
        calculada(ws.cell(r, 2), f, fmt, negrito=True)
        ws.cell(r, 2).alignment = Alignment(horizontal="right")
    ws.conditional_formatting.add("B9:B11", CellIsRule(operator="greaterThan", formula=["0"], **texto_cor("B42318")))

    ws["A13"] = "Produtos para repor"
    ws["A13"].font = fonte(bold=True, size=12, color=AZUL_ESCURO)
    cabecalho(ws, 14, ["Código", "Produto", "Saldo atual", "Estoque mínimo", "Falta para o mínimo"], altura=34)
    for i in range(N_REPOR):
        r = 15 + i
        n = i + 1
        pos = f'MATCH({n},{E("O")},0)'
        calculada(ws.cell(r, 1), f'=IFERROR(INDEX({E("A")},{pos}),"")')
        calculada(ws.cell(r, 2), f'=IFERROR(INDEX({E("B")},{pos}),"")')
        calculada(ws.cell(r, 3), f'=IFERROR(INDEX({E("H")},{pos}),"")', QTD)
        calculada(ws.cell(r, 4), f'=IFERROR(INDEX({E("E")},{pos}),"")', QTD)
        calculada(ws.cell(r, 5), f'=IF(A{r}="","",D{r}-C{r})', QTD)
    ws.cell(15 + N_REPOR, 1, f"Mostra até {N_REPOR}. A lista completa está na aba Estoque (coluna Situação).").font = fonte(size=9, italic=True)

    ws["G3"] = f"Saldo por produto (os {N_GRAF} maiores)"
    ws["G3"].font = fonte(bold=True, size=12, color=AZUL_ESCURO)
    cabecalho(ws, 4, ["Produto", "Saldo atual", "Estoque mínimo"], col_ini=7, altura=34)
    for i in range(N_GRAF):
        r = 5 + i
        pos = f'MATCH(LARGE({E("N")},{i + 1}),{E("N")},0)'
        calculada(ws.cell(r, 7), f'=IFERROR(INDEX({E("B")},{pos}),"")')
        calculada(ws.cell(r, 8), f'=IFERROR(INDEX({E("H")},{pos}),"")', QTD)
        calculada(ws.cell(r, 9), f'=IFERROR(INDEX({E("E")},{pos}),"")', QTD)

    graf = BarChart()
    graf.type = "col"
    graf.grouping = "clustered"
    graf.title = "Saldo atual x estoque mínimo"
    graf.y_axis.title = "Quantidade"
    graf.roundedCorners = False
    graf.legend.position = "b"
    graf.legend.overlay = False
    graf.x_axis.delete = False
    graf.y_axis.delete = False
    graf.y_axis.majorGridlines = None
    dados = Reference(ws, min_col=8, max_col=9, min_row=4, max_row=4 + N_GRAF)
    cats = Reference(ws, min_col=7, min_row=5, max_row=4 + N_GRAF)
    graf.add_data(dados, titles_from_data=True)
    graf.set_categories(cats)
    graf.series[0].graphicalProperties.solidFill = AZUL_ESCURO
    graf.series[0].graphicalProperties.line.solidFill = AZUL_ESCURO
    graf.series[1].graphicalProperties.solidFill = "F5B83D"
    graf.series[1].graphicalProperties.line.solidFill = "F5B83D"
    graf.gapWidth = 60
    graf.width = 22
    graf.height = 10
    ws.add_chart(graf, "G21")
    larguras(ws, [32, 30, 12, 14, 16, 3, 32, 12, 14])


# ---------------------------------------------------------------- dados

EXEMPLO_PRODUTO = ("P001", "Leite integral 1 L (exemplo)", "Laticínios", "un", 12, 4.89, 6.99)
EXEMPLO_MOV = (date(2026, 11, 28), "P001", "Entrada", 24, "L2811", date(2026, 12, 15), "Exemplo: pode apagar")

DEMO_PRODUTOS = [
    ("P001", "Leite integral 1 L", "Laticínios", "un", 12, 4.89, 6.99),
    ("P002", "Pão de forma 500 g", "Padaria", "un", 6, 7.20, 9.90),
    ("P003", "Iogurte natural 170 g", "Laticínios", "un", 10, 2.15, 3.50),
    ("P004", "Refrigerante lata 350 ml", "Bebidas", "un", 24, 2.80, 5.00),
    ("P005", "Queijo mussarela", "Frios", "kg", 2, 32.90, 49.90),
    ("P006", "Presunto cozido", "Frios", "kg", 2, 24.50, 39.90),
    ("P007", "Café torrado 500 g", "Mercearia", "pct", 5, 14.90, 21.90),
    ("P008", "Ovos brancos", "Hortifrúti", "dz", 4, 8.40, 12.00),
]
D = lambda d, m, a=2026: date(a, m, d)
DEMO_MOVS = [
    (D(3, 11), "P004", "Entrada", 48, "R0311", D(10, 5, 2027), "Nota 1182"),
    (D(5, 11), "P001", "Entrada", 24, "L0511", D(28, 11), ""),
    (D(10, 11), "P005", "Entrada", 3.5, "Q1011", D(8, 12), ""),
    (D(12, 11), "P001", "Saída", 20, "L0511", None, "Vendas da semana"),
    (D(14, 11), "P002", "Entrada", 10, "PF1411", D(26, 11), ""),
    (D(18, 11), "P002", "Saída", 10, "PF1411", None, ""),
    (D(20, 11), "P006", "Entrada", 2.2, "PR2011", D(5, 12), ""),
    (D(21, 11), "P007", "Entrada", 12, "C2111", D(15, 8, 2027), ""),
    (D(22, 11), "P004", "Saída", 30, "R0311", None, ""),
    (D(24, 11), "P003", "Entrada", 30, "Y2411", D(14, 12), ""),
    (D(25, 11), "P008", "Entrada", 10, "O2511", D(20, 12), ""),
    (D(26, 11), "P003", "Saída", 22, "Y2411", None, ""),
    (D(27, 11), "P005", "Saída", 2.1, "Q1011", None, ""),
    (D(28, 11), "P001", "Entrada", 24, "L2811", D(15, 12), ""),
    (D(28, 11), "P001", "Saída", 6, "L2811", None, ""),
    (D(29, 11), "P002", "Entrada", 12, "PF2911", D(6, 12), ""),
    (D(29, 11), "P008", "Saída", 7, "O2511", None, ""),
    (D(30, 11), "P004", "Entrada", 24, "R3011", D(20, 6, 2027), ""),
    (D(30, 11), "P006", "Saída", 0.8, "PR2011", None, ""),
    (D(30, 11), "P001", "Entrada", 12, "L2811", D(15, 12), "Mesmo lote, segunda entrega"),
    (D(30, 11), "P007", "Saída", 3, None, None, "Uso na cozinha"),
]


def preencher(wb, produtos, movs):
    ws = wb["Produtos"]
    for i, linha in enumerate(produtos):
        for j, v in enumerate(linha, start=1):
            ws.cell(P_INI + i, j).value = v
    ws = wb["Movimentações"]
    for i, (dt, cod, tipo, qtd, lote, val, obs) in enumerate(movs):
        r = M_INI + i
        for col, v in zip((1, 2, 4, 5, 6, 7, 8), (dt, cod, tipo, qtd, lote, val, obs)):
            if v not in (None, ""):
                ws.cell(r, col).value = v


def montar(produtos, movs):
    wb = Workbook()
    aba_como_usar(wb)
    aba_produtos(wb)
    aba_movimentacoes(wb)
    aba_estoque(wb)
    aba_validade(wb)
    aba_resumo(wb)
    preencher(wb, produtos, movs)
    wb.active = 2  # abre em Movimentações
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = ws.title == "Movimentações"
    return wb


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        destino = Path(sys.argv[2])
        wb = montar(DEMO_PRODUTOS, DEMO_MOVS)
    else:
        destino = SAIDA
        wb = montar([EXEMPLO_PRODUTO], [EXEMPLO_MOV])
    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    print(destino)


if __name__ == "__main__":
    main()
