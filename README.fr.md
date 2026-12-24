<p align="center">
  <img src="packaging/icons/modernmca_128.png" width="96" alt="Icône de ModernMCA">
</p>

<h1 align="center">ModernMCA</h1>

<p align="center">
  <b>L'analyse des correspondances multiples sur votre ordinateur : du tableur aux figures prêtes à publier, sans écrire de code.</b><br>
  Une application de bureau pour Windows et Linux, et une bibliothèque Python avec une interface scikit-learn.
</p>

<p align="center">
  <a href="https://github.com/lucastelso/ModernMCA/releases/latest"><img alt="Dernière version" src="https://img.shields.io/github/v/release/lucastelso/ModernMCA?label=t%C3%A9l%C3%A9charger&color=2ca02c"></a>
  <a href="https://github.com/lucastelso/ModernMCA/actions/workflows/ci.yml"><img alt="Tests" src="https://github.com/lucastelso/ModernMCA/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-1f77b4">
  <a href="LICENSE"><img alt="Licence AGPL-3.0" src="https://img.shields.io/badge/licence-AGPL--3.0-blue"></a>
  <img alt="Anglais, français et portugais" src="https://img.shields.io/badge/interface-English%20%7C%20Fran%C3%A7ais%20%7C%20Portugu%C3%AAs-ff7f0e">
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Français</b> · <a href="README.pt-BR.md">Português</a> · <a href="docs/guide.fr.md">Guide d'utilisation</a> · <a href="CHANGELOG.fr.md">Journal des modifications</a>
</p>

![Fenêtre principale de ModernMCA : le nuage des modalités, avec le choix du taux d'inertie dans la barre d'outils](docs/img/window_categories_fr.png)

---

## Ce qu'il fait

Ouvrez un tableau avec les individus en lignes et les variables qualitatives en colonnes, ou un tableau disjonctif
complet (0/1). ModernMCA réalise l'analyse, dessine les figures et remplit les tableaux pendant que vous ajustez les
réglages. Les changements sont recalculés en arrière-plan.

| | |
|---|---|
| **Entrées** | CSV, XLSX et ODS. Tableau de variables ou tableau disjonctif 0/1 (les colonnes 0/1 sont regroupées en variables automatiquement, et vous pouvez vérifier le regroupement). Traitement explicite des valeurs manquantes. **Recodage dans le projet** (regrouper, renommer, traiter comme manquant) et un guide pour les modalités rares (< 5 %), sans toucher au fichier de données. |
| **ACM** | Standard, **ACM spécifique** (modalités passives, Le Roux et Rouanet) et codage flou. Taux d'inertie **bruts**, de **Benzécri** ou de **Greenacre**, au choix dans la barre d'outils. |
| **Éléments supplémentaires** | Variables qualitatives et numériques, individus supplémentaires et un fichier de poids (par exemple clients × segments) projeté avec un test de permutation. |
| **Classification** | Classification ascendante hiérarchique de Ward sur les premiers axes, nombre de classes suggéré par le plus grand saut, consolidation facultative, caractérisation des classes par les valeurs-test, individus typiques et atypiques. Classification mixte (k-means + Ward) pour des dizaines de milliers d'individus. |
| **Tests** | χ² avec valeur p par permutation, V de Cramér, résidus ajustés, carte de chaleur de toutes les paires, classe × variable, test de circularité, Kruskal-Wallis et corrélations pour les variables numériques, robustesse (retirer chaque variable tour à tour). |
| **Une aide sur chaque nombre** | Un bouton **« ? »** à côté de chaque mesure, paramètre, test et colonne explique ce qu'il mesure, comment le lire, à quoi faire attention, et la référence. Quand il y a un résultat, il ajoute une ligne comme « V = 0,41 : association modérée (Cohen, 1988) ». |
| **Figures** | Nuages des modalités et des individus, contours des classes, une figure par classe, dendrogramme, sauts, valeurs propres et carte de chaleur des associations. **Individus par modalité** avec ellipses de concentration et de confiance, **trajectoires** des variables ordinales, **ellipses de bootstrap** des modalités et n'importe quel plan (1 × 3, 2 × 3…). Choisissez la forme, la couleur et l'étiquette de chaque modalité, choisissez quels **individus reçoivent une étiquette** (typiques, à la frontière, plus forte contribution, choisis à la main) et **déplacez les étiquettes** à la souris. Les figures apparaissent tout de suite ; la disposition des étiquettes est gardée en cache. |
| **Rapport** | Un **paragraphe de méthodes** construit à partir du projet, un brouillon de **lecture des axes et des classes**, des tableaux prêts à publier et un rapport HTML en un seul fichier. |
| **Tout exporter** | Un clic écrit les figures (PNG 300 dpi, SVG, PDF), tous les tableaux (CSV et un classeur XLSX), une carte HTML interactive, le rapport et le fichier du projet. |
| **Reproductible** | Toute l'analyse tient dans un petit fichier de projet `.acm.json`, que la ligne de commande peut refaire (`modernmca generate`). |

<table>
  <tr>
    <td width="50%"><img src="docs/img/window_clusters_fr.png" alt="Classification : individus avec les contours des classes et la caractérisation de chaque classe"></td>
    <td width="50%"><img src="docs/img/window_tests_fr.png" alt="Panneau Tests : khi-deux, valeur p par permutation, V de Cramér et carte de chaleur de toutes les paires"></td>
  </tr>
  <tr>
    <td align="center"><sub>Classification de Ward sur les premiers axes, avec la caractérisation de chaque classe</sub></td>
    <td align="center"><sub>Tests d'association avec des valeurs p par permutation</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/wizard_fr.png" alt="Assistant d'importation"></td>
    <td width="50%"><img src="docs/img/help_fr.png" alt="Fenêtre d'aide du V de Cramér"></td>
  </tr>
  <tr>
    <td align="center"><sub>L'assistant d'importation détecte le format et la colonne d'identifiants</sub></td>
    <td align="center"><sub>Chaque « ? » explique la mesure et lit votre résultat</sub></td>
  </tr>
</table>

## Téléchargement

Récupérez les fichiers dans la **[dernière version](https://github.com/lucastelso/ModernMCA/releases/latest)**.

| Système | Fichier | Installation |
|---|---|---|
| Windows 10/11 (64 bits) | `ModernMCA-…-windows-x64-setup.exe` | Lancez l'installateur. Il n'est pas encore signé, donc SmartScreen prévient la première fois : **Informations complémentaires → Exécuter quand même**. Un `.zip` portable est aussi disponible. |
| Ubuntu, Debian, Mint | `modernmca_…_amd64.deb` | `sudo apt install ./modernmca_…_amd64.deb` |
| Fedora, openSUSE, RHEL | `modernmca-…x86_64.rpm` | `sudo dnf install ./modernmca-…x86_64.rpm` |
| Tout Linux depuis 2022 | `ModernMCA-…-x86_64.AppImage` | `chmod +x ModernMCA-*.AppImage` puis lancez-le |

Après l'installation, ouvrez **Aide → Ouvrir l'exemple** pour charger une enquête fictive sur les pratiques culturelles
et essayer chaque panneau. L'interface suit la langue du système (anglais, français ou portugais) et son apparence ;
**Fichier → Préférences** change la langue et passe du clair au sombre (aussi dans **Affichage → Apparence**).

<details>
<summary><b>Installer depuis les sources (tout système avec Python 3.12+)</b></summary>

```bash
# avec uv (https://docs.astral.sh/uv/)
uv tool install git+https://github.com/lucastelso/ModernMCA
modernmca-gui                # l'application de bureau
modernmca --selftest         # vérifie l'installation

# ou avec pip, dans un environnement virtuel
pip install git+https://github.com/lucastelso/ModernMCA
```
</details>

## Galerie

Ces figures ont été faites avec l'exemple fictif fourni avec l'application (Aide → Ouvrir l'exemple). Aucun code n'a
été nécessaire : ce sont les fichiers écrits par **Tout exporter**.

<table>
  <tr>
    <td width="50%"><img src="docs/img/fig_categories_cloud_fr.png" alt="Nuage des modalités"></td>
    <td width="50%"><img src="docs/img/fig_individuals_cloud_fr.png" alt="Nuage des individus avec les classes"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/fig_dendrogram_fr.png" alt="Dendrogramme"></td>
    <td width="50%"><img src="docs/img/fig_associations_fr.png" alt="Carte de chaleur du V de Cramér"></td>
  </tr>
</table>

## Ligne de commande

```bash
modernmca generate projet.acm.json --output resultats/         # toutes les figures, tous les tableaux et la carte HTML
modernmca generate projet.acm.json --output resultats/ --correction benzecri --formats png,pdf
modernmca --language fr generate projet.acm.json --output resultats/ --no-tests
modernmca --selftest                                           # exécute une petite analyse de bout en bout
```

Sous Windows, le programme en ligne de commande est `modernmca-cli.exe`, dans le dossier d'installation.

## Bibliothèque Python

`ModernMCA` est un transformateur scikit-learn (`fit`, `transform`, `get_params`) et fonctionne donc dans les pipelines.

```python
from modernmca import ModernMCA
from modernmca.core import stattests
from modernmca.example import cultural_survey        # l'exemple fictif

df = cultural_survey(language="fr")
actives = ["Diplôme", "Revenu", "Musique", "Lecture", "Musées", "Vacances", "Sport", "Information"]

acm = ModernMCA(n_components=5, correction="greenacre").fit(df[actives])   # ou "benzecri", "none" (brut)
acm.eigenvalues_table()          # valeur propre, taux bruts, de Benzécri et de Greenacre (et cumulés)
acm.category_table(n=2)          # n, masse, distance au centre, coordonnées, contributions, cos², valeurs-test
acm.variable_eta2()              # rapport de corrélation de chaque variable avec chaque axe
acm.row_coordinates()            # coordonnées des individus

acm.project_supplementary_categorical(df[["Sexe", "Tranche d'âge"]])
classes = acm.hierarchical_clustering(n_clusters=4, consolidate=True)

r = stattests.association(df["Musique"], df["Diplôme"], n_perm=9999, seed=42)
r.summary()   # n, χ², ddl, p asymptotique, p par permutation, V de Cramér, % d'effectifs attendus < 5
```

ACM spécifique : `ModernMCA(passive_categories=["Revenu_faible", ...])`. Valeurs manquantes : `missing="passive"`,
`"category"`, `"drop"` ou `"raise"`.

Pour utiliser ModernMCA dans un autre programme (données en mémoire, messages propres, composants de l'interface), voir
[docs/technical/embedding.md](docs/technical/embedding.md) (en anglais).

## Méthodes

* **Le tableau disjonctif et la métrique du χ².** Le tableau qualitatif *X* (N individus × Q variables) devient le
  tableau disjonctif complet *Z* (N × J modalités). L'ACM est l'analyse des correspondances de *Z* : la décomposition
  en valeurs singulières des résidus standardisés *S = (P − rcᵀ) / √(rcᵀ)*, avec *P = Z / NQ*, donne les valeurs
  propres λ et les coordonnées des individus et des modalités, chaque modalité au barycentre des individus qui l'ont
  choisie (au facteur 1/√λ près).
* **Taux d'inertie.** Le tableau disjonctif crée des dimensions artificielles, si bien que les taux bruts (λ / Σλ)
  sous-estiment les premiers axes. **Benzécri** ne garde que les axes où λ > 1/Q et les réévalue en
  λ̃ = (Q/(Q−1))² (λ − 1/Q)² ; le taux vaut λ̃ / Σλ̃. **Greenacre** divise les mêmes λ̃ par l'inertie des blocs hors
  diagonale du tableau de Burt, (Q/(Q−1)) (Σλ² − (J−Q)/Q²). Coordonnées, contributions et classes sont les mêmes dans
  les trois cas : seul le pourcentage indiqué change.
* **ACM spécifique** (Le Roux et Rouanet, 2010) : les modalités passives (non-réponses, modalités rares ou peu
  informatives) sortent du calcul des axes mais gardent les masses du tableau complet. Les taux modifiés utilisent la
  moyenne des valeurs propres comme seuil.
* **Éléments supplémentaires** : modalités au barycentre de leurs individus, avec les valeurs-test (Lebart, Morineau
  et Piron, 1995) ; profils pondérés avec une valeur p par permutation ; nouveaux individus par la formule de
  transition.
* **Classification** : méthode de Ward (1963) sur les axes au-dessus du seuil, nombre de classes suggéré par le plus
  grand saut des hauteurs de fusion et consolidation facultative par réaffectation au centre le plus proche.
* **Tests** : χ² avec une valeur p de Monte-Carlo par permutation, (b + 1)/(n_perm + 1) (Good, 2005) ; V de Cramér
  (Cramér, 1946) lu avec les conventions de Cohen (1988) ; résidus standardisés ajustés (Agresti) ; Kruskal-Wallis
  (1952) ; corrélations de Pearson et de Spearman avec valeurs p par permutation ; le coefficient RV (Robert et
  Escoufier, 1976) pour la robustesse.

<details>
<summary><b>Références</b></summary>

* Benzécri, J.-P. (1979). Sur le calcul des taux d'inertie dans l'analyse d'un questionnaire. *Les Cahiers de l'Analyse des Données*, 4(3), 377–378.
* Le Roux, B., & Rouanet, H. (2010). *Multiple Correspondence Analysis*. Thousand Oaks : Sage.
* Greenacre, M. (2017). *Correspondence Analysis in Practice* (3e éd.). Boca Raton : Chapman & Hall/CRC.
* Lebart, L., Morineau, A., & Piron, M. (1995). *Statistique exploratoire multidimensionnelle*. Paris : Dunod.
* Ward Jr., J. H. (1963). Hierarchical grouping to optimize an objective function. *JASA*, 58(301), 236–244.
* Cramér, H. (1946). *Mathematical Methods of Statistics*. Princeton University Press.
* Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences* (2e éd.). Hillsdale : Erlbaum.
* Good, P. (2005). *Permutation, Parametric and Bootstrap Tests of Hypotheses* (3e éd.). New York : Springer.
* Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *JASA*, 47(260), 583–621.
* Robert, P., & Escoufier, Y. (1976). A unifying tool for linear multivariate statistical methods: the RV-coefficient. *Applied Statistics*, 25(3), 257–265.
* Agresti, A. (2019). *An Introduction to Categorical Data Analysis* (3e éd.). Hoboken : Wiley.
* Bussab, W. O., & Morettin, P. A. (2017). *Estatística básica* (9e éd.). São Paulo : Saraiva.
</details>

## Travaux de référence et fondement épistémologique

L'ACM n'est pas seulement un algorithme ; c'est la charpente mathématique de l'analyse géométrique des données (AGD),
étroitement liée à la théorie sociologique. Pour mesurer ce que l'ACM peut apporter, il est recommandé d'étudier les
applications suivantes :

* **Pierre Bourdieu :** Bourdieu a fait de l'ACM, outil purement statistique, un instrument théorique. Dans des œuvres majeures comme *La Distinction* (1979) et *Homo Academicus* (1984), il l'a utilisée pour construire empiriquement les notions d'« espace social » et de « champ ». Pour Bourdieu, les distances spatiales produites par l'ACM représentent des distances sociales : elles montrent comment les capitaux économique, culturel et social se distribuent et comment ils façonnent l'habitus et le style de vie.

* **Frédéric Lebaron :** figure marquante de l'analyse géométrique des données contemporaine, Lebaron a prolongé les traditions de Benzécri et de Bourdieu. Ses travaux appliquent rigoureusement l'ACM à des domaines comme la sociologie économique et montrent comment les croyances macroéconomiques et les structures institutionnelles de pouvoir (par exemple les banquiers centraux et les élites économiques) peuvent être cartographiées géométriquement, en reliant des structures algébriques solides à l'interprétation sociologique. **(Lebaron, F. (2001). Economists and the economic order: the field of economists and the field of power in France. *European Societies*, 3(1), 91–110. <https://doi.org/10.1080/14616690120046969>)**

* **Elisa Klüger :** montrant la portée de l'ACM dans l'analyse de l'État et des institutions, Klüger reconstruit la Banque nationale de développement économique et social du Brésil (BNDES) comme un espace social. Son travail cartographie les grandes inflexions de politique entre néolibéralisme (privatisations) et développementalisme dirigé par l'État (investissement public) au cours des années 1990 et 2000, à partir des trajectoires des présidents et des directeurs de la banque. En projetant géométriquement les propriétés sociales de ces agents (par l'ACM) et en les croisant avec l'analyse de réseaux, Klüger montre que les changements macro de politique économique s'enracinent dans l'évolution des profils et des clivages de l'élite bureaucratique. C'est un modèle de sociologie relationnelle appliquée aux institutions économiques. **(Klüger, E. (2018). Mapping the Inflections in the Policies of the Brazilian National Economic and Social Development Bank during the 1990s and 2000s within Social Spaces and Networks. *Historical Social Research*, 43(3), 274–302. <https://doi.org/10.12759/hsr.43.2018.3.274-302>)**

* **Rodrigo Cantu :** il étudie les clivages politiques et idéologiques au sein de l'élite patronale brésilienne pendant la montée de l'extrême droite à la fin des années 2010. En appliquant l'ACM à une base originale d'acteurs patronaux, l'étude cartographie l'opposition structurale entre soutiens et critiques du gouvernement. La projection géométrique montre que l'alignement politique est fortement médiatisé par le volume et la structure du capital : les soutiens sont surtout liés aux petites entreprises et à un capital culturel plus faible, tandis que le groupe plus hétérogène des critiques est inséré dans de grandes entreprises et dispose de plus de ressources culturelles. C'est un exemple clair de l'usage de l'ACM pour révéler les déterminants sociaux latents de la polarisation politique contemporaine. **(Cantu, R. (2024). Clivagens emergentes no mundo empresarial brasileiro: Apoiadores e críticos da extrema direita. *Tempo Social*, 36(3), 47–75. <https://doi.org/10.11606/0103-2070.ts.2024.226295>)**

## Développement

Les contributions sont les bienvenues : voir **[CONTRIBUTING.fr.md](CONTRIBUTING.fr.md)** (signaler un problème,
préparer l'environnement, les règles du code et les traductions) et la **[documentation technique](docs/technical/index.md)**,
en anglais (architecture, déroulement de l'analyse, fichier de projet, traductions, figures, interface, tests et
empaquetage).

```bash
uv sync                                  # environnement (Python 3.14 par défaut)
uv run pytest                            # tests (les tests de régression sur des données privées sont ignorés sans elles)
uv run modernmca-gui                     # l'application depuis les sources
QT_QPA_PLATFORM=offscreen uv run python scripts/screenshots.py docs/img     # refait les captures d'écran
uv run --group packaging pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm
packaging/linux/build.sh                 # AppImage, .deb et .rpm à partir de dist/modernmca
```

Pousser une étiquette `v*` construit les paquets Linux et Windows sur GitHub Actions, exécute `--selftest` sur chacun
(dont le `.deb` sur Ubuntu et Debian, le `.rpm` sur Fedora et l'AppImage sur Ubuntu 22.04) et publie la version. Les
textes de l'interface se trouvent dans `src/modernmca/i18n/` et ceux de l'aide dans `src/modernmca/help/`, toujours
dans toutes les langues.

## Licence

Copyright © 2026 Lucas ([github.com/lucastelso](https://github.com/lucastelso)).

ModernMCA est un logiciel libre sous la **GNU Affero General Public License, version 3 ou (à votre choix) toute
version ultérieure** (voir [LICENSE](LICENSE)). Vous pouvez l'utiliser, l'étudier, le modifier et le partager, y
compris commercialement, mais toute version que vous distribuez, ou que vous offrez à des utilisateurs à travers un
réseau, doit garder cette licence et être accompagnée de son code source complet : le programme et ses dérivés ne
peuvent pas devenir des logiciels fermés. La version 0.1.0 a été publiée sous licence MIT.

Les paquets incluent Qt, via PySide6, sous LGPL-3.0, et d'autres bibliothèques libres ; voir
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
