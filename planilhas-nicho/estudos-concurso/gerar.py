"""Gera a "Planilha de Estudos para Concurso" (produto de entrega automática na GGMAX).

Uso (precisa de openpyxl):
  python gerar.py            -> saida/Planilha-de-Estudos-para-Concurso.xlsx

Abas: Como usar, Matérias, Registro, Painel, Revisões.
Mesmo padrão da planilha de vendas aprovada no Google Planilhas (planilha/gerar_planilha.py):
Arial, entrada amarela com texto azul, fórmulas em preto, sem validação de data.
"""
import sys
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

SAIDA = Path(__file__).parent / "saida" / "Planilha-de-Estudos-para-Concurso.xlsx"

ARIAL = "Arial"
AZUL_ESCURO = "1F3A5F"
AMARELO = PatternFill("solid", fgColor="FFF2B3")
CINZA = PatternFill("solid", fgColor="F2F4F7")
CAB = PatternFill("solid", fgColor=AZUL_ESCURO)
FINA = Side(style="thin", color="D0D5DD")
BORDA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
DATA = "dd/mm/yyyy"
HORAS = "0.0"
PCT = "0%"
PESO = "General"  # "0.#" mostrava "2." (com ponto) para peso inteiro no Excel e no Google Planilhas

# Matérias: 15 linhas. Registro: 1000 linhas.
MAT_INI, MAT_FIM = 5, 19
REG_INI, REG_FIM = 5, 1004
# Painel: tabela por matéria
PAI_INI = 17
PAI_FIM = PAI_INI + (MAT_FIM - MAT_INI)  # 31

# Matérias que vêm preenchidas (o comprador troca pelas do edital dele)
MATERIAS = [
    ("Língua Portuguesa", 2, 4),
    ("Raciocínio Lógico", 1, 2),
    ("Informática", 1, 2),
    ("Direito Constitucional", 2, 3),
    ("Direito Administrativo", 2, 3),
    ("Legislação Específica", 1, 2),
    ("Atualidades", 1, 1),
    ("Conhecimentos Específicos", 3, 4),
]
TIPOS = ("Teoria", "Questões", "Revisão")
EXEMPLO = (date(2026, 11, 28), "Direito Constitucional", "Direitos e garantias fundamentais (art. 5º)",
           "Teoria", 90, 10, 7)
DATA_PROVA = date(2027, 3, 14)


def fonte(**kw):
    return Font(name=ARIAL, **kw)


def faixa_reg(col):
    return f"Registro!${col}${REG_INI}:${col}${REG_FIM}"


def titulo(ws, texto, sub=None):
    ws["A1"] = texto
    ws["A1"].font = fonte(size=16, bold=True, color=AZUL_ESCURO)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = fonte(size=10, color="475467")


def cabecalho(ws, linha, nomes, col_ini=1, altura=46):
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


def larguras(ws, valores):
    for i, w in enumerate(valores, start=1):
        ws.column_dimensions[chr(64 + i)].width = w


def aba_como_usar(wb):
    ws = wb.active
    ws.title = "Como usar"
    titulo(ws, "Planilha de Estudos para Concurso")
    linhas = [
        ("Como preencher", True),
        ("1. Aba Matérias: troque pelas matérias do seu edital, com o peso e a meta de horas por semana.", False),
        ("2. Aba Registro: uma linha por sessão de estudo. Data, matéria, assunto, tipo, minutos,", False),
        ("   questões feitas e acertos. A % de acerto e as horas são calculadas.", False),
        ("3. Aba Painel: digite a data da prova. O resto é calculado.", False),
        ("4. Aba Revisões: quando fizer uma revisão, escolha Sim na coluna Feita? dela.", False),
        ("Preencha só as células amarelas. Matéria, Tipo e Feita? têm lista: clique na célula e escolha.", False),
        ("A linha 5 do Registro é um exemplo. Pode escrever por cima ou apagar.", False),
        ("", False),
        ("Painel", True),
        ("Horas estudadas por matéria na semana (segunda a domingo) contra a meta. Matéria abaixo da", False),
        ("meta fica em vermelho. Também mostra o total de horas, a % de acerto por matéria, os dias", False),
        ("até a prova e quantas revisões estão pendentes.", False),
        ("Para ver uma semana passada, digite qualquer dia dela em \"Ver a semana do dia\". Vazio = semana atual.", False),
        ("", False),
        ("Revisões", True),
        ("Cada registro do tipo Teoria gera três revisões: 1, 7 e 30 dias depois.", False),
        ("Situação: Feita (você marcou Sim), Pendente (a data chegou ou passou) ou Agendada (data futura).", False),
        ("A aba Revisões acompanha as linhas do Registro: não ordene nem exclua linhas do Registro,", False),
        ("apague só o conteúdo. Para ver só as pendentes, use o filtro do cabeçalho.", False),
        ("", False),
        ("Até 15 matérias e 1000 registros.", False),
        ("Funciona no Google Planilhas, no Excel e no LibreOffice. Modelo genérico: serve para qualquer concurso.", False),
    ]
    for i, (txt, negrito) in enumerate(linhas, start=3):
        c = ws.cell(i, 1, txt)
        c.font = fonte(size=12 if negrito else 10, bold=negrito, color=AZUL_ESCURO if negrito else "000000")
    ws.column_dimensions["A"].width = 110
    ws.sheet_view.showGridLines = False


def aba_materias(wb):
    ws = wb.create_sheet("Matérias")
    titulo(ws, "Matérias", "Troque pelas matérias do seu edital. Até 15. O peso pode ser o do edital ou o nº de questões.")
    cabecalho(ws, 4, ["Matéria", "Peso no\nedital", "Meta de horas\npor semana"])
    for i in range(MAT_FIM - MAT_INI + 1):
        r = MAT_INI + i
        nome, peso, meta = MATERIAS[i] if i < len(MATERIAS) else (None, None, None)
        entrada(ws.cell(r, 1), nome)
        entrada(ws.cell(r, 2), peso, PESO)
        entrada(ws.cell(r, 3), meta, HORAS)
    dv_num = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                            error="Digite um número (0 ou mais).", showErrorMessage=True)
    ws.add_data_validation(dv_num)
    dv_num.add(f"B{MAT_INI}:C{MAT_FIM}")
    tot = MAT_FIM + 2
    c = ws.cell(tot, 1, "Total")
    c.font = fonte(bold=True)
    c.fill = CINZA
    c.border = BORDA
    calculada(ws.cell(tot, 2), f"=SUM(B{MAT_INI}:B{MAT_FIM})", PESO, negrito=True)
    calculada(ws.cell(tot, 3), f"=SUM(C{MAT_INI}:C{MAT_FIM})", HORAS, negrito=True)
    ws.cell(tot, 2).fill = CINZA
    ws.cell(tot, 3).fill = CINZA
    ws.cell(tot + 2, 1, "Não repita o nome de uma matéria. Para renomear, troque aqui e nos registros antigos.").font = fonte(size=9, italic=True)
    larguras(ws, [36, 12, 16])
    ws.freeze_panes = f"A{MAT_INI}"


def aba_registro(wb):
    ws = wb.create_sheet("Registro")
    titulo(ws, "Registro de estudos", "Uma linha por sessão de estudo. Preencha só as células amarelas.")
    nomes = ["Data", "Matéria", "Assunto", "Tipo", "Tempo\n(minutos)", "Questões\nfeitas", "Acertos",
             "% de\nacerto", "Horas"]
    cabecalho(ws, 4, nomes)
    larguras(ws, [12, 28, 44, 12, 11, 11, 10, 10, 9])

    dv_mat = DataValidation(type="list", formula1=f"'Matérias'!$A${MAT_INI}:$A${MAT_FIM}", allow_blank=True)
    dv_tipo = DataValidation(type="list", formula1='"' + ",".join(TIPOS) + '"', allow_blank=True)
    # Sem validação de data: o Google Planilhas recusa datas digitadas com ela.
    dv_int = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                            error="Digite um número inteiro (0 ou mais).", showErrorMessage=True)
    for dv in (dv_mat, dv_tipo, dv_int):
        ws.add_data_validation(dv)
    dv_mat.add(f"B{REG_INI}:B{REG_FIM}")
    dv_tipo.add(f"D{REG_INI}:D{REG_FIM}")
    dv_int.add(f"E{REG_INI}:G{REG_FIM}")

    for r in range(REG_INI, REG_FIM + 1):
        entrada(ws.cell(r, 1), fmt=DATA)
        for col in (2, 3, 4):
            entrada(ws.cell(r, col))
        for col in (5, 6, 7):
            entrada(ws.cell(r, col), fmt="0")
        calculada(ws.cell(r, 8), f'=IF(N(F{r})=0,"",IF(N(G{r})>F{r},"Confira",N(G{r})/F{r}))', PCT)
        calculada(ws.cell(r, 9), f'=IF(E{r}="","",E{r}/60)', "0.00")

    for col, valor in enumerate(EXEMPLO, start=1):
        ws.cell(REG_INI, col).value = valor

    rng = f"H{REG_INI}:H{REG_FIM}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Confira"'],
                                                  font=Font(name=ARIAL, color="B42318", bold=True)))
    ws.freeze_panes = f"B{REG_INI}"
    ws.auto_filter.ref = f"A4:I{REG_FIM}"


def aba_painel(wb):
    ws = wb.create_sheet("Painel")
    titulo(ws, "Painel", "Digite a data da prova. O resto vem das abas Matérias e Registro.")
    larguras(ws, [34, 13, 13, 13, 11, 17, 13, 11, 11, 11, 11, 11])

    def rotulo(r, txt, cinza=True):
        c = ws.cell(r, 1, txt)
        c.font = fonte(bold=True)
        c.border = BORDA
        if cinza:
            c.fill = CINZA

    rotulo(4, "Data da prova", cinza=False)
    entrada(ws["B4"], DATA_PROVA, DATA)
    rotulo(5, "Ver a semana do dia (vazio = hoje)", cinza=False)
    entrada(ws["B5"], fmt=DATA)
    rotulo(6, "Semana mostrada (seg. a dom.)")
    calculada(ws["B6"], '=IF(B5="",TODAY(),B5)-WEEKDAY(IF(B5="",TODAY(),B5),2)+1', DATA)
    calculada(ws["C6"], "=B6+6", DATA)

    pend = " + ".join(f'COUNTIF(\'Revisões\'!${c}${REG_INI}:${c}${REG_FIM},"Pendente")' for c in "FIL")
    cards = [
        (8, "Dias até a prova", '=IF(B4="","",MAX(0,B4-TODAY()))', "0"),
        (9, "Total de horas estudadas", f"=SUM({faixa_reg('I')})", HORAS),
        (10, "Horas na semana mostrada", f"=SUM(D{PAI_INI}:D{PAI_FIM})", HORAS),
        (11, "Meta da semana (h)", f"=SUM(C{PAI_INI}:C{PAI_FIM})", HORAS),
        (12, "Questões feitas", f"=SUM({faixa_reg('F')})", "0"),
        (13, "% de acerto geral", f'=IF(B12=0,"",SUM({faixa_reg("G")})/B12)', PCT),
        (14, "Revisões pendentes", "=" + pend, "0"),
    ]
    for r, txt, f, fmt in cards:
        rotulo(r, txt)
        calculada(ws.cell(r, 2), f, fmt, negrito=True)
        ws.cell(r, 2).fill = CINZA
    for r in range(4, 15):
        ws.row_dimensions[r].height = 21

    nomes = ["Matéria", "Peso", "Meta\n(h/semana)", "Horas na\nsemana", "% da\nmeta", "Situação na\nsemana",
             "Horas no\ntotal", "% das\nhoras", "% do\npeso", "Questões", "Acertos", "% de\nacerto"]
    cabecalho(ws, PAI_INI - 1, nomes)
    REG_B, REG_A, REG_I = faixa_reg("B"), faixa_reg("A"), faixa_reg("I")
    for i in range(PAI_FIM - PAI_INI + 1):
        r = PAI_INI + i
        m = MAT_INI + i
        calculada(ws.cell(r, 1), f"=IF('Matérias'!A{m}=\"\",\"\",'Matérias'!A{m})")
        calculada(ws.cell(r, 2), f'=IF(A{r}="","",N(\'Matérias\'!B{m}))', PESO)
        calculada(ws.cell(r, 3), f'=IF(A{r}="","",N(\'Matérias\'!C{m}))', HORAS)
        calculada(ws.cell(r, 4), f'=IF(A{r}="","",SUMIFS({REG_I},{REG_B},A{r},{REG_A},">="&$B$6,{REG_A},"<="&$C$6))', HORAS)
        calculada(ws.cell(r, 5), f'=IF(OR(A{r}="",N(C{r})=0),"",D{r}/C{r})', PCT)
        calculada(ws.cell(r, 6), f'=IF(A{r}="","",IF(N(C{r})=0,"Sem meta",IF(D{r}>=C{r},"Meta cumprida","Abaixo da meta")))')
        calculada(ws.cell(r, 7), f'=IF(A{r}="","",SUMIFS({REG_I},{REG_B},A{r}))', HORAS)
        calculada(ws.cell(r, 8), f'=IF(OR(A{r}="",$B$9=0),"",G{r}/$B$9)', PCT)
        calculada(ws.cell(r, 9), f'=IF(OR(A{r}="",SUM($B${PAI_INI}:$B${PAI_FIM})=0),"",B{r}/SUM($B${PAI_INI}:$B${PAI_FIM}))', PCT)
        calculada(ws.cell(r, 10), f'=IF(A{r}="","",SUMIFS({faixa_reg("F")},{REG_B},A{r}))', "0")
        calculada(ws.cell(r, 11), f'=IF(A{r}="","",SUMIFS({faixa_reg("G")},{REG_B},A{r}))', "0")
        calculada(ws.cell(r, 12), f'=IF(OR(A{r}="",N(J{r})=0),"",K{r}/J{r})', PCT)

    rng = f"A{PAI_INI}:L{PAI_FIM}"
    ws.conditional_formatting.add(rng, FormulaRule(
        formula=[f'$F{PAI_INI}="Abaixo da meta"'],
        fill=PatternFill(start_color="FDE2E1", end_color="FDE2E1", fill_type="solid"),
        font=Font(name=ARIAL, color="B42318")))
    ws.conditional_formatting.add(f"F{PAI_INI}:F{PAI_FIM}", CellIsRule(
        operator="equal", formula=['"Meta cumprida"'], font=Font(name=ARIAL, color="027A48", bold=True)))
    nota = PAI_FIM + 2
    ws.cell(nota, 1, "Vermelho: matéria abaixo da meta na semana mostrada. "
                     "Compare % das horas com % do peso para ver se o tempo segue o edital.").font = fonte(size=9, italic=True)

    # Gráfico: horas na semana x meta, por matéria
    ch = BarChart()
    ch.type = "col"
    ch.grouping = "clustered"
    ch.title = "Horas na semana x meta"
    ch.y_axis.title = "Horas"
    ch.roundedCorners = False
    ch.legend.position = "b"
    ch.legend.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.y_axis.number_format = "0"
    cats = Reference(ws, min_col=1, min_row=PAI_INI, max_row=PAI_FIM)
    ch.add_data(Reference(ws, min_col=4, min_row=PAI_INI, max_row=PAI_FIM))
    ch.add_data(Reference(ws, min_col=3, min_row=PAI_INI, max_row=PAI_FIM))
    ch.set_categories(cats)
    ch.series[0].graphicalProperties.solidFill = "2E6FD8"
    ch.series[0].graphicalProperties.line.noFill = True
    ch.series[1].graphicalProperties.solidFill = "C9D3E0"
    ch.series[1].graphicalProperties.line.noFill = True
    ch.series[0].tx = SeriesLabel(v="Horas na semana")
    ch.series[1].tx = SeriesLabel(v="Meta")
    ch.gapWidth = 60
    ch.width = 21
    ch.height = 8.6
    ws.add_chart(ch, "E3")
    ws.freeze_panes = None


def aba_revisoes(wb):
    ws = wb.create_sheet("Revisões")
    titulo(ws, "Revisões", "Cada registro de Teoria gera revisões em 1, 7 e 30 dias. Ao revisar, escolha Sim em Feita?.")
    nomes = ["Estudado em", "Matéria", "Assunto",
             "Revisão 1\n(1 dia)", "Feita?", "Situação",
             "Revisão 2\n(7 dias)", "Feita?", "Situação",
             "Revisão 3\n(30 dias)", "Feita?", "Situação"]
    cabecalho(ws, 4, nomes)
    larguras(ws, [12, 26, 40, 12, 8, 11, 12, 8, 11, 12, 8, 11])
    dv_sim = DataValidation(type="list", formula1='"Sim"', allow_blank=True)
    ws.add_data_validation(dv_sim)
    for r in range(REG_INI, REG_FIM + 1):
        calculada(ws.cell(r, 1), f'=IF(AND(Registro!D{r}="Teoria",Registro!A{r}<>""),Registro!A{r},"")', DATA)
        calculada(ws.cell(r, 2), f'=IF(A{r}="","",Registro!B{r})')
        calculada(ws.cell(r, 3), f'=IF(A{r}="","",Registro!C{r}&"")')
        for col, dias in ((4, 1), (7, 7), (10, 30)):
            d = ws.cell(r, col).column_letter
            feita = ws.cell(r, col + 1).column_letter
            calculada(ws.cell(r, col), f'=IF($A{r}="","",$A{r}+{dias})', DATA)
            entrada(ws.cell(r, col + 1))
            calculada(ws.cell(r, col + 2),
                      f'=IF({d}{r}="","",IF({feita}{r}="Sim","Feita",IF({d}{r}<=TODAY(),"Pendente","Agendada")))')
    for col in "EHK":
        dv_sim.add(f"{col}{REG_INI}:{col}{REG_FIM}")
    for col in "FIL":
        rng = f"{col}{REG_INI}:{col}{REG_FIM}"
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Pendente"'],
                                                      fill=PatternFill(start_color="FEF0C7", end_color="FEF0C7", fill_type="solid"),
                                                      font=Font(name=ARIAL, color="B54708", bold=True)))
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Feita"'],
                                                      font=Font(name=ARIAL, color="027A48", bold=True)))
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Agendada"'],
                                                      font=Font(name=ARIAL, color="667085")))
    ws.freeze_panes = f"D{REG_INI}"
    ws.auto_filter.ref = f"A4:L{REG_FIM}"


def montar(registros=None, data_prova=None, semana=None, feitas=None):
    """Monta a pasta de trabalho.

    registros: lista de tuplas (data, matéria, assunto, tipo, minutos, questões, acertos) que
    substituem o exemplo a partir da linha 5 (só para as cópias de teste e de prévia).
    feitas: lista de (linha, coluna 'E'|'H'|'K') marcadas como Sim na aba Revisões.
    """
    wb = Workbook()
    aba_como_usar(wb)
    aba_materias(wb)
    aba_registro(wb)
    aba_painel(wb)
    aba_revisoes(wb)
    if registros:
        reg = wb["Registro"]
        for i, linha in enumerate(registros):
            for col, valor in enumerate(linha, start=1):
                reg.cell(REG_INI + i, col).value = valor
    if data_prova is not None:
        wb["Painel"]["B4"].value = data_prova
    if semana is not None:
        wb["Painel"]["B5"].value = semana
    for r, col in (feitas or []):
        wb["Revisões"][f"{col}{r}"].value = "Sim"
    wb.active = 2  # abre na aba Registro
    for ws in wb.worksheets:
        ws.sheet_view.tabSelected = ws.title == "Registro"
    return wb


def main():
    saida = Path(sys.argv[1]) if len(sys.argv) > 1 else SAIDA
    saida.parent.mkdir(parents=True, exist_ok=True)
    montar().save(saida)
    print(saida)


if __name__ == "__main__":
    main()
