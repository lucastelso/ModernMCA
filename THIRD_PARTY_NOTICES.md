# Third-party software / Software de terceiros

ModernMCA itself is released under the GNU Affero General Public License, version 3 or later (see `LICENSE`). The installers and the AppImage bundle a Python
interpreter and the libraries below, each under its own license. The full license texts ship inside the packages
(`_internal/*.dist-info/` and `_internal/PySide6/`), and can also be read at each project's homepage.

O ModernMCA é distribuído sob a GNU Affero General Public License, versão 3 ou posterior (ver `LICENSE`). Os instaladores e o AppImage incluem um interpretador
Python e as bibliotecas abaixo, cada uma com a sua licença.

| Component | License |
|---|---|
| Python (CPython) | Python Software Foundation License |
| Qt 6 / PySide6-Essentials, Shiboken6 | LGPL-3.0-only (also GPL-2.0 / GPL-3.0) |
| NumPy | BSD-3-Clause (and 0BSD, MIT, Zlib, CC0-1.0 for bundled parts) |
| SciPy | BSD-3-Clause |
| pandas | BSD-3-Clause |
| Matplotlib | Matplotlib License (PSF-based) |
| adjustText (algorithm adapted in `modernmca/viz/adjust.py`; see below) | MIT |
| plotly.js (from the plotly package) | MIT |
| openpyxl, et-xmlfile | MIT |
| odfpy | Apache-2.0 / GPL-2.0-or-later / LGPL-2.1-or-later (multi-licensed) |
| Pillow | MIT-CMU (HPND) |
| fontTools, pyparsing | MIT |
| contourpy, cycler, kiwisolver, python-dateutil | BSD |
| packaging | Apache-2.0 OR BSD-2-Clause |
| defusedxml | PSF License |
| tzdata | Apache-2.0 |
| PyInstaller bootloader | GPL-2.0 with the PyInstaller bootloader exception |

## Qt and the LGPL

ModernMCA uses Qt through PySide6 under the GNU Lesser General Public License v3. The packages are built in
PyInstaller's *one-dir* mode: the Qt and PySide6 shared libraries are separate files in the installation folder
(`_internal/PySide6/`), dynamically loaded, and can be replaced by the user with compatible versions. ModernMCA does
not modify Qt. Qt sources: <https://download.qt.io/official_releases/qt/>; PySide6 sources:
<https://code.qt.io/cgit/pyside/pyside-setup.git/>. The LGPL-3.0 text: <https://www.gnu.org/licenses/lgpl-3.0.html>.

## adjustText and bioframe (adapted code)

`src/modernmca/viz/adjust.py` adapts the label-placement algorithm of adjustText 1.4.0 (and the interval-overlap
routine that adjustText copied from bioframe, MIT, © Open2C). The adaptation gives the same label positions with less
computation. / `src/modernmca/viz/adjust.py` adapta o algoritmo de posicionamento de rótulos do adjustText 1.4.0 (e a
rotina de sobreposição de intervalos que o adjustText copiou do bioframe, MIT, © Open2C).

```
MIT License

Copyright (c) 2017 Ilya Flyamer

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
