# Project file (`.acm.json`)

A project file keeps everything needed to redo an analysis and its figures: where the data are and how to read them,
the roles of the variables, the settings of each category, the parameters of each stage and the manual label offsets.
It is plain JSON (UTF-8), written by `Project.save` and read by `Project.load`.

## Schema 2 (0.4.0 on)

`project.default()` is the reference: a new key needs a default there. The top-level sections:

| Key | Content |
|---|---|
| `schema` | `2` (`project.SCHEMA`). A newer schema raises `MCAError("error.project_schema")`. |
| `data` | `path` (relative to the project file, always with `/`), `sha256`, `format` (`auto`, `variables`, `disjunctive`), `id_column`, `separator`, `position` (`auto`, `first`, `last`, `validate`), `sheet`, `grouping` |
| `variables` | `{variable: {"role": active\|supplementary\|numeric\|ignored, "name", "group", "missing"}}` |
| `recoding` | `{variable: {original value: new value}}` (empty new value = missing) |
| `categories` | `{category: {"label", "passive", "marker", "color", "size", "label_mode": auto\|show\|hide}}` |
| `analysis` | `correction` (`none`, `benzecri`, `greenacre`), `n_axes`, `plane`, `orientation` (`{axis: [category, ±1]}`), `flip`, `label_criterion`, `criterion_value`, `below_criterion` (`fade`, `hide`) |
| `clustering` | `active`, `n_axes`, `consolidate`, `k`, `renumber`, `names`, `contours`, `method` (`auto`, `ward`, `mixed`) |
| `supplementary` | `weighted` (`path`, `sha256`, `labels`, `label_prefix`, `legend`), `individuals` (`path`, `sha256`), `n_perm`, `seed` |
| `tests` | `active`, `n_perm`, `seed`, `pairs`, `cluster`, `circularity`, `robustness`, `redundancy_threshold` |
| `figures` | `preset`, `font`, `font_size`, `language`, `legend_title`, `supplementary_legend`, `adjust_labels`, `common_limits`, `list`, `individuals` (label settings of the figures of individuals), `options` (`{figure id: options}`), `extras` (added figure specs), `hidden` (figure ids), `orders` (`{variable: categories in scale order}`), `bootstrap` |
| `offsets` | `{figure id: {label id: [dx, dy]}}`, in data units from the point |

Dictionaries whose keys are user content (variable and category names, figure ids, label ids) are never merged key by
key with the defaults (`project._merge`); settings dictionaries are.

Data paths are stored relative to the project file, so a project and its data can be moved together. The SHA-256 of
each data file is stored, and `Project.check_files` warns (`warning.project_file_changed`) when a file changed since
the project was saved.

## Schema 1 and its migration

Versions 0.1.0 to 0.3.x wrote schema 1, with Portuguese keys and values (`esquema`, `dados`, `variaveis`, `papel:
ativa`…). `project.is_v1` recognizes them and `project.migrate_v1` translates them when the file is opened; saving
writes schema 2. The migration is explicit, in three tables:

* `V1_KEYS`: old key → new key, for every settings key;
* `V1_VALUES`: per new key, old value → new value (roles, formats, label modes, criteria, presets, figure kinds…);
* `V1_FIGURE_IDS`: old default figure ids → new ones (`destaque_classe_<n>` → `cluster_highlight_<n>`).

User content is copied verbatim (`_V1_VERBATIM`: names, labels, paths, colours, chosen categories), and only label
ids with an internal prefix change (`novo:` → `new:`). Two files keep the migration tested: `tests/data/project_v1.acm.json`
(synthetic, every section filled in) and the private golden project, a schema 1 file that must still reproduce the
published results.

## Changing the schema

* A **new key** only needs a default in `project.default()`; old files get it when loaded.
* A **renamed or restructured key** needs a new schema number, a migration function for the previous schema and a
  test fixture written by the previous version. Keep the migration explicit (tables, not string manipulation).
* Never translate user content in a migration.
