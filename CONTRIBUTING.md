# Contributing to ModernMCA

[Français](CONTRIBUTING.fr.md) · [Português](CONTRIBUTING.pt-BR.md)

Thank you for your interest in ModernMCA. Bug reports, ideas, translations, documentation and code are all welcome.

## Reporting a problem or suggesting an idea

Open an [issue](https://github.com/lucastelso/ModernMCA/issues). For a bug, include:

* the version (Help › About, or `modernmca --version`) and your system;
* what you did, what you expected and what happened (a screenshot helps);
* if you can, a small data file and project (`.acm.json`) that reproduce it. **Do not share confidential data**: a
  few made-up rows usually reproduce the problem as well.

Questions about how to read a measure are welcome too; the "?" buttons and the [user guide](docs/guide.md) may already
answer them.

## Setting up

You need [uv](https://docs.astral.sh/uv/) and Git. uv installs the right Python by itself.

```bash
git clone https://github.com/lucastelso/ModernMCA.git
cd ModernMCA
uv sync                       # creates .venv with every dependency
uv run modernmca-gui          # the app from the source tree
uv run pytest                 # the tests
```

The golden tests compare the results with those of a thesis whose data are private; without `tests/private_data/`
they are skipped, which is expected. Everything else must pass.

Before changing code, read the [technical documentation](docs/technical/index.md), at least the
[architecture](docs/technical/architecture.md).

## Making a change

1. Fork the repository and create a branch from `main` (`fix-…`, `feature-…`).
2. Keep the change focused; one pull request per topic.
3. Add or update tests: a bug fix comes with a test that fails without it.
4. Run `uv run pytest` (GUI tests run offscreen with `QT_QPA_PLATFORM=offscreen`).
5. Open a pull request explaining what changes and why. Screenshots help for GUI changes.

### Rules of the code

* **English** for code, comments, docstrings, commit messages and technical documentation.
* **Every visible text goes through the translation catalog** (`modernmca.i18n.tr`) and exists in every language
  (`i18n/en.py`, `fr.py`, `pt_BR.py`). If you cannot write a language, add the English text there too and say so in the
  pull request: someone will translate it. `tests/test_i18n.py` lists any missing key.
* Every new measure, parameter, test or table column needs a **"?" entry** in `modernmca/help/` in every language
  (`tests/test_help.py` checks).
* Format numbers for display with `i18n.localize_number`; take colours from `app.theme.color` and
  `app.theme.secondary_text`, never fixed values.
* The statistical core (`modernmca/core/`) does not use Qt or matplotlib. Figures use matplotlib without pyplot.
* Do not change the algorithms listed as regression invariants in `CLAUDE.md` (permutations, Ward clustering, χ² and
  Cramér's V) unless the change is discussed first: they reproduce published results.
* In GUI tests, no code path may open a modal dialog, and test windows set `confirm_on_close = False`.
* Never commit real research data or results.

## Translations

The interface, the help and the documentation exist in English, French and Brazilian Portuguese. To improve a
translation, edit the catalog (`src/modernmca/i18n/<language>.py`), the help texts (`src/modernmca/help/<language>.py`)
or the documents (`README.<language>.md`, `docs/guide.<language>.md`). Keep the keys and the `{fields}` of each message
unchanged. To add a new language, follow [Adding a language](docs/technical/i18n-and-help.md#adding-a-language).

## License

ModernMCA is free software under the GNU Affero General Public License, version 3 or later. By contributing, you
agree that your contribution is distributed under the same license.

## Conduct

Be respectful and constructive. Assume good faith, criticize ideas rather than people, and keep the discussion on the
topic. Harassment of any kind is not tolerated.
