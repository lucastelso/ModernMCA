#!/usr/bin/env bash
# Builds the AppImage, the .deb and the .rpm from dist/modernmca (made by PyInstaller).
#   packaging/linux/build.sh [version]
# Uses `appimagetool` and `nfpm` from PATH; without them, downloads appimagetool and runs nfpm in a container
# (docker or podman).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
VERSION="${1:-$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml | head -1)}"
export VERSION
DIST="$ROOT/dist"
[ -x "$DIST/modernmca/modernmca" ] || { echo "dist/modernmca is missing (run PyInstaller first)" >&2; exit 1; }

# ---------------------------------------------------------------- AppImage
APPDIR="$ROOT/build/AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/lib" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a "$DIST/modernmca" "$APPDIR/usr/lib/modernmca"
install -m 755 packaging/linux/AppRun "$APPDIR/AppRun"
cp packaging/linux/modernmca.desktop "$APPDIR/modernmca.desktop"
cp packaging/linux/modernmca.desktop "$APPDIR/usr/share/applications/"
cp packaging/icons/modernmca_256.png "$APPDIR/modernmca.png"
cp packaging/icons/modernmca_256.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/modernmca.png"
ln -sf modernmca.png "$APPDIR/.DirIcon"
cp LICENSE THIRD_PARTY_NOTICES.md "$APPDIR/usr/lib/modernmca/"

APPIMAGETOOL="${APPIMAGETOOL:-$(command -v appimagetool || true)}"
if [ -z "$APPIMAGETOOL" ]; then
  APPIMAGETOOL="$ROOT/build/appimagetool-x86_64.AppImage"
  [ -x "$APPIMAGETOOL" ] || {
    curl -fsSL -o "$APPIMAGETOOL" \
      https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$APPIMAGETOOL"; }
fi
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 "$APPIMAGETOOL" --no-appstream "$APPDIR" \
  "$DIST/ModernMCA-$VERSION-x86_64.AppImage"

# ---------------------------------------------------------------- .deb and .rpm
cp LICENSE THIRD_PARTY_NOTICES.md "$DIST/modernmca/"
if command -v nfpm >/dev/null; then
  NFPM=(nfpm)
else
  CONTAINER="$(command -v docker || command -v podman)"
  NFPM=("$CONTAINER" run --rm -e VERSION -v "$ROOT:/src:z" -w /src docker.io/goreleaser/nfpm:latest)
fi
for package in deb rpm; do
  "${NFPM[@]}" package --config packaging/linux/nfpm.yaml --packager "$package" --target dist/
done
ls -lh "$DIST"/*.AppImage "$DIST"/*.deb "$DIST"/*.rpm
