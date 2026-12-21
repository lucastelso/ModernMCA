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
if [ "$codigo" != 124 ]; then
  echo "a interface saiu com código $codigo; diagnóstico:" >&2
  INTERNO="$(dirname "$(readlink -f "$(command -v "$EXECUTAVEL")")")/_internal"
  PLUGIN="$(find "$INTERNO" -name 'libqxcb.so' | head -1)"
  echo "plugin: $PLUGIN" >&2
  LD_LIBRARY_PATH="$INTERNO" ldd "$PLUGIN" >&2
  QT_DEBUG_PLUGINS=1 QT_QPA_PLATFORM=xcb xvfb-run -a timeout 10 "$EXECUTAVEL" "$PASTA/cultural_survey.acm.json" 2>&1 \
    | grep -iE "cannot|error|fail|not found|undefined|version" | head -20 >&2
  exit 1
fi
echo "interface ok (xcb)"
