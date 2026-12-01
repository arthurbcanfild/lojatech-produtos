#!/bin/sh
# Renderiza um HTML em PNG com o Chrome headless.
# Uso: sh render.sh <arquivo.html> <saida.png> <largura> <altura>
AQUI="$(cd "$(dirname "$0")" && pwd)"
PERFIL="$AQUI/testes/chrome-perfil"
mkdir -p "$PERFIL"
HTML="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
SAIDA="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
HTML_WIN="$(cygpath -m "$HTML" 2>/dev/null || echo "$HTML")"
SAIDA_WIN="$(cygpath -w "$SAIDA" 2>/dev/null || echo "$SAIDA")"
"C:/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu --hide-scrollbars \
  --window-size="$3,$4" --virtual-time-budget=8000 --user-data-dir="$(cygpath -w "$PERFIL" 2>/dev/null || echo "$PERFIL")" \
  --screenshot="$SAIDA_WIN" "file:///$HTML_WIN" 2>/dev/null
ls -la "$SAIDA"
