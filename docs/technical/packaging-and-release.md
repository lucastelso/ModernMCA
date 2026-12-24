# Packaging and release

The app is distributed as a Windows installer and portable zip, a `.deb`, an `.rpm` and an AppImage, all built on
GitHub Actions from one PyInstaller build per platform.

## PyInstaller

`packaging/pyinstaller/modernmca.spec` builds `dist/modernmca/` in **one-dir** mode (the Qt libraries stay separate
files, which makes the LGPL easier to comply with):

```bash
uv run --group packaging pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm
dist/modernmca/modernmca --selftest
```

* Linux: one executable, `modernmca` (no arguments: the GUI; a command or option: the CLI). Windows: `ModernMCA.exe`
  (GUI, no console) and `modernmca-cli.exe` (CLI). Both start from `packaging/pyinstaller/launcher.py`, the same as
  `python -m modernmca`.
* Data files: the examples and the window icon (`collect_data_files("modernmca")`) and, from plotly, only `plotly.min.js`
  and the "plotly" theme (the interactive map does not import plotly's Python code).
* Size: Qt plugins the app does not use (`PLUGINS_OUT`, including the GTK3 theme, which would pull in the whole GTK
  stack) and Qt translations other than the GUI languages (`QT_TRANSLATIONS`) are left out; on Linux,
  `_prune_orphans` drops the libraries nobody needs any more, and every ELF file is stripped one by one and checked
  (`_checked_strip`), because the strip of the old binutils used to build the packages breaks some wheels' libraries.

## Linux packages

`packaging/linux/build.sh [version]` turns `dist/modernmca` into:

* an **AppImage** (`AppRun` starts the PyInstaller executable; built with `appimagetool`, on Ubuntu 22.04 so it runs on
  distributions from 2022 on);
* a **.deb** and an **.rpm** with nfpm (`nfpm.yaml`): the app goes to `/opt/modernmca`, with a `/usr/bin/modernmca`
  link, the desktop entry and the icons, and declares the X11/EGL libraries Qt needs.

`test_gui.sh` opens the GUI in a virtual X11 display and checks it stays open; CI runs it on the fresh build and inside
clean Ubuntu, Debian and Fedora containers with the packages installed.

## Windows installer

`packaging/windows/modernmca.iss` (Inno Setup 6) builds `ModernMCA-<version>-windows-x64-setup.exe` from
`dist\modernmca` (`iscc /DVersion=<version> packaging\windows\modernmca.iss`), in English, Brazilian Portuguese and
French, with a per-user install by default. The installer is not code-signed yet, so SmartScreen warns on the first run.

## Release workflow

`.github/workflows/release.yml` runs on a `v*` tag (and, without publishing, on pushes to `app` that touch the source or
the packaging):

1. **linux** (Ubuntu 22.04): tests, PyInstaller, selftest, GUI check (offscreen and virtual X11), AppImage, .deb and
   .rpm, selftest and GUI check in containers;
2. **windows**: PyInstaller, selftest, portable zip, installer and a silent install followed by the selftest;
3. **publish** (tags only): `packaging/release_notes.py` joins the version's section of each changelog
   (`CHANGELOG.md`, `CHANGELOG.fr.md`, `CHANGELOG.pt-BR.md`) with the download instructions of each language, and the
   Release is created with every package and `SHA256SUMS.txt`.

### Release checklist

1. Update the version in `pyproject.toml` and `src/modernmca/__init__.py`.
2. Write the version's section in every changelog (`tests/test_changelog.py` checks they agree).
3. `uv run pytest` with the private fixtures: no golden test skipped or failing.
4. Push to `app` and wait for CI and the release build to pass; merge into `main`.
5. Tag `vX.Y.Z` on `main` and push the tag; check the Release page.

## Nuitka

(Evaluated for 0.4.0; see below.)
