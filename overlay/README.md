# Overlay animado para live (OBS)

Pack de 6 cenas em HTML, CSS e JS puros (só a fonte de letra vem do Google Fonts). Cada cena entra no OBS como **fonte de navegador**. Tudo é configurado pela URL; não há arquivo para editar. Anúncio pronto em `anuncio.md`.

## Estrutura

| Arquivo | O que é | Tamanho horizontal | Tamanho vertical |
|---|---|---|---|
| `comecando.html` | "Começando em breve", contagem opcional | 1920x1080 | 1080x1920 |
| `pausa.html` | "Volto já", contagem opcional | 1920x1080 | 1080x1920 |
| `encerrando.html` | "Obrigado por assistir" + redes | 1920x1080 | 1080x1920 |
| `barra-redes.html` | Barra que alterna as redes (transparente) | 1000x110 | 1000x130 |
| `moldura-webcam.html` | Moldura animada da câmera (meio transparente) | 640x360 | 960x540 |
| `moldura-chat.html` | Moldura do chat (meio transparente) | 460x720 | 960x520 |
| `configurador.html` | Página do comprador: formulário, prévia ao vivo e botão de copiar cada URL | | |
| `guia-obs.html` | Passo a passo do OBS, tamanhos, camadas, vertical e problemas comuns | | |
| `index.html` | Abre o configurador (repassa os parâmetros da URL) | | |
| `comum/overlay.js`, `comum/overlay.css` | Código comum: parâmetros, cores, temas, ícones, contagem, moldura em SVG | | |
| `previas/` | Só para o anúncio: `palco.html` (cenas reais sobre jogo, câmera e chat fictícios), `anuncio/*.html` (capa e galeria), `renderizar.py`, `verificar.py` | | |
| `imagens/` | PNGs gerados: capa, galeria e uma captura de cada cena | | |

As telas cheias desenham num quadro de 1920x1080 ou 1080x1920 e se ajustam a qualquer tamanho de fonte. A barra e as molduras ocupam a largura e a altura que a fonte tiver.

## Parâmetros da URL

| Parâmetro | Exemplo | Vale para |
|---|---|---|
| `nome` | `nome=Nina%20Lumen` | todas (vazio: some) |
| `tema` | `neon` (padrão), `arcade`, `minimal` | todas |
| `cor` | `cor=%23ff2e88` (padrão) | todas |
| `cor2` | `cor2=%237b5cff` (sem ele, usa a do tema: neon `#7b5cff`, arcade `#ffd23f`, minimal `#2b2a33`) | todas |
| `formato` | `horizontal` ou `vertical` (sem ele, decide pela proporção da fonte) | todas |
| `twitch`, `kick`, `youtube`, `tiktok`, `insta`, `x`, `discord` | `insta=ninalumen` (o @ é posto sozinho; com `.`, `/` ou espaço, mostra como veio, por exemplo `discord=discord.gg/abc`) | começando, pausa, encerrando, barra |
| `minutos` | `minutos=5` | começando, pausa |
| `hora` | `hora=20:30` (conta até esse horário; tem prioridade sobre `minutos`; se o horário já passou há mais de 12 h, conta até o de amanhã, por exemplo `hora=00:30` configurado às 23:00) | começando, pausa |
| `frase` | `frase=Hoje%3A%20ranked` | começando (pausa: padrão "Pausa rápida"; encerrando: "Até a próxima live") |
| `tempo` | `tempo=6` (segundos em cada rede, de 2 a 60) | barra |
| `etiqueta` | `etiqueta=0` esconde o nome | moldura da câmera |
| `titulo` | `titulo=Comentários` (padrão "Chat") | moldura do chat |

Exemplo: `comecando.html?nome=Nina%20Lumen&tema=neon&cor=%23ff2e88&formato=vertical&twitch=ninalumen&tiktok=ninalumen&minutos=5`

O configurador monta essas URLs a partir do endereço em que ele mesmo está (arquivo local ou site). No Cloudflare Pages, que tira o `.html` do endereço, ele gera as URLs sem `.html`. O configurador também aceita os mesmos parâmetros na própria URL para abrir já preenchido (a contagem da pausa ali se chama `pausa`), e lembra a última configuração no navegador.

## Gerar as imagens e testar

Com o Python da venv (precisa de `aiohttp`) e o Chrome instalado:

- `python previas/renderizar.py` gera tudo em `imagens/` (cenas, exemplos e, por último, capa e galeria). Pode passar só alguns nomes: `python previas/renderizar.py capa.png`.
- `python previas/verificar.py` abre cada cena em tempo real nos 3 temas e 2 formatos e confere: sem erro de JavaScript, sem rolagem, contagem andando (também com horário de amanhã), barra trocando de rede, HTML na URL mostrado como texto, conteúdo que não fica por baixo das redes quando são muitas, meio transparente nas molduras, URLs e tamanhos do configurador (também com valor inválido na URL), e as páginas em 560 px de largura.

As capturas usam o Chrome em tempo real (protocolo de depuração) porque, no `--screenshot` com tempo virtual, as animações iniciadas depois do carregamento ficam congeladas no primeiro quadro.

## Falta

- Publicar a pasta (sem `previas/` e `imagens/`, se quiser) num endereço fixo e trocar [LINK DO CONFIGURADOR] e [LINK DO GUIA] no `anuncio.md`. Depende do seu ok.
- Testar no OBS de verdade (as cenas foram testadas no Chrome, que é o mesmo motor da fonte de navegador do OBS).
