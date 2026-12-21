#!/usr/bin/env bash
# Monta o AppImage, o .deb e o .rpm a partir de dist/modernmca (gerado pelo PyInstaller).
#   packaging/linux/construir.sh [versão]
# Usa `appimagetool` e `nfpm` do PATH; sem eles, baixa o appimagetool e roda o nfpm em contêiner (docker ou podman).
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$RAIZ"
VERSAO="${1:-$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml | head -1)}"
export VERSAO
DIST="$RAIZ/dist"
[ -x "$DIST/modernmca/modernmca" ] || { echo "falta dist/modernmca (rode o PyInstaller antes)" >&2; exit 1; }

# ---------------------------------------------------------------- AppImage
APPDIR="$RAIZ/build/AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/lib" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a "$DIST/modernmca" "$APPDIR/usr/lib/modernmca"
install -m 755 packaging/linux/AppRun "$APPDIR/AppRun"
cp packaging/linux/modernmca.desktop "$APPDIR/modernmca.desktop"
cp packaging/linux/modernmca.desktop "$APPDIR/usr/share/applications/"
cp packaging/icones/modernmca_256.png "$APPDIR/modernmca.png"
cp packaging/icones/modernmca_256.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/modernmca.png"
ln -sf modernmca.png "$APPDIR/.DirIcon"
cp LICENSE THIRD_PARTY_NOTICES.md "$APPDIR/usr/lib/modernmca/"

APPIMAGETOOL="${APPIMAGETOOL:-$(command -v appimagetool || true)}"
if [ -z "$APPIMAGETOOL" ]; then
  APPIMAGETOOL="$RAIZ/build/appimagetool-x86_64.AppImage"
  [ -x "$APPIMAGETOOL" ] || {
    curl -fsSL -o "$APPIMAGETOOL" \
      https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$APPIMAGETOOL"; }
fi
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$APPIMAGETOOL" --no-appstream "$APPDIR" \
  "$DIST/ModernMCA-$VERSAO-x86_64.AppImage"

# ---------------------------------------------------------------- .deb e .rpm
cp LICENSE THIRD_PARTY_NOTICES.md "$DIST/modernmca/"
if command -v nfpm >/dev/null; then
  NFPM=(nfpm)
else
  CONTEINER="$(command -v docker || command -v podman)"
  NFPM=("$CONTEINER" run --rm -e VERSAO -v "$RAIZ:/src:z" -w /src docker.io/goreleaser/nfpm:latest)
fi
for pacote in deb rpm; do
  "${NFPM[@]}" package --config packaging/linux/nfpm.yaml --packager "$pacote" --target dist/
done
ls -lh "$DIST"/*.AppImage "$DIST"/*.deb "$DIST"/*.rpm
