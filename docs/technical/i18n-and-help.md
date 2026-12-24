# Translations and help

ModernMCA speaks English, French and Brazilian Portuguese. Every text the user sees comes from a catalog; the code
only handles keys and stable identifiers.

## Catalogs

`modernmca/i18n/` holds one module per language (`en.py`, `fr.py`, `pt_BR.py`), each with a `TEXTS` dictionary, and
`__init__.py` with the registry:

```python
LANGUAGE_INFO = {
    "en": {"name": "English", "catalog": en.TEXTS, "decimal_comma": False},
    "fr": {"name": "Français", "catalog": fr.TEXTS, "decimal_comma": True},
    "pt_BR": {"name": "Português", "catalog": pt_BR.TEXTS, "decimal_comma": True},
}
```

* `tr(key, **values)` formats a message in the current language; `tr_in(language, key, **values)` in a given one (the
  figure language can differ from the GUI's). Lists become `a, b, c`. A missing key falls back to English, then to the
  key itself.
* `set_language(code)`, `current_language()`, `system_language()` (environment variables, then the locale) and
  `language_of(code)`, which maps any locale string to a supported code (`pt*` → `pt_BR`, `fr*` → `fr`, else `en`).
* `localize_number(text, language)` turns `"3.14"` into `"3,14"` in the languages with a decimal comma;
  `decimal_comma(language)` tells which ones. Never compare the language with a code to decide this.
* `NATIVE_NAMES` feeds the language menus (Preferences, figure language).

Key prefixes:

| Prefix | Used for |
|---|---|
| `warning.*`, `error.*` | codes of `MCAWarning` and `MCAError` (core warnings and errors) |
| `action.warning.*` | "what to do" text of each warning, shown in the warnings centre |
| `fig.*` | texts inside figures (axis titles, legends) |
| `col.*` | table headers: `col.<column>` or `col.<base>#` for numbered columns (`col.Ctr#` → "Ctr {n}") |
| `ui.*` | the GUI |
| `report.*` | the methods text, the assisted reading and the HTML report |
| `help.result.*`, `help.tooltip` | the "In your result" line and the short tooltip of the "?" texts |
| `cli.*` | the command line |

French texts are written with an ordinary space before `: ; ? ! %` and inside `« »`; `i18n.fr.typography` turns it
into the no-break spaces of French typography when the module is imported, so the source stays readable.

### Warnings and errors

The core raises `MCAError(code, **context)` and issues `MCAWarning(code, **context)` (`core/messages.py`); the code is
a catalog key and the message is built **when it is read**, in the language current at that moment. That is why a
warning recorded during an analysis shows in the new language after the user switches. Use `warn(code, dest,
**context)` to issue a warning and keep it in a list at the same time.

## The "?" help

`modernmca/help/` holds one module per language with a `HELP` dictionary. Each entry is built with
`_e(title, measures, reading, caveats, ref)`:

* `title` and `measures` are required; `reading` (how to read it), `caveats` and `ref` (a bibliographic reference)
  may be empty, but `ref` must be present or absent in every language alike;
* the references are shared constants (`R_GREEN`, `R_LRR`…) defined in `help/pt_BR.py`.

`help.column_key(column)` maps a table column to its entry (`"Ctr 2"` → `"contribution"`, `"p_permutation_1"` →
`"p_permutation_axis"`); columns whose name is not the key are listed in `help._ALIASES`. `help.result_reading(key,
value, language, **context)` words the "In your result" line with the conventional reading of a value (Cramér's V by
Cohen's thresholds, p-values at 0.05/0.10, test values at |2|, cos², residuals…). `help.tooltip` gives the title and
the first sentence.

The help texts are original and general: do not copy sentences or examples from any thesis or book.

## What the tests enforce

* every catalog has the same keys as `en`, and each message has the same `{fields}` (`tests/test_i18n.py`);
* every `warning.*`/`error.*` code and every literal key passed to `tr`/`tr_in` in the source exists;
* every help catalog has the same entries, with the same structure, and every column of every result table, every
  `HelpButton`, `with_help` and panel column has an entry in every language (`tests/test_help.py`);
* every result column has a translated header in every language.

## Adding a language

1. Copy `i18n/en.py` to `i18n/<code>.py` and translate every value (keep the keys and the `{fields}`). If the
   language has typographic rules like French, add a `typography` function as `fr.py` does.
2. Register it in `LANGUAGE_INFO` (native name and decimal comma) and extend `language_of` to recognize its locale
   codes.
3. Copy `help/en.py` to `help/<code>.py`, translate it and add it to `help.CATALOGS`.
4. Add the example: a new entry in each variable of `example._CULTURAL_VARIABLES` and in `_CULTURAL_EXTRA` (names,
   categories in scale order, legend groups, cluster names, file name), then run
   `uv run python -c "from modernmca.example import write_examples; write_examples('src/modernmca/examples')"`.
   The other languages' files must not change.
5. Packaging: add `_<code>.qm` to `QT_TRANSLATIONS` in `packaging/pyinstaller/modernmca.spec` (Qt's own buttons and
   dialogs), the language to `[Languages]` in `packaging/windows/modernmca.iss` and `Name[<code>]`/`Comment[<code>]`
   to `packaging/linux/modernmca.desktop`.
6. Documentation: `README.<code>.md`, `docs/guide.<code>.md`, `CHANGELOG.<code>.md` (every version) and
   `packaging/release_notes.<code>.md`; add the language to `packaging/release_notes.py` and to the language bars of the
   other READMEs; run `scripts/screenshots.py` with the new suffix.
7. Run `uv run pytest`: the tests above list anything missing.
