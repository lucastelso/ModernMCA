# Journal des modifications

Les changements notables de ModernMCA (in English: [CHANGELOG.md](CHANGELOG.md); em português:
[CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md)). Le format suit [Keep a Changelog](https://keepachangelog.com/) et le projet
utilise le [versionnage sémantique](https://semver.org/). Chaque version a une section dans chaque fichier ; les notes
des versions sur GitHub sont construites à partir d'eux.

## [0.5.1] - 2026-12-25

De meilleures figures et des analyses plus rapides avec des milliers d'individus. Les nombres sont les mêmes que dans la
0.5.0.

### Ajouté

- `docs/technical/embedding.md` (en anglais) : les fonctions qui dessinent les figures font maintenant partie de ce sur
  quoi un autre programme peut compter.
- `viz.labels.place(..., watch=...)` : un programme qui n'a plus besoin de la figure peut arrêter le placement de ses
  étiquettes.

### Modifié

- **Taille du texte des figures** : l'option s'applique maintenant aussi aux étiquettes des modalités, aux légendes et
  aux titres des axes, dont la taille était fixe. Avec la taille par défaut, les figures sont les mêmes.
- **Nuances de gris** : les étiquettes sont écrites en gris foncé, lisible sur les formes claires ; à partir du septième
  groupe ou cluster, les mêmes formes reviennent évidées, au lieu de répéter les premières.
- **Robustesse** : la comparaison des plans (RV) ne construit plus de tableaux d'individus par individus. Avec 5 000
  individus et 12 variables, les variantes prennent 12 s au lieu de 63 s, avec les mêmes valeurs.
- **Clusters et variables numériques** avec des milliers d'individus : la consolidation et le test par permutation des
  corrélations avec les axes sont environ 4 fois plus rapides, et tous les tests par permutation prennent moins de
  mémoire, avec les mêmes résultats.

## [0.5.0] - 2026-12-24

Pour les programmes construits sur ModernMCA. L'application et ses résultats sont les mêmes que dans la 0.4.0.

### Ajouté

- **Données en mémoire** : `analysis.Analysis(project, reading=..., weights=..., individuals=...)` accepte des tableaux
  pandas à la place des fichiers cités dans le projet, avec les mêmes résultats. `inputs.from_dataframe` prépare le
  tableau principal.
- **Messages et aide d'une autre application** : `i18n.register` et `help.register` ajoutent ses textes aux catalogues
  de ModernMCA, dans toutes les langues ; les boutons « ? » et les en-têtes des tableaux les trouvent.
- **`stattests.index_blocks`** est maintenant publique : les permutations avec graine des tests, utilisables par
  d'autres tests.
- `docs/technical/embedding.md` (en anglais) énumère ce sur quoi un autre programme peut
  compter. À partir de cette version, les changements de ces noms sont décrits ici.

### Modifié

- **Importation plus légère** : `import modernmca`, `modernmca.i18n`, `modernmca.help` et `modernmca.app.theme` ne
  chargent plus pandas, scipy et matplotlib ; `ModernMCA` est chargée à la première utilisation.

## [0.4.0] - 2026-12-23

Le français, un code en anglais ouvert aux contributions et une documentation technique.

### Ajouté

- **Français** : toute l'interface, l'aide « ? », les figures, le rapport et la ligne de commande, un exemple en
  français (*enquête culturelle*), le README, le guide d'utilisation et le journal des modifications. L'interface suit
  la langue du système (anglais, français ou portugais) ; **Fichier → Préférences** la change, et la langue des
  figures peut être choisie à part.
- **Guides de contribution** en anglais, en français et en portugais, et la **documentation technique**
  (`docs/technical/`, en anglais : architecture, déroulement de l'analyse, fichier de projet, traductions, figures et
  étiquettes, interface, tests, empaquetage).

### Modifié

- **Le code est maintenant en anglais** (modules, fonctions, paramètres, commentaires et messages pour les
  développeurs), pour que chacun puisse le lire et y contribuer. Cela change les noms de la bibliothèque Python : par
  exemple `modernmca.analise` devient `modernmca.analysis`, `core.testes` devient `core.stattests`, `orientar` devient
  `orient` et `hierarchical_clustering(n_classes=..., consolidar=...)` prend `n_clusters` et `consolidate`. Les noms
  portugais des traitements des valeurs manquantes et des corrections (`passiva`, `bruta`…) restent acceptés.
- **Les fichiers de projet utilisent le schéma 2**, avec des clés en anglais. Les projets enregistrés par les versions
  0.1 à 0.3 s'ouvrent comme avant et sont enregistrés dans le nouveau schéma (ils ne s'ouvrent plus ensuite dans la
  0.3.x).
- **Ligne de commande** : `modernmca generate projet.acm.json --output dossier/` avec `--formats`, `--no-tests`,
  `--no-html`, `--correction raw|benzecri|greenacre` et `--language`. Les anciennes graphies portugaises (`gerar`,
  `--saida`…) fonctionnent toujours.
- **Les fichiers exportés et les colonnes ont des noms anglais** : `figures/`, `tables/`, `tables.xlsx`, `methods.md`,
  `report.html`, `interactive_map.html`, et des colonnes comme `Ctr 1`, `v.test 1` et `variable_a` (l'interface et le
  rapport montrent toujours les en-têtes dans votre langue).
- Les préférences (langue, apparence, fichiers récents) sont conservées depuis la version précédente.

### Corrigé

- L'inertie interclasse du panneau Classification utilisait un point décimal dans toutes les langues.
- Dans la caractérisation des classes et dans classe × variables, le type de variable et la classe s'affichent dans la
  langue de l'interface.

## [0.3.1] - 2026-12-23

Apparence claire ou sombre.

### Ajouté

- **Apparence** : claire, sombre ou celle du système, dans **Affichage → Apparence** et **Fichier → Préférences**.
  Elle s'applique tout de suite, sans rouvrir la fenêtre ni recalculer l'analyse, et elle est retenue. Les figures
  gardent leur fond blanc, comme dans le fichier exporté.

### Corrigé

- Les textes et les mises en évidence à couleur fixe sont maintenant lisibles sur fond sombre, aussi quand le système
  lui-même est sombre : la ligne du résultat dans l'aide, les indications et les légendes, les valeurs bleues et rouges
  des tests, les modalités rares, les messages d'erreur, les bandes d'instructions, les icônes des marqueurs et les
  cases à cocher.
- OK dans les Préférences ne rouvre plus la fenêtre quand la langue n'a pas changé.

## [0.3.0] - 2026-12-23

Plus rapide, plus facile à utiliser, et avec de nouvelles fonctions d'analyse géométrique des données.

### Ajouté

- **Étiquettes des individus** dans les figures de la classification, dans le panneau Classification : automatique
  (jusqu'à 200), toutes, aucune, seulement la classe mise en avant, les individus typiques ou à la frontière de chaque
  classe, la plus forte contribution ou le plus fort cos² dans le plan, et ceux choisis à la main (liste avec recherche
  ou clic droit sur le point) ; texte de l'étiquette pris dans n'importe quelle colonne du fichier ; dendrogramme avec
  toutes les feuilles. Clic droit pour changer les étiquettes d'une seule figure.
- **Interface** : écran d'accueil avec les étapes et les fichiers récents ; bandes d'instructions dans les panneaux ;
  annuler et rétablir ; centre des avertissements, avec ce qu'il faut faire pour chacun ; tableaux triables avec
  recherche, copie (Ctrl+C), enregistrement et mises en évidence ; panneau Modalités avec recherche, effectifs et
  modification par lots ; infobulles sur les points et clic pour sélectionner la ligne du tableau ; barre de la figure
  avec Enregistrer la figure (300 dpi) et Copier ; bouton Annuler.
- **Préparation des données** dans le projet : regrouper, renommer et traiter des modalités comme manquantes sans
  toucher au fichier ; avertissement et dialogue pour les modalités rares (< 5 %).
- **Nouvelles figures** (Figures → Nouvelle figure…) : individus par modalité de n'importe quelle variable avec
  ellipses de concentration et de confiance, nuages dans d'autres plans, trajectoires des variables ordinales, ellipses
  de bootstrap des modalités ; titre et taille par figure ; individus supplémentaires dans le nuage des individus.
- **Rapport** : texte des méthodes construit à partir du projet, lecture assistée des axes et des classes, tableaux
  prêts à publier et un rapport HTML (aussi dans Tout exporter, avec `metodos.md`).
- **Classification mixte** (k-means + Ward) pour beaucoup d'individus : 20 000 individus en moins de 1 s et 0,2 Go
  (avant, 13 s et 3,3 Go). Automatique au-delà de 8 000 individus.

### Modifié

- **Performance** : le placement des étiquettes utilise son propre moteur, avec l'algorithme d'adjustText et les mêmes
  positions, jusqu'à 7 fois plus rapide ; la figure apparaît tout de suite et les étiquettes se placent ensuite ; les
  dispositions sont gardées en cache sur le disque ; seul ce qui dépend d'un changement est recalculé ; les tableaux
  sont calculés en arrière-plan. Sur l'exemple, la première figure apparaît en environ 1 s (avant, 7,5 s).
- Les résultats des tests restent dans le panneau tant que les données, les rôles et les classes ne changent pas.
- La carte interactive utilise la forme et la couleur choisies pour chaque modalité.

### Corrigé

- Le bouton « enregistrer » de la barre de la figure écrivait à la résolution de l'écran (~70 dpi) ; il écrit
  maintenant comme Tout exporter (300 dpi).

## [0.2.0] - 2026-12-21

Des tests plus rapides, une application plus légère, une licence copyleft et une nouvelle adresse :
<https://github.com/lucastelso/ModernMCA>.

### Modifié

- **Licence : GNU AGPL v3 ou ultérieure** (elle était MIT). ModernMCA reste un logiciel libre, et toute version
  distribuée, ou offerte à des utilisateurs à travers un réseau, doit garder cette licence et être accompagnée de son
  code source complet. La version 0.1.0 reste sous licence MIT. La fenêtre À propos montre la licence et un lien vers
  le code source.
- **Dépôt renommé** en `lucastelso/ModernMCA` (l'ancienne adresse redirige).
- **Python 3.12 ou plus récent** (les paquets embarquent Python 3.14) ; NumPy ≥ 2.0 et pandas ≥ 2.2.2. Testé avec
  Python 3.12, 3.14 et 3.15, et avec les plus anciennes versions prises en charge des dépendances.
- Déplacer une étiquette ne déplace plus les autres : la disposition automatique est calculée pour toutes les
  étiquettes, et une étiquette déplacée reste exactement où elle a été posée, aussi dans les figures exportées.

### Performance

- **Tests de permutation environ 20 fois plus rapides** (24,6 s → 1,1 s pour les 55 paires de l'exemple fictif, avec
  10 000 permutations) : le χ² de tous les tableaux permutés est calculé d'un coup, avec les mêmes opérations en
  virgule flottante que SciPy, et les permutations sont partagées par toutes les paires. Les valeurs p sont identiques
  à celles de la version 0.1.0.
- Redessiner une figure après avoir déplacé une étiquette ou changé une couleur est instantané (environ 6 s → 0,15 s) :
  la disposition des étiquettes est gardée en cache.
- La fenêtre s'ouvre en deux fois moins de temps : SciPy et adjustText sont chargés en arrière-plan, au premier calcul.

### Paquets

- **Téléchargements environ 30 % plus légers** (installateur Windows 101 → 71 Mo, `.deb` et `.rpm` environ 150 →
  102 Mo, AppImage 134 → 109 Mo) : les bibliothèques GTK, les modules Qt que l'application n'utilise pas, les
  traductions de Qt dans d'autres langues et la partie Python de Plotly sont laissés de côté ; `.deb` et `.rpm`
  utilisent la compression xz.
- L'interface est aussi testée dans un affichage X11 virtuel, sur des installations neuves d'Ubuntu, de Debian et de
  Fedora.

### Corrigé

- Les paquets Linux embarquent maintenant toutes les bibliothèques X11 (xcb) dont Qt a besoin : en 0.1.0 l'interface
  ne s'ouvrait pas sur les systèmes sans `libxcb-icccm4`, `libxcb-keysyms1` ou `libxcb-shape0`.

## [0.1.0] - 2026-12-21

Première version de l'application de bureau.

### Ajouté

- **Application de bureau** (PySide6) en anglais et en portugais, suivant la langue du système, avec :
  - un assistant d'importation pour CSV, XLSX et ODS, en tableau de variables ou en tableau disjonctif 0/1, avec
    regroupement automatique des colonnes 0/1 ;
  - des panneaux pour les variables (rôle, nom, groupe de légende, valeurs manquantes), les modalités (étiquette,
    passive, forme, couleur, taille, mode de l'étiquette), l'analyse, la classification, les éléments supplémentaires
    et les tests ;
  - un **choix du taux d'inertie dans la barre d'outils : brut, Benzécri ou Greenacre** ;
  - un bouton « ? » sur chaque mesure, paramètre, test et colonne de tableau, avec une lecture du résultat en cours,
    et un guide des mesures avec recherche ;
  - des étiquettes déplaçables enregistrées dans le projet, le recalcul en arrière-plan, et **Tout exporter** (figures
    en PNG 300 dpi, SVG et PDF, tableaux CSV et XLSX, carte HTML interactive, fichier du projet) ;
  - **Aide → Ouvrir l'exemple** : une enquête fictive sur les pratiques culturelles.
- **Noyau statistique** (`modernmca.core`) : ACM standard, spécifique (modalités passives) et floue ; modalités
  supplémentaires, profils pondérés avec tests de permutation, et individus supplémentaires ; classification de Ward
  avec consolidation, k suggéré par le plus grand saut, et caractérisation des classes par les valeurs-test ; χ² avec
  valeurs p par permutation, V de Cramér, résidus ajustés, Kruskal-Wallis, corrélations, test de circularité et
  robustesse (RV, Procruste, concordance des classes).
- **Fichier de projet** `.acm.json` et la ligne de commande : `modernmca gerar` (avec
  `--correcao bruta|benzecri|greenacre`) et `modernmca --selftest`.
- **Paquets** : installateur Windows et zip portable, `.deb`, `.rpm` et AppImage, construits et testés sur GitHub
  Actions.

### Corrigé (par rapport aux scripts de 2026 gardés dans `legado/`)

- `fit` n'écrase plus `n_components`, si bien que `get_params` et `clone` fonctionnent.
- Les taux d'inertie sont calculés pour chaque axe (plans 3 × 4 et au-delà), et le seuil 1/Q est la même inégalité
  stricte partout.
- Les modalités vides et les variables constantes sont retirées avec un avertissement au lieu de fausser Q et les taux
  corrigés ; les valeurs manquantes suivent un traitement explicite.
- La boucle de consolidation de la classification a une limite d'itérations ; les modalités inconnues dans `transform`
  sont ignorées avec un avertissement.
- Les tests de permutation sont vectorisés et donnent les mêmes valeurs p que les boucles d'origine, avec la même
  graine.
- La légende du nuage des modalités montre des marqueurs opaques.
