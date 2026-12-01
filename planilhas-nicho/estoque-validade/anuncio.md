# Anúncio: Planilha de Controle de Estoque com Validade (entrega automática)

- **Categoria:** Outros › Serviços Digitais › Outros Serviços
- **Tipo:** produto com entrega automática (link de cópia do Google Planilhas)
- **Preço:** R$ 3,90
- **Arquivo:** `saida/Controle-de-Estoque-com-Validade.xlsx` (gerado por `gerar.py`)
- **Imagens:** capa `imagens/capa.png` (1280x760); galeria `imagens/previa-estoque.png`, `imagens/previa-validade.png`, `imagens/previa-resumo.png`. As prévias mostram a cópia de teste (8 produtos, 21 movimentações) com os valores calculados pelas fórmulas da própria planilha.

## Título

Planilha de Estoque com Validade | Google Planilhas | Entrega Automática

## Descrição

Planilha para controlar o estoque de um pequeno comércio, mercadinho, lanchonete ou revenda: quanto tem de cada produto, quanto vale esse estoque, o que precisa repor e quais lotes estão vencidos ou perto de vencer.

O que vem em cada aba
• Como usar: o passo a passo, em uma tela.
• Produtos: código, nome, categoria, unidade, estoque mínimo, custo e preço de venda. Mostra a margem de cada produto. Até 200 produtos.
• Movimentações: data, código (escolhido numa lista), tipo Entrada ou Saída (lista), quantidade, lote, validade do lote e observação. Até 1000 movimentações.
• Estoque: entradas, saídas, saldo atual, valor em estoque a custo e a preço de venda de cada produto, e o aviso "Repor" quando o saldo chega no estoque mínimo.
• Validade: cada lote que entrou com validade, quanto sobrou dele, quantos dias faltam para vencer (contados a partir de hoje) e a situação: Vencido, Vence em 30 dias, OK ou Esgotado, com cores.
• Resumo: total de itens, valor total em estoque, produtos para repor, lotes vencidos e lotes que vencem em 30 dias, a lista do que repor e um gráfico do saldo de cada produto comparado ao estoque mínimo.

Como usar
Você preenche só as células amarelas: cadastra os produtos uma vez e lança cada entrada e saída. Estoque, Validade e Resumo são calculados sozinhos.
Para acompanhar a validade, informe o lote e a data de validade na entrada, e o mesmo lote na saída. Assim a planilha sabe quanto sobrou de cada lote.
Vem com uma linha de exemplo em Produtos e em Movimentações, que você apaga ou escreve por cima.
As imagens do anúncio mostram a planilha com 8 produtos de exemplo lançados. Você recebe ela em branco, só com a linha de exemplo.

Entrega
Automática. Você recebe o link da planilha no Google Planilhas e cria a sua cópia com um clique. A cópia fica no seu Google Drive e só você mexe nela.
Para usar no Excel: Arquivo > Fazer download > Microsoft Excel (.xlsx).

Requisitos
Uma conta Google (gratuita) para usar no Google Planilhas, ou Excel/LibreOffice no computador.

Observação
É um modelo genérico de controle de estoque. Não emite nota fiscal e não se liga a caixa, PDV ou maquininha: as entradas e saídas são lançadas por você.

## Texto da entrega automática

Obrigado pela compra! Abra o link abaixo e clique em "Fazer uma cópia". A cópia fica no seu Google Drive e só você mexe nela.
https://docs.google.com/spreadsheets/d/1jcQzCSkU2Qx2OGL_cvV5DaqsjeeoziZYFJylLxFFumE/copy

Para usar no Excel: depois de copiar, vá em Arquivo > Fazer download > Microsoft Excel (.xlsx).
Comece pela aba "Como usar". Dúvidas, chame no chat do pedido.

## Publicado (30/11/2026)

- Anúncio #1894961, R$ 3,90, Diamante + Plano MAX, categoria Outros › Serviços Digitais › Outros Serviços › Item. Enviado para análise.
- Planilha no Drive: "Controle de Estoque com Validade" (convertida para Google Planilhas e conferida lá: fórmulas, listas e gráficos funcionando), compartilhada como "qualquer pessoa com o link: leitor".
- Link de cópia: https://docs.google.com/spreadsheets/d/1jcQzCSkU2Qx2OGL_cvV5DaqsjeeoziZYFJylLxFFumE/copy
- Entrega automática ativa com 50 itens (texto acima, separador @@@). Repor quando acabar.
- A descrição publicada termina com a linha de autoria: "Planilha autoral da LojaTech: estrutura, fórmulas e gráficos feitos do zero por nós. Não é revenda de modelo de terceiros."
- Imagens enviadas: imagens/capa.png e imagens/ggmax-previa-*.png.

## Arquivos e comandos

- `gerar.py` gera a planilha de entrega; `gerar.py --demo testes/estoque-demo.xlsx` gera a cópia de teste.
- `verificar.py` gera as duas, recalcula com a biblioteca formulas (`calcular.py`) e confere contra contas feitas à mão.
- `testes/revisao_extra.py` (revisão): casos de borda numa cópia separada (16 produtos, código numérico, lote vencendo hoje, saída maior que a entrada, validade digitada como texto, código não cadastrado).
- `previa.py` monta `previa/*.html` a partir dos valores calculados; `capa.py` monta `capa.html`; `render.sh` renderiza em PNG com o Chrome.
