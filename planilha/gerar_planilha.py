"""Gera a planilha "Controle de Vendas para Vendedores da GGMAX" (produto de entrega automática).

Uso (precisa de openpyxl):
  python gerar_planilha.py            -> saida/Controle-de-Vendas-GGMAX.xlsx

Taxas e prazos: https://ggmax.com.br/taxas-e-prazos, consultado em 30/11/2026.
Ficam numa aba editável ("Taxas"), porque a GGMAX pode mudar os valores.
"""
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

SAIDA = Path(__file__).parent / "saida" / "Controle-de-Vendas-GGMAX.xlsx"
FONTE_TAXAS = "Fonte: ggmax.com.br/taxas-e-prazos, consultado em 30/11/2026. Confira lá se mudou e corrija aqui."

PLANOS = [("Prata", 0.0999), ("Ouro", 0.1199), ("Diamante", 0.1299)]
# (categoria, prazo de liberação em dias, aceita liberação acelerada)
CATEGORIAS = [
    ("Itens, gold e moedas virtuais", 4, "Sim"),
    ("Contas com e-mail não verificado", 4, "Sim"),
    ("Cursos, guias e ebooks", 4, "Sim"),
    ("Contas, powerlevel e serviços", 7, "Sim"),
    ("Brawl Stars, Clash of Clans, Clash Royale", 21, "Não"),
    ("Contas Free Fire", 21, "Não"),
    ("GTA 5 Roleplay", 15, "Não"),
    ("Skins de Counter Strike 2", 15, "Não"),
]
LINHAS_CATEGORIA = 16          # 8 preenchidas + 8 livres para o vendedor
PRIMEIRA, ULTIMA = 5, 504      # linhas de venda (500 vendas)

ARIAL = "Arial"
AZUL_ESCURO = "1F3A5F"
AMARELO = PatternFill("solid", fgColor="FFF2B3")
CINZA = PatternFill("solid", fgColor="F2F4F7")
CAB = PatternFill("solid", fgColor=AZUL_ESCURO)
FINA = Side(style="thin", color="D0D5DD")
BORDA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
REAIS = '"R$" #,##0.00;-"R$" #,##0.00;"-"'
PCT = "0.00%"
DATA = "dd/mm/yyyy"

# Faixas usadas nas fórmulas
PLANO_NOMES = "Taxas!$A$5:$A$7"
PLANO_TAXAS = "Taxas!$B$5:$B$7"
CAT_INI = 12
CAT_FIM = CAT_INI + LINHAS_CATEGORIA - 1
CAT_NOMES = f"Taxas!$A${CAT_INI}:$A${CAT_FIM}"
CAT_PRAZOS = f"Taxas!$B${CAT_INI}:$B${CAT_FIM}"
CAT_ACEL = f"Taxas!$C${CAT_INI}:$C${CAT_FIM}"


def fonte(**kw):
    return Font(name=ARIAL, **kw)


def titulo(ws, texto, sub=None):
    ws["A1"] = texto
    ws["A1"].font = fonte(size=16, bold=True, color=AZUL_ESCURO)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = fonte(size=10, color="475467")


def cabecalho(ws, linha, nomes):
    for i, nome in enumerate(nomes, start=1):
        c = ws.cell(linha, i, nome)
        c.font = fonte(bold=True, color="FFFFFF")
        c.fill = CAB
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDA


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


def aba_como_usar(wb):
    ws = wb.active
    ws.title = "Como usar"
    titulo(ws, "Controle de Vendas para Vendedores da GGMAX")
    linhas = [
        ("O que a planilha faz", True),
        ("Calcula a taxa de cada venda, quanto você recebe, o lucro, a data em que o saldo é liberado", False),
        ("e quanto ainda falta liberar. Também diz quanto cobrar para ter o lucro que você quer.", False),
        ("", False),
        ("Como preencher", True),
        ("1. Na aba Vendas, preencha uma linha por venda concluída. Só as células amarelas.", False),
        ("2. Categoria, Plano e Liberação acelerada têm lista: clique na célula e escolha.", False),
        ("3. A linha 5 é um exemplo. Pode escrever por cima ou apagar.", False),
        ("4. A aba Resumo mostra o mês a mês do ano que você digitar na célula amarela.", False),
        ("5. A aba Calculadora diz o preço mínimo para o lucro que você quer, em cada plano.", False),
        ("", False),
        ("Taxas e prazos", True),
        ("Ficam na aba Taxas, com os valores publicados pela GGMAX. Se a GGMAX mudar, corrija lá", False),
        ("e a planilha toda se ajusta. Categoria que não está na lista: escreva nas linhas amarelas livres.", False),
        ("Se uma venda teve taxa promocional, digite a taxa certa na coluna Taxa (%) daquela linha.", False),
        (FONTE_TAXAS, False),
        ("", False),
        ("Liberação acelerada", True),
        ("Quando o comprador confirma a entrega e avalia bem, o prazo cai pela metade (a planilha", False),
        ("arredonda para cima). Nas categorias com prazo especial (21 e 15 dias) isso não vale.", False),
        ("", False),
        ("Funciona no Excel, no Google Planilhas (Arquivo > Importar) e no LibreOffice.", False),
        ("Esta planilha não tem ligação com a GGMAX: é uma ferramenta independente.", False),
    ]
    for i, (txt, negrito) in enumerate(linhas, start=3):
        c = ws.cell(i, 1, txt)
        c.font = fonte(size=12 if negrito else 10, bold=negrito, color=AZUL_ESCURO if negrito else "000000")
    ws.column_dimensions["A"].width = 110
    ws.sheet_view.showGridLines = False


def aba_taxas(wb):
    ws = wb.create_sheet("Taxas")
    titulo(ws, "Taxas e prazos da GGMAX", FONTE_TAXAS)
    ws["A3"] = "Taxa por venda, conforme o plano do anúncio"
    ws["A3"].font = fonte(bold=True)
    cabecalho(ws, 4, ["Plano", "Taxa por venda"])
    for i, (nome, taxa) in enumerate(PLANOS, start=5):
        c = ws.cell(i, 1, nome)
        c.font = fonte()
        c.border = BORDA
        entrada(ws.cell(i, 2), taxa, PCT)

    ws["A10"] = "Prazo de liberação do saldo, contado da conclusão da venda"
    ws["A10"].font = fonte(bold=True)
    cabecalho(ws, 11, ["Categoria", "Prazo (dias)", "Liberação acelerada?"])
    acel = DataValidation(type="list", formula1='"Sim,Não"', allow_blank=True)
    ws.add_data_validation(acel)
    for i in range(LINHAS_CATEGORIA):
        linha = CAT_INI + i
        nome, prazo, pode = CATEGORIAS[i] if i < len(CATEGORIAS) else (None, None, None)
        entrada(ws.cell(linha, 1), nome)
        entrada(ws.cell(linha, 2), prazo, "0")
        entrada(ws.cell(linha, 3), pode)
        acel.add(ws.cell(linha, 3))
    nota = CAT_FIM + 2
    ws.cell(nota, 1, "Linhas amarelas vazias: categorias suas, com o prazo que aparece no chat do pedido.").font = fonte(size=9, italic=True)
    ws.cell(nota + 1, 1, "Taxa promocional (algumas categorias de jogos): digite na coluna Taxa (%) da venda, na aba Vendas.").font = fonte(size=9, italic=True)
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 22


def aba_vendas(wb):
    ws = wb.create_sheet("Vendas", 1)
    titulo(ws, "Vendas", "Preencha só as células amarelas, uma linha por venda concluída. O resto é calculado.")
    nomes = ["Data da venda\n(concluída)", "Anúncio / produto", "Categoria", "Plano", "Preço de venda\n(R$)",
             "Custo\n(R$)", "Liberação\nacelerada?", "Taxa (%)", "Taxa (R$)", "Você recebe\n(R$)",
             "Lucro\n(R$)", "Margem", "Prazo\n(dias)", "Libera em", "Situação"]
    cabecalho(ws, 4, nomes)
    ws.row_dimensions[4].height = 34
    larguras = [14, 34, 34, 11, 14, 11, 12, 10, 11, 13, 11, 10, 9, 12, 12]
    for i, w in enumerate(larguras, start=1):
        ws.column_dimensions[chr(64 + i)].width = w

    dv_cat = DataValidation(type="list", formula1=f"={CAT_NOMES}", allow_blank=True)
    dv_plano = DataValidation(type="list", formula1=f"={PLANO_NOMES}", allow_blank=True)
    dv_sn = DataValidation(type="list", formula1='"Sim,Não"', allow_blank=True)
    # Sem validação de data: o Google Planilhas recusava datas digitadas com ela.
    dv_valor = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                              error="Digite um valor em reais, sem R$.", showErrorMessage=True)
    for dv in (dv_cat, dv_plano, dv_sn, dv_valor):
        ws.add_data_validation(dv)
    faixa = lambda col: f"{col}{PRIMEIRA}:{col}{ULTIMA}"
    dv_cat.add(faixa("C"))
    dv_plano.add(faixa("D"))
    dv_valor.add(faixa("E"))
    dv_valor.add(faixa("F"))
    dv_sn.add(faixa("G"))

    for r in range(PRIMEIRA, ULTIMA + 1):
        entrada(ws.cell(r, 1), fmt=DATA)
        for col in (2, 3, 4, 7):
            entrada(ws.cell(r, col))
        entrada(ws.cell(r, 5), fmt=REAIS)
        entrada(ws.cell(r, 6), fmt=REAIS)
        calculada(ws.cell(r, 8), f'=IF(E{r}="","",IFERROR(INDEX({PLANO_TAXAS},MATCH(D{r},{PLANO_NOMES},0)),""))', PCT)
        calculada(ws.cell(r, 9), f'=IF(OR(E{r}="",H{r}=""),"",ROUND(E{r}*H{r},2))', REAIS)
        calculada(ws.cell(r, 10), f'=IF(I{r}="","",E{r}-I{r})', REAIS)
        calculada(ws.cell(r, 11), f'=IF(J{r}="","",J{r}-N(F{r}))', REAIS)
        calculada(ws.cell(r, 12), f'=IF(K{r}="","",IF(E{r}=0,"",K{r}/E{r}))', "0.0%")
        calculada(ws.cell(r, 13), f'=IF(OR(A{r}="",C{r}=""),"",IFERROR(INDEX({CAT_PRAZOS},MATCH(C{r},{CAT_NOMES},0))*1,""))', "0")
        calculada(ws.cell(r, 14),
                  f'=IF(M{r}="","",A{r}+IF(AND(G{r}="Sim",INDEX({CAT_ACEL},MATCH(C{r},{CAT_NOMES},0))="Sim"),'
                  f'ROUNDUP(M{r}/2,0),M{r}))', DATA)
        calculada(ws.cell(r, 15), f'=IF(N{r}="","",IF(N{r}<=TODAY(),"Liberado","A liberar"))')

    # Linha de exemplo
    ex = PRIMEIRA
    ws.cell(ex, 1).value = date(2026, 11, 28)
    ws.cell(ex, 2).value = "Exemplo: página de links personalizada"
    ws.cell(ex, 3).value = "Contas, powerlevel e serviços"
    ws.cell(ex, 4).value = "Prata"
    ws.cell(ex, 5).value = 9.90
    ws.cell(ex, 6).value = 0
    ws.cell(ex, 7).value = "Não"

    rng = f"O{PRIMEIRA}:O{ULTIMA}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Liberado"'], font=Font(name=ARIAL, color="027A48", bold=True)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"A liberar"'], font=Font(name=ARIAL, color="B54708", bold=True)))
    ws.freeze_panes = f"C{PRIMEIRA}"


def aba_resumo(wb):
    ws = wb.create_sheet("Resumo", 2)
    titulo(ws, "Resumo", "Digite o ano na célula amarela. Os totais vêm da aba Vendas.")
    ws["A4"] = "Ano"
    ws["A4"].font = fonte(bold=True)
    entrada(ws["B4"], 2026, "0")

    V = lambda col: f"Vendas!${col}${PRIMEIRA}:${col}${ULTIMA}"
    cards = [
        ("Saldo a liberar (R$)", f'=SUMIFS({V("J")},{V("O")},"A liberar")', REAIS),
        ("Já liberado (R$)", f'=SUMIFS({V("J")},{V("O")},"Liberado")', REAIS),
        ("Lucro total (R$)", f'=SUM({V("K")})', REAIS),
        ("Vendas registradas", f'=COUNT({V("E")})', "0"),
    ]
    for i, (rot, f, fmt) in enumerate(cards):
        r = 6 + i
        c = ws.cell(r, 1, rot)
        c.font = fonte(bold=True)
        c.fill = CINZA
        c.border = BORDA
        calculada(ws.cell(r, 2), f, fmt, negrito=True)

    cabecalho(ws, 11, ["Mês", "Vendas", "Faturamento (R$)", "Taxas (R$)", "Você recebe (R$)", "Custo (R$)", "Lucro (R$)"])
    for m in range(12):
        r = 12 + m
        if m == 0:
            calculada(ws.cell(r, 1), "=DATE($B$4,1,1)", "mmm/yyyy")
        else:
            calculada(ws.cell(r, 1), f"=DATE(YEAR(A{r - 1}),MONTH(A{r - 1})+1,1)", "mmm/yyyy")
        periodo = f'{V("A")},">="&$A{r},{V("A")},"<"&DATE(YEAR($A{r}),MONTH($A{r})+1,1)'
        calculada(ws.cell(r, 2), f'=COUNTIFS({periodo},{V("E")},"<>")', "0")
        for col, fonte_col in zip(range(3, 8), "EIJFK"):
            calculada(ws.cell(r, col), f"=SUMIFS({V(fonte_col)},{periodo})", REAIS)
    tot = 24
    c = ws.cell(tot, 1, "Total do ano")
    c.font = fonte(bold=True)
    c.fill = CINZA
    c.border = BORDA
    for col in range(2, 8):
        letra = chr(64 + col)
        calculada(ws.cell(tot, col), f"=SUM({letra}12:{letra}23)", "0" if col == 2 else REAIS, negrito=True)
        ws.cell(tot, col).fill = CINZA

    cabecalho(ws, 27, ["Plano", "Vendas", "Taxas pagas (R$)"])
    for i, (nome, _) in enumerate(PLANOS):
        r = 28 + i
        calculada(ws.cell(r, 1), f"=Taxas!A{5 + i}")
        calculada(ws.cell(r, 2), f'=COUNTIFS({V("D")},A{r},{V("E")},"<>")', "0")
        calculada(ws.cell(r, 3), f'=SUMIFS({V("I")},{V("D")},A{r})', REAIS)
    ws.cell(32, 1, "Faturamento, taxas e lucro contam todas as vendas do mês, liberadas ou não.").font = fonte(size=9, italic=True)
    for col, w in zip("ABCDEFG", [22, 16, 18, 14, 18, 14, 14]):
        ws.column_dimensions[col].width = w


def aba_calculadora(wb):
    ws = wb.create_sheet("Calculadora", 3)
    titulo(ws, "Calculadora de preço", "Preencha as células amarelas.")
    ws["A4"] = "Quanto cobrar para ter o lucro que você quer"
    ws["A4"].font = fonte(bold=True, size=12, color=AZUL_ESCURO)
    dv_plano = DataValidation(type="list", formula1=f"={PLANO_NOMES}", allow_blank=False)
    ws.add_data_validation(dv_plano)

    itens = [
        (5, "Custo do produto (R$)", None, 3.00, REAIS),
        (6, "Lucro que você quer por venda (R$)", None, 5.00, REAIS),
        (7, "Plano do anúncio", None, "Prata", None),
        (8, "Taxa do plano", f"=INDEX({PLANO_TAXAS},MATCH(B7,{PLANO_NOMES},0))", None, PCT),
        (9, "Preço mínimo (R$)", "=(B5+B6)/(1-B8)", None, REAIS),
        (10, "Preço sugerido, arredondado para cima (R$)", "=ROUNDUP(B9,1)", None, REAIS),
        (11, "Você recebe nesse preço (R$)", "=B10-ROUND(B10*B8,2)", None, REAIS),
        (12, "Lucro nesse preço (R$)", "=B11-B5", None, REAIS),
    ]
    for r, rot, formula, valor, fmt in itens:
        c = ws.cell(r, 1, rot)
        c.font = fonte()
        c.border = BORDA
        if formula:
            calculada(ws.cell(r, 2), formula, fmt, negrito=r in (10, 12))
        else:
            entrada(ws.cell(r, 2), valor, fmt)
    dv_plano.add("B7")

    ws["A15"] = "Quanto sobra de um preço em cada plano"
    ws["A15"].font = fonte(bold=True, size=12, color=AZUL_ESCURO)
    c = ws.cell(16, 1, "Preço de venda (R$)")
    c.font = fonte()
    c.border = BORDA
    entrada(ws.cell(16, 2), 9.90, REAIS)
    cabecalho(ws, 18, ["Plano", "Taxa", "Taxa (R$)", "Você recebe (R$)", "Diferença para o Prata (R$)"])
    for i in range(len(PLANOS)):
        r = 19 + i
        calculada(ws.cell(r, 1), f"=Taxas!A{5 + i}")
        calculada(ws.cell(r, 2), f"=Taxas!B{5 + i}", PCT)
        calculada(ws.cell(r, 3), f"=ROUND($B$16*B{r},2)", REAIS)
        calculada(ws.cell(r, 4), f"=$B$16-C{r}", REAIS)
        calculada(ws.cell(r, 5), f"=D{r}-$D$19", REAIS)
    ws.cell(23, 1, "Ouro e Diamante cobram mais, mas dão destaque na página principal (e o Diamante também nas pesquisas).").font = fonte(size=9, italic=True)
    for col, w in zip("ABCDE", [44, 16, 14, 18, 26]):
        ws.column_dimensions[col].width = w


def main():
    wb = Workbook()
    aba_como_usar(wb)
    aba_taxas(wb)
    aba_vendas(wb)
    aba_resumo(wb)
    aba_calculadora(wb)
    wb.active = 1  # abre na aba Vendas
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = ws.title == "Vendas"
    SAIDA.parent.mkdir(exist_ok=True)
    wb.save(SAIDA)
    print(SAIDA)


if __name__ == "__main__":
    main()
