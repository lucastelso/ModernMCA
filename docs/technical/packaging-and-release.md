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

## Nuitka (evaluated for 0.4.0, not adopted)

[Nuitka](https://github.com/Nuitka/Nuitka) compiles Python modules to C and links them with libpython. It was
evaluated as a replacement for PyInstaller before 0.4.0.

**Viability and safety.** Nuitka 4.4 supports Python 3.14 officially (since 4.2), has a PySide6 plugin and is the
engine behind `pyside6-deploy`, Qt's own deployment tool. Since 4.0 it is licensed under the AGPL-3.0 with a runtime
exception for the compiled programs, which is compatible with ModernMCA's license. It is a mature open-source project;
nothing in it is unsafe. Points of attention: it downloads tools at build time (on Windows, a C compiler helper and
dependency tools; for installers, appimagetool), which would have to be pinned; compiled Windows binaries are known to
trigger antivirus false positives (the guidance to avoid them is part of the commercial edition); and hiding the source
code, a common reason to use it, has no point in an AGPL project.

**Experiment.** Same source tree (commit of 0.4.0), Linux, Python 3.14, gcc 16 with ccache, 20 cores; Nuitka 4.4.4 in
standalone mode with the PySide6 plugin and the same exclusions as the PyInstaller spec, against a local PyInstaller
build with `packaging/pyinstaller/modernmca.spec`. Both builds passed `--selftest` (identical results) and kept the GUI
open on the example project. Timings are medians of 3 to 7 runs, with an empty label cache each time.

| | PyInstaller | Nuitka | Nuitka / PyInstaller |
|---|---|---|---|
| Build time | 54 s | 19 min cold (6.5 min with a warm ccache) | ≈ 21× |
| Folder size | 291 MB | 520 MB (the compiled executable alone: 239 MB) | 1.79 |
| Compressed (tar + xz -6) | 87 MB | 121 MB | 1.39 |
| Start-up (`--version`) | 0.57 s | 0.40 s | 0.70 |
| `--selftest` (analysis, tests, figures, export) | 8.73 s | 8.99 s | 1.03 |
| `generate` of the example (tests and every figure with label adjustment) | 10.38 s | 10.78 s | 1.04 |

**Decision: keep PyInstaller.** The criteria set beforehand were: pass the selftest and the GUI check, and gain at least
25% in start-up or in generation, or 20% in size, with a build under about 30 minutes in CI. Start-up was 30% faster,
which meets its threshold in relative terms, but it is 0.17 s (compiled module imports); the actual work was 3–4%
slower, because the heavy lifting is already compiled code (numpy, scipy, matplotlib's Agg, Qt) and Nuitka's code for
the rest is not faster than CPython's here; the download grew by 39%; and a cold build that takes 19 minutes on 20 cores
would take well over an hour on the 4-core GitHub runners, on each platform, which fails the build-time condition. The
PyInstaller spec is also tuned (plugin and orphan pruning, checked strip, the xcb libraries), work that would have to be
redone. A Windows build was not attempted, since the Linux results already ruled the change out.

It is worth revisiting if start-up time becomes important (for instance, many short command-line runs), or if a future
Nuitka release produces much smaller distributions.
