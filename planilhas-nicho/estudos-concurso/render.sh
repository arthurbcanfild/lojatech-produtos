#!/bin/sh
# render.sh arquivo.html largura saida.png  -> mede a altura da página e tira o print do tamanho exato
CH="C:/Program Files/Google/Chrome/Application/chrome.exe"
TMP="${CHROME_TMP:-$(mktemp -d)}"
ARQ=$(cd "$(dirname "$1")" && pwd -W)/$(basename "$1")
OUT=$(cd "$(dirname "$3")" && pwd -W)/$(basename "$3")
H=$("$CH" --headless=new --disable-gpu --user-data-dir="$TMP" --window-size=$2,600 --virtual-time-budget=8000 \
  --dump-dom "file:///$ARQ" 2>/dev/null | grep -o 'data-altura="[0-9]*"' | grep -o '[0-9]*')
H=${H:-${4:-800}}
"$CH" --headless=new --disable-gpu --hide-scrollbars --window-size=$2,$H --virtual-time-budget=8000 \
  --user-data-dir="$TMP" --screenshot="$OUT" "file:///$ARQ" 2>/dev/null
echo "$3 ${2}x$H"
