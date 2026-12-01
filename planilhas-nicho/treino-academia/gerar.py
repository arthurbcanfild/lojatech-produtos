"""Gera a "Planilha de Treino de Academia com evolução de carga" (produto de entrega automática).

Uso (precisa de openpyxl):
  python gerar.py            -> saida/Planilha-Treino-Academia.xlsx

Abas: Como usar, Treinos, Registro, Evolução, Gráfico e Dados do gráfico (auxiliar).
`construir()` aceita treinos e registros diferentes; verificar.py e previa.py usam isso para
gerar cópias de teste e de demonstração sem mexer no arquivo de entrega.
"""
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

SAIDA = Path(__file__).parent / "saida" / "Planilha-Treino-Academia.xlsx"

AVISO = ("Esta planilha só registra e calcula o que você digita. Não é programa de treino e "
         "não substitui orientação de profissional de educação física.")

# Exemplo de cadastro (o comprador troca pelo próprio treino)
TREINOS = [
    ("A", "Supino reto (barra)", 4, "8-10"),
    ("A", "Supino inclinado (halteres)", 3, "10-12"),
    ("A", "Tríceps na polia", 3, "12"),
    ("B", "Puxada frontal", 4, "8-10"),
    ("B", "Remada curvada", 3, "10"),
    ("B", "Rosca direta", 3, "10-12"),
    ("C", "Agachamento livre", 4, "8"),
    ("C", "Leg press 45°", 3, "10-12"),
    ("C", "Cadeira extensora", 3, "12-15"),
]
# (data, treino, exercício, carga kg, séries, repetições feitas, observação)
REGISTRO_EXEMPLO = [
    (date(2026, 11, 27), "A", "Supino reto (barra)", 40, 4, 10, "Exemplo: pode apagar"),
]

T_INI, T_FIM = 5, 64          # 60 exercícios cadastráveis
R_INI, R_FIM = 5, 1004        # 1000 registros
E_INI = 7                     # primeira linha de dados da Evolução (E_INI + 59 = 66)
E_FIM = E_INI + (T_FIM - T_INI)
S_INI, SEMANAS = 8, 12        # série semanal do gráfico
S_FIM = S_INI + SEMANAS - 1

ARIAL = "Arial"
AZUL_ESCURO = "1F3A5F"
AMARELO = PatternFill("solid", fgColor="FFF2B3")
CINZA = PatternFill("solid", fgColor="F2F4F7")
CAB = PatternFill("solid", fgColor=AZUL_ESCURO)
FINA = Side(style="thin", color="D0D5DD")
BORDA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
DATA = "dd/mm/yyyy"
KG = '0.0" kg"'
KG_INT = '#,##0" kg"'
KG_VAR = '+0.0" kg";-0.0" kg";0.0" kg"'
PCT_VAR = "+0.0%;-0.0%;0.0%"

# Faixas usadas nas fórmulas
TR_TREINO = f"Treinos!$A${T_INI}:$A${T_FIM}"
TR_EX = f"Treinos!$B${T_INI}:$B${T_FIM}"
TR_SER = f"Treinos!$C${T_INI}:$C${T_FIM}"
TR_REP = f"Treinos!$D${T_INI}:$D${T_FIM}"
R = lambda col: f"Registro!${col}${R_INI}:${col}${R_FIM}"
DT, EX, CG, VOL = R("A"), R("C"), R("E"), R("H")
EVO = lambda col: f"'Evolução'!${col}${E_INI}:${col}${E_FIM}"
LISTA_TREINOS = '"A,B,C,D,E"'


def fonte(**kw):
    return Font(name=ARIAL, **kw)


def titulo(ws, texto, sub=None):
    ws["A1"] = texto
    ws["A1"].font = fonte(size=16, bold=True, color=AZUL_ESCURO)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = fonte(size=10, color="475467")


def cabecalho(ws, linha, nomes, altura=48):
    for i, nome in enumerate(nomes, start=1):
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


def rotulo(c, texto, negrito=True):
    c.value = texto
    c.font = fonte(bold=negrito)
    c.fill = CINZA
    c.border = BORDA


def larguras(ws, valores):
    for i, w in enumerate(valores, start=1):
        ws.column_dimensions[chr(64 + i)].width = w


def aba_como_usar(wb):
    ws = wb.active
    ws.title = "Como usar"
    titulo(ws, "Planilha de Treino de Academia com evolução de carga")
    linhas = [
        ("O que a planilha faz", True),
        ("Guarda cada treino que você faz e mostra, para cada exercício, a primeira carga, a última,", False),
        ("a maior, quanto subiu (em kg e em %) e o volume das últimas 4 semanas. Tem gráfico da carga semana a semana.", False),
        ("", False),
        ("Como preencher (só as células amarelas)", True),
        ("1. Treinos: cadastre seus exercícios com o treino (A, B, C...), séries e repetições alvo.", False),
        ("   Os exercícios que já estão lá são exemplo. Troque pelos seus ou apague. Até 60 exercícios.", False),
        ("2. Registro: uma linha por exercício feito no dia. Data, treino, exercício (escolha na lista),", False),
        ("   carga em kg, séries e repetições feitas. O volume (carga x séries x repetições) é calculado.", False),
        ("   Se as séries tiveram cargas diferentes, faça uma linha por série (séries = 1). Até 1000 linhas.", False),
        ("3. Evolução: calculada sozinha, um exercício por linha, na mesma ordem da aba Treinos.", False),
        ("4. Gráfico: escolha o exercício na célula amarela e veja a maior carga de cada semana (12 semanas).", False),
        ("", False),
        ("Detalhes", True),
        ("- Datas no formato dd/mm/aaaa. Carga em kg, só o número (ex.: 42,5).", False),
        ("- O nome do exercício no Registro precisa ser igual ao da aba Treinos (por isso a lista).", False),
        ("- Exercício sem peso (barra fixa, prancha): carga 0. A variação em % fica em branco.", False),
        ("- Últimas 4 semanas = os 28 dias que terminam no último registro da planilha.", False),
        ("- A linha 5 do Registro é um exemplo. Pode escrever por cima ou apagar.", False),
        ("- Na aba Dados do gráfico, #N/A marca semana sem registro: o gráfico pula esse ponto.", False),
        ("", False),
        ("Aviso", True),
        (AVISO, False),
        ("", False),
        ("Funciona no Google Planilhas, no Excel 2019 ou mais novo (ou Microsoft 365) e no LibreOffice.", False),
    ]
    for i, (txt, negrito) in enumerate(linhas, start=3):
        c = ws.cell(i, 1, txt)
        c.font = fonte(size=12 if negrito else 10, bold=negrito, color=AZUL_ESCURO if negrito else "000000")
    ws.column_dimensions["A"].width = 110
    ws.sheet_view.showGridLines = False


def aba_treinos(wb, treinos):
    ws = wb.create_sheet("Treinos")
    titulo(ws, "Treinos", "Cadastre aqui seus exercícios. Os que estão preenchidos são exemplo: troque pelos seus.")
    cabecalho(ws, 4, ["Treino", "Exercício", "Séries", "Repetições\nalvo", "Observação"])
    larguras(ws, [10, 36, 10, 13, 40])
    dv_treino = DataValidation(type="list", formula1=LISTA_TREINOS, allow_blank=True)
    dv_series = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="1", allow_blank=True,
                               error="Digite o número de séries (ex.: 4).", showErrorMessage=True)
    ws.add_data_validation(dv_treino)
    ws.add_data_validation(dv_series)
    dv_treino.add(f"A{T_INI}:A{T_FIM}")
    dv_series.add(f"C{T_INI}:C{T_FIM}")
    for r in range(T_INI, T_FIM + 1):
        i = r - T_INI
        treino, ex, series, reps = treinos[i] if i < len(treinos) else (None, None, None, None)
        entrada(ws.cell(r, 1), treino)
        ws.cell(r, 1).alignment = Alignment(horizontal="center")
        entrada(ws.cell(r, 2), ex)
        entrada(ws.cell(r, 3), series, "0")
        entrada(ws.cell(r, 4), reps)
        ws.cell(r, 4).alignment = Alignment(horizontal="center")
        entrada(ws.cell(r, 5))
    ws.freeze_panes = f"A{T_INI}"


def aba_registro(wb, registros):
    ws = wb.create_sheet("Registro")
    titulo(ws, "Registro", "Uma linha por exercício feito. Preencha só as células amarelas; Alvo e Volume são calculados.")
    cabecalho(ws, 4, ["Data", "Treino", "Exercício", "Alvo\n(séries x reps)", "Carga\n(kg)", "Séries",
                      "Repetições\nfeitas", "Volume\n(kg)", "Observação"])
    larguras(ws, [13, 9, 34, 14, 11, 9, 12, 12, 36])

    dv_treino = DataValidation(type="list", formula1=LISTA_TREINOS, allow_blank=True)
    dv_ex = DataValidation(type="list", formula1=f"={TR_EX}", allow_blank=True)
    # Sem validação de data: o Google Planilhas recusava datas digitadas com ela.
    dv_carga = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                              error="Digite a carga em kg, só o número (ex.: 42,5).", showErrorMessage=True)
    dv_series = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="1", allow_blank=True,
                               error="Digite o número de séries (ex.: 4).", showErrorMessage=True)
    dv_reps = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                             error="Digite as repetições, só o número.", showErrorMessage=True)
    for dv in (dv_treino, dv_ex, dv_carga, dv_series, dv_reps):
        ws.add_data_validation(dv)
    faixa = lambda col: f"{col}{R_INI}:{col}{R_FIM}"
    dv_treino.add(faixa("B"))
    dv_ex.add(faixa("C"))
    dv_carga.add(faixa("E"))
    dv_series.add(faixa("F"))
    dv_reps.add(faixa("G"))

    for r in range(R_INI, R_FIM + 1):
        entrada(ws.cell(r, 1), fmt=DATA)
        entrada(ws.cell(r, 2))
        ws.cell(r, 2).alignment = Alignment(horizontal="center")
        entrada(ws.cell(r, 3))
        m = f"MATCH(C{r},{TR_EX},0)"
        calculada(ws.cell(r, 4), f'=IF(C{r}="","",IFERROR(INDEX({TR_SER},{m})&" x "&INDEX({TR_REP},{m}),""))')
        ws.cell(r, 4).alignment = Alignment(horizontal="center")
        entrada(ws.cell(r, 5), fmt="0.0")
        entrada(ws.cell(r, 6), fmt="0")
        entrada(ws.cell(r, 7), fmt="0")
        calculada(ws.cell(r, 8), f'=IF(OR(C{r}="",E{r}="",F{r}="",G{r}=""),"",E{r}*F{r}*G{r})', "#,##0")
        entrada(ws.cell(r, 9))

    for i, reg in enumerate(registros):
        r = R_INI + i
        for col, v in zip((1, 2, 3, 5, 6, 7, 9), reg):
            ws.cell(r, col).value = v
    ws.freeze_panes = f"A{R_INI}"


def aba_evolucao(wb):
    ws = wb.create_sheet("Evolução")
    titulo(ws, "Evolução por exercício", "Tudo calculado a partir das abas Treinos e Registro. Não precisa preencher nada aqui.")
    rotulo(ws["A4"], "Último registro na planilha")
    calculada(ws["B4"], f'=IF(COUNT({DT})=0,"",MAX({DT}))', DATA, negrito=True)
    ws["C4"] = "Últimas 4 semanas = 28 dias até essa data."
    ws["C4"].font = fonte(size=9, italic=True, color="475467")
    cabecalho(ws, 6, ["Exercício", "Treino", "Registros", "Primeira\ndata", "Primeira\ncarga", "Última\ndata",
                      "Última\ncarga", "Maior\ncarga", "Variação\n(kg)", "Variação\n(%)",
                      "Volume últimas\n4 semanas", "Volume\ntotal"])
    larguras(ws, [34, 9, 11, 12, 11, 12, 11, 11, 12, 11, 15, 13])

    for r in range(E_INI, E_FIM + 1):
        t = r - E_INI + T_INI
        calculada(ws.cell(r, 1), f'=IF(Treinos!B{t}="","",IF(COUNTIF(Treinos!$B${T_INI}:B{t},Treinos!B{t})>1,"",Treinos!B{t}))')
        calculada(ws.cell(r, 2), f'=IF(A{r}="","",Treinos!A{t})')
        ws.cell(r, 2).alignment = Alignment(horizontal="center")
        # Conta só linhas com data e carga (critério numérico: funciona igual no Excel e no Google Planilhas)
        calculada(ws.cell(r, 3), f'=IF(A{r}="","",COUNTIFS({EX},A{r},{DT},">0",{CG},">=0"))', "0")
        calculada(ws.cell(r, 4), f'=IF(N(C{r})=0,"",_xlfn.MINIFS({DT},{EX},A{r},{DT},">0",{CG},">=0"))', DATA)
        calculada(ws.cell(r, 5), f'=IF(D{r}="","",_xlfn.MAXIFS({CG},{EX},A{r},{DT},D{r}))', KG)
        calculada(ws.cell(r, 6), f'=IF(D{r}="","",_xlfn.MAXIFS({DT},{EX},A{r},{CG},">=0"))', DATA)
        calculada(ws.cell(r, 7), f'=IF(D{r}="","",_xlfn.MAXIFS({CG},{EX},A{r},{DT},F{r}))', KG)
        calculada(ws.cell(r, 8), f'=IF(D{r}="","",_xlfn.MAXIFS({CG},{EX},A{r},{DT},">0"))', KG, negrito=True)
        calculada(ws.cell(r, 9), f'=IF(D{r}="","",G{r}-E{r})', KG_VAR)
        calculada(ws.cell(r, 10), f'=IF(OR(D{r}="",N(E{r})=0),"",I{r}/E{r})', PCT_VAR)
        calculada(ws.cell(r, 11), f'=IF(OR(D{r}="",$B$4=""),"",SUMIFS({VOL},{EX},A{r},{DT},">"&($B$4-28),{DT},"<="&$B$4))', KG_INT)
        calculada(ws.cell(r, 12), f'=IF(D{r}="","",SUMIFS({VOL},{EX},A{r},{DT},">0"))', KG_INT)

    for col in ("I", "J"):
        rng = f"{col}{E_INI}:{col}{E_FIM}"
        ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThan", formula=["0"], font=Font(name=ARIAL, color="027A48", bold=True)))
        ws.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["0"], font=Font(name=ARIAL, color="B42318", bold=True)))
    nota = E_FIM + 2
    ws.cell(nota, 1, "Primeira e última carga: a maior carga registrada no primeiro e no último dia do exercício.").font = fonte(size=9, italic=True)
    ws.cell(nota + 1, 1, "Volume = carga x séries x repetições, somado. Exercício repetido na aba Treinos aparece uma vez só.").font = fonte(size=9, italic=True)
    ws.freeze_panes = f"B{E_INI}"


def aba_dados_grafico(wb):
    ws = wb.create_sheet("Dados do gráfico")
    titulo(ws, "Dados do gráfico", "Aba auxiliar, calculada. As 12 semanas (segunda a domingo) que terminam no último registro do exercício.")
    rotulo(ws["A3"], "Exercício")
    calculada(ws["B3"], "='Gráfico'!B4")
    rotulo(ws["A4"], "Último registro dele")
    calculada(ws["B4"], f'=IF(B3="","",IF(COUNTIFS({EX},B3,{DT},">0",{CG},">=0")=0,"",_xlfn.MAXIFS({DT},{EX},B3,{CG},">=0")))', DATA)
    rotulo(ws["A5"], "Semana do último registro")
    calculada(ws["B5"], '=IF(B4="","",B4-WEEKDAY(B4,2)+1)', DATA)
    cabecalho(ws, 7, ["Semana\n(segunda)", "Até\n(domingo)", "Registros", "Maior carga (kg)", "Volume (kg)"], altura=36)
    larguras(ws, [26, 14, 11, 16, 14])
    for i in range(SEMANAS):
        r = S_INI + i
        periodo = f'{EX},$B$3,{DT},">="&A{r},{DT},"<="&B{r}'
        calculada(ws.cell(r, 1), f'=IF($B$5="","",$B$5-7*{SEMANAS - 1 - i})', DATA)
        calculada(ws.cell(r, 2), f'=IF(A{r}="","",A{r}+6)', DATA)
        # Só conta linha com carga (como na Evolução): linha sem carga não vira ponto 0 kg no gráfico
        calculada(ws.cell(r, 3), f'=IF(A{r}="","",COUNTIFS({periodo},{CG},">=0"))', "0")
        calculada(ws.cell(r, 4), f'=IF(A{r}="",NA(),IF(C{r}=0,NA(),_xlfn.MAXIFS({CG},{periodo})))', "0.0")
        calculada(ws.cell(r, 5), f'=IF(A{r}="","",SUMIFS({VOL},{periodo}))', "#,##0")
    ws.conditional_formatting.add(f"D{S_INI}:D{S_FIM}", FormulaRule(formula=[f"ISNA(D{S_INI})"], font=Font(name=ARIAL, color="98A2B3")))
    ws.cell(S_FIM + 2, 1, "#N/A = semana sem registro desse exercício. O gráfico pula esse ponto.").font = fonte(size=9, italic=True)


def aba_grafico(wb, exercicio):
    ws = wb.create_sheet("Gráfico")
    titulo(ws, "Gráfico de evolução", "Escolha o exercício na célula amarela.")
    rotulo(ws["A4"], "Exercício")
    entrada(ws["B4"], exercicio)
    dv = DataValidation(type="list", formula1=f"={TR_EX}", allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("B4")
    itens = [
        ("Registros", "C", "0"),
        ("Primeira carga", "E", KG),
        ("Última carga", "G", KG),
        ("Maior carga", "H", KG),
        ("Variação (kg)", "I", KG_VAR),
        ("Variação (%)", "J", PCT_VAR),
        ("Volume últimas 4 semanas", "K", KG_INT),
    ]
    for i, (rot, col, fmt) in enumerate(itens):
        r = 6 + i
        rotulo(ws.cell(r, 1), rot, negrito=False)
        calculada(ws.cell(r, 2), f'=IF($B$4="","",IFERROR(INDEX({EVO(col)},MATCH($B$4,{EVO("A")},0)),""))', fmt, negrito=True)
    ws.cell(14, 1, "Gráfico: maior carga de cada semana (segunda a domingo).").font = fonte(size=9, italic=True)
    ws.cell(15, 1, "Semana sem registro fica sem ponto.").font = fonte(size=9, italic=True)
    larguras(ws, [26, 34])

    dados = wb["Dados do gráfico"]
    cats = Reference(dados, min_col=1, min_row=S_INI, max_row=S_FIM)

    linha = LineChart()
    linha.title = "Maior carga por semana (kg)"
    linha.add_data(Reference(dados, min_col=4, min_row=S_INI - 1, max_row=S_FIM), titles_from_data=True)
    linha.set_categories(cats)
    s = linha.series[0]
    s.marker.symbol = "circle"
    s.marker.size = 7
    s.graphicalProperties.line.solidFill = AZUL_ESCURO
    s.graphicalProperties.line.width = 28575
    s.marker.graphicalProperties.solidFill = AZUL_ESCURO
    s.marker.graphicalProperties.line.solidFill = AZUL_ESCURO
    s.smooth = False
    linha.y_axis.title = "kg"
    linha.x_axis.number_format = "dd/mm"
    linha.display_blanks = "gap"

    barras = BarChart()
    barras.type = "col"
    barras.title = "Volume por semana (kg)"
    barras.add_data(Reference(dados, min_col=5, min_row=S_INI - 1, max_row=S_FIM), titles_from_data=True)
    barras.set_categories(cats)
    barras.series[0].graphicalProperties.solidFill = "4F7CAC"
    barras.series[0].graphicalProperties.line.solidFill = "4F7CAC"
    barras.y_axis.title = "kg"
    barras.x_axis.number_format = "dd/mm"
    barras.gapWidth = 60

    for ch, ancora in ((linha, "D3"), (barras, "D21")):
        ch.roundedCorners = False
        ch.legend.position = "b"
        ch.legend.overlay = False
        ch.x_axis.delete = False
        ch.y_axis.delete = False
        ch.width = 20
        ch.height = 8.5
        ws.add_chart(ch, ancora)


def construir(treinos=TREINOS, registros=REGISTRO_EXEMPLO, exercicio_grafico=None):
    wb = Workbook()
    aba_como_usar(wb)
    aba_treinos(wb, treinos)
    aba_registro(wb, registros)
    aba_evolucao(wb)
    aba_dados_grafico(wb)
    if exercicio_grafico is None:
        exercicio_grafico = registros[0][2] if registros else (treinos[0][1] if treinos else None)
    aba_grafico(wb, exercicio_grafico)
    # Gráfico antes da aba auxiliar
    wb.move_sheet("Gráfico", offset=-1)
    wb.active = 2  # abre no Registro
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = ws.title == "Registro"
    return wb


def main():
    SAIDA.parent.mkdir(exist_ok=True)
    construir().save(SAIDA)
    print(SAIDA)


if __name__ == "__main__":
    main()
