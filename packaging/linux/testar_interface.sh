#!/usr/bin/env bash
# Abre a interface num X11 virtual (xvfb) com o exemplo fictício e confere que ela continua aberta por 20 s.
#   packaging/linux/testar_interface.sh <executável> <pasta dos exemplos>
# Usado no CI no executável recém-compilado e nos contêineres com o .deb/.rpm instalado (instalação limpa: confere
# que as dependências declaradas no pacote bastam para a interface).
set -u
EXECUTAVEL="$1"
EXEMPLOS="$2"
PASTA="$(mktemp -d)"
cp "$EXEMPLOS/cultural_survey.acm.json" "$EXEMPLOS/cultural_survey.csv" "$PASTA/"
QT_QPA_PLATFORM=xcb xvfb-run -a timeout 20 "$EXECUTAVEL" "$PASTA/cultural_survey.acm.json"
codigo=$?
[ "$codigo" = 124 ] || { echo "a interface saiu com código $codigo" >&2; exit 1; }
echo "interface ok (xcb)"
