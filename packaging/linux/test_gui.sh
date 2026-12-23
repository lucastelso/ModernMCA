#!/usr/bin/env bash
# Opens the GUI in a virtual X11 (xvfb) with the fictitious example and checks that it stays open for 20 s.
#   packaging/linux/test_gui.sh <executable> <examples folder>
# Used in CI on the freshly built executable and in the containers with the .deb/.rpm installed (a clean install:
# checks that the dependencies declared in the package are enough for the GUI).
set -u
EXECUTABLE="$1"
EXAMPLES="$2"
FOLDER="$(mktemp -d)"
cp "$EXAMPLES/cultural_survey.acm.json" "$EXAMPLES/cultural_survey.csv" "$FOLDER/"
QT_QPA_PLATFORM=xcb xvfb-run -a timeout 20 "$EXECUTABLE" "$FOLDER/cultural_survey.acm.json"
code=$?
if [ "$code" != 124 ]; then
  echo "the GUI exited with code $code; diagnosis:" >&2
  INTERNAL="$(dirname "$(readlink -f "$(command -v "$EXECUTABLE")")")/_internal"
  PLUGIN="$(find "$INTERNAL" -name 'libqxcb.so' | head -1)"
  echo "plugin: $PLUGIN" >&2
  LD_LIBRARY_PATH="$INTERNAL" ldd "$PLUGIN" >&2
  QT_DEBUG_PLUGINS=1 QT_QPA_PLATFORM=xcb xvfb-run -a timeout 10 "$EXECUTABLE" "$FOLDER/cultural_survey.acm.json" 2>&1 \
    | grep -iE "cannot|error|fail|not found|undefined|version" | head -20 >&2
  exit 1
fi
echo "GUI ok (xcb)"
