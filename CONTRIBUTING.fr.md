# Contribuer à ModernMCA

[English](CONTRIBUTING.md) · [Português](CONTRIBUTING.pt-BR.md)

Merci de votre intérêt pour ModernMCA. Signalements de problèmes, idées, traductions, documentation et code sont tous
les bienvenus.

## Signaler un problème ou proposer une idée

Ouvrez une [issue](https://github.com/lucastelso/ModernMCA/issues). Pour un bogue, indiquez :

* la version (Aide › À propos, ou `modernmca --version`) et votre système ;
* ce que vous avez fait, ce que vous attendiez et ce qui s'est passé (une capture d'écran aide) ;
* si possible, un petit fichier de données et le projet (`.acm.json`) qui reproduisent le bogue. **Ne partagez pas de
  données confidentielles** : quelques lignes inventées reproduisent en général le problème tout aussi bien.

Les questions sur la lecture d'une mesure sont aussi les bienvenues ; les boutons « ? » et le
[guide d'utilisation](docs/guide.fr.md) y répondent peut-être déjà.

## Préparer l'environnement

Il vous faut [uv](https://docs.astral.sh/uv/) et Git. uv installe lui-même la bonne version de Python.

```bash
git clone https://github.com/lucastelso/ModernMCA.git
cd ModernMCA
uv sync                       # crée le .venv avec toutes les dépendances
uv run modernmca-gui          # le programme depuis les sources
uv run pytest                 # les tests
```

Les tests de référence (« golden ») comparent les résultats à ceux d'un mémoire dont les données sont privées ; sans
`tests/private_data/` ils sont ignorés, ce qui est normal. Tout le reste doit passer.

Avant de modifier le code, lisez la [documentation technique](docs/technical/index.md) (en anglais), au moins
l'[architecture](docs/technical/architecture.md).

## Proposer une modification

1. Faites un fork du dépôt et créez une branche à partir de `main` (`fix-…`, `feature-…`).
2. Gardez la modification ciblée : une pull request par sujet.
3. Ajoutez ou mettez à jour des tests : la correction d'un bogue vient avec un test qui échoue sans elle.
4. Lancez `uv run pytest` (les tests de l'interface tournent sans écran avec `QT_QPA_PLATFORM=offscreen`).
5. Ouvrez une pull request qui explique ce qui change et pourquoi. Des captures d'écran aident pour l'interface.

### Règles du code

* **Anglais** pour le code, les commentaires, les docstrings, les messages de commit et la documentation technique.
* **Tout texte visible passe par le catalogue de traduction** (`modernmca.i18n.tr`) et existe dans toutes les langues
  (`i18n/en.py`, `fr.py`, `pt_BR.py`). Si vous n'écrivez pas une des langues, mettez-y aussi le texte en anglais et
  signalez-le dans la pull request : quelqu'un le traduira. `tests/test_i18n.py` liste les clés manquantes.
* Toute nouvelle mesure, paramètre, test ou colonne de tableau demande une **entrée du « ? »** dans `modernmca/help/`
  dans toutes les langues (`tests/test_help.py` vérifie).
* Formatez les nombres affichés avec `i18n.localize_number` ; prenez les couleurs de `app.theme.color` et
  `app.theme.secondary_text`, jamais de valeurs fixes.
* Le noyau statistique (`modernmca/core/`) n'utilise ni Qt ni matplotlib. Les figures utilisent matplotlib sans pyplot.
* Ne modifiez pas les algorithmes listés comme invariants de régression dans `CLAUDE.md` (permutations, classification
  de Ward, χ² et V de Cramér) sans en discuter d'abord : ils reproduisent des résultats publiés.
* Dans les tests de l'interface, aucun chemin ne doit ouvrir de dialogue modal, et les fenêtres de test utilisent
  `confirm_on_close = False`.
* Ne publiez jamais de données ou de résultats de recherches réelles.

## Traductions

L'interface, l'aide et la documentation existent en anglais, en français et en portugais du Brésil. Pour améliorer une
traduction, modifiez le catalogue (`src/modernmca/i18n/<langue>.py`), les textes de l'aide
(`src/modernmca/help/<langue>.py`) ou les documents (`README.<langue>.md`, `docs/guide.<langue>.md`). Gardez les clés et
les `{champs}` de chaque message. En français, écrivez une espace ordinaire avant « : ; ? ! % » : le programme la
remplace par l'espace insécable. Pour ajouter une langue, suivez
[Adding a language](docs/technical/i18n-and-help.md#adding-a-language).

## Licence

ModernMCA est un logiciel libre sous la GNU Affero General Public License, version 3 ou ultérieure. En contribuant, vous
acceptez que votre contribution soit distribuée sous la même licence.

## Conduite

Soyez respectueux et constructif. Présumez la bonne foi, critiquez les idées plutôt que les personnes et restez dans le
sujet. Aucune forme de harcèlement n'est tolérée.
