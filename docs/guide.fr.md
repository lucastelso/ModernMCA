# Guide d'utilisation de ModernMCA

[English](guide.md) · [Português](guide.pt-BR.md) · [Retour au README](../README.fr.md)

Ce guide parcourt l'application de haut en bas : ouvrir les données, les six panneaux de gauche, les figures et les
tableaux de droite, enregistrer et exporter. Les captures utilisent l'enquête fictive sur les pratiques culturelles
fournie avec l'application (**Aide → Ouvrir l'exemple**).

![Écran d'accueil](img/start_fr.png)

Tant qu'aucune donnée n'est ouverte, l'**écran d'accueil** montre les quatre étapes du travail, des boutons pour ouvrir
des données, un projet ou l'exemple, et les fichiers récents (aussi dans **Fichier → Ouvrir un fichier récent**).

![Fenêtre principale](img/window_categories_fr.png)

La fenêtre a quatre parties :

1. la **barre d'outils** : ouvrir des données, ouvrir un projet, enregistrer, tout exporter, et le **taux d'inertie**
   (Brute | Benzécri | Greenacre) ;
2. les **panneaux** à gauche : Variables, Modalités, Analyse, Classification, Supplémentaires et Tests. En haut de
   chacun, une bande dit ce qu'il fait et ce qu'il faut y faire (le « × » la masque ; **Affichage → Instructions dans
   les panneaux** la fait revenir) ;
3. les **figures** à droite, un onglet par figure ;
4. les **tableaux** sous les figures, un onglet par tableau, avec recherche, copie et enregistrement.

Chaque changement dans un panneau est recalculé environ 300 ms plus tard, en arrière-plan, et seul ce qui en dépend
est refait : changer une couleur ou une étiquette ne refait pas l'ACM. **Édition → Annuler** (Ctrl+Z) et **Rétablir**
(Ctrl+Maj+Z) parcourent les changements du projet. La barre d'état montre la progression, le bouton **Annuler** des
tâches longues et le bouton **⚠ avertissements**, qui ouvre le centre des avertissements : chaque avertissement de
l'analyse avec ce qu'il signifie et ce qu'il faut faire.

Raccourcis : Alt+1 à Alt+6 changent de panneau, Ctrl+PgSuiv et Ctrl+PgPréc changent de figure et F5 recalcule.

## 1. Ouvrir les données

Utilisez **Fichier → Ouvrir des données…**, la barre d'outils, ou faites glisser un fichier sur la fenêtre. CSV
(n'importe quel séparateur, UTF-8 ou Latin-1), XLSX et ODS sont acceptés. Deux formes conviennent :

* **tableau de variables** : une ligne par individu et une colonne par variable qualitative, avec les modalités comme
  valeurs (`secondaire`, `supérieur`, …) ;
* **tableau disjonctif complet (0/1)** : une colonne par modalité, comme `Diplôme_supérieur` ou `Diplôme=supérieur`.
  Les colonnes sont regroupées en variables par un séparateur (`_`, `=`, `:`), à sa première ou à sa dernière
  occurrence. En mode automatique, le regroupement retenu est celui où chaque bloc a une somme égale à 1 sur chaque
  ligne.

![Assistant d'importation](img/wizard_fr.png)

L'**assistant d'importation** montre le format détecté, la colonne d'identifiants (une colonne avec une valeur
distincte par ligne) et un aperçu. Pour un tableau 0/1, vous pouvez renommer la variable ou la modalité de chaque
colonne avant de confirmer.

À l'ouverture des données, chaque colonne reçoit un rôle suggéré : **active** pour les colonnes qualitatives,
**numérique supplémentaire** pour les colonnes numériques à nombreuses valeurs, **ignorée** pour les identifiants.
Vérifiez-les dans le panneau Variables.

## 2. Les panneaux

### Variables

| Colonne | Ce qu'elle fait |
|---|---|
| Rôle | active (construit les axes), supplémentaire (projetée ensuite), numérique supplémentaire (Kruskal-Wallis et corrélations) ou ignorée |
| Nom | nom affiché dans les figures et les tableaux |
| Groupe de légende | les variables d'un même groupe partagent un marqueur et une couleur dans le nuage des modalités |
| Valeurs manquantes | demander (erreur), modalité passive (ACM spécifique), modalité « ND » ou exclure la ligne |

Une variable constante et une modalité vide sont laissées de côté avec un avertissement : elles gonfleraient Q et
fausseraient les taux.

Faites un clic droit sur une variable et choisissez **Recoder les modalités…** pour ouvrir le recodage (voir plus bas).

### Modalités

Une ligne par modalité : **étiquette** (telle qu'elle apparaît dans les figures), **passive** (exclue des axes : ACM
spécifique), **forme**, **couleur**, **taille**, **étiquette dans la figure** (automatique, toujours afficher, toujours
masquer) et l'effectif (**n** et **%**). Les modalités avec moins de 5 % des individus montrent leur % en rouge : elles
pèsent fortement sur les axes.

* La **recherche** en haut filtre les modalités par nom ou par étiquette.
* Sélectionnez plusieurs lignes et faites un **clic droit** pour changer d'un coup la forme, la couleur, l'étiquette
  dans la figure ou le statut passif, ou pour revenir au défaut.
* **Regrouper les sélectionnées…** (clic droit, avec des modalités d'une même variable) réunit les modalités en une
  seule.
* **Modalités rares…** liste les modalités actives sous 5 % et propose les deux solutions habituelles : les rendre
  passives ou les regrouper avec une autre modalité de la même variable.

**Recodage.** Le recodage d'une variable montre les valeurs d'origine avec leurs effectifs et la **nouvelle valeur** de
chacune. Les valeurs qui ont la même nouvelle valeur deviennent une seule modalité ; une nouvelle valeur vide devient
manquante (et le traitement des valeurs manquantes de la variable passe à « modalité passive » s'il était
« demander »). Le fichier de données ne change pas : le recodage est enregistré dans le projet et peut être annulé à
tout moment.

### Analyse

* **Taux d'inertie** : brut, Benzécri ou Greenacre (aussi dans la barre d'outils). Il change le pourcentage dans les
  titres des axes, dans le graphique des valeurs propres et dans la variance expliquée. Les coordonnées et les classes
  ne changent pas. Greenacre est le choix habituel ; le tableau des valeurs propres montre toujours les trois. En ACM
  spécifique, l'inertie ajustée de Greenacre n'existe pas, et le taux modifié est utilisé, avec un avertissement.
* **Plan** : les deux axes affichés (1 × 2, 3 × 4, …), avec **inverser** pour chaque axe.
* **Orientation** : fixe le signe d'un axe par le côté d'une modalité de référence. Le signe d'un axe est arbitraire ;
  cela garde des figures stables quand les données changent.
* **Critère des étiquettes** : quelles modalités reçoivent une étiquette et une couleur pleine, par exemple une
  contribution supérieure à la moyenne (100/K) sur l'un des axes du plan. Les autres sont estompées ou masquées.
* **Style, police, taille de la police, langue des figures** et **ajuster les étiquettes** (écartement automatique des
  étiquettes qui se chevauchent).

### Classification

Classification ascendante hiérarchique de Ward sur les coordonnées des premiers axes (par défaut, les axes dont λ
dépasse le seuil 1/Q). Le panneau montre le **k suggéré par le plus grand saut** des hauteurs de fusion et l'inertie
interclasse. La **méthode** peut être Ward avec tous les individus ou la classification mixte (k-means en 300 groupes
et Ward sur les groupes), qui donne des classes très proches en une fraction du temps et de la mémoire quand il y a
beaucoup d'individus ; en automatique, la classification mixte entre en jeu au-delà de 8 000 individus. Vous choisissez
le nombre de classes, s'il faut **consolider** (réaffecter chaque individu au centre le plus proche), et le numéro
d'affichage et le **nom** de chaque classe. Les tableaux montrent les membres, les fusions, la caractérisation de chaque
classe par les valeurs-test et les individus typiques et atypiques.

Le cadre **Figures des individus** règle les étiquettes des individus dans le nuage des individus, les figures de focus
et le dendrogramme :

* **Étiquettes des individus** : automatique (tout le monde jusqu'à 200 individus), tous, aucun, seulement la classe
  mise en avant (dans les figures de focus), les plus typiques de chaque classe, ceux de la frontière de chaque classe,
  la plus forte contribution ou le plus fort cos² dans le plan, ou seulement ceux choisis à la main. **Combien** fixe
  N pour les critères.
* **Texte de l'étiquette** : l'identifiant ou n'importe quelle colonne du fichier. Une colonne avec une valeur par
  ligne (un nom, par exemple) est marquée *ignorée* à l'ouverture des données : elle reste hors de l'analyse mais peut
  servir de texte d'étiquette.
* **Choisir des individus…** ouvre une liste avec recherche pour forcer chaque étiquette (toujours afficher ou toujours
  masquer). Vous pouvez aussi faire un clic droit sur un point de la figure. Les étiquettes forcées valent dans tous les
  modes.
* **Taille de l'étiquette**, **étiqueter les autres classes dans les figures de focus** et **feuilles du dendrogramme**
  (jusqu'à 60, les dernières fusions, ou toutes, chacune avec son étiquette).
* Un clic droit sur le fond d'une figure des individus ne change que ses étiquettes (**Étiquettes des individus dans
  cette figure**).

![Classification](img/window_clusters_fr.png)

### Supplémentaires

* variables supplémentaires : celles qui ont le rôle supplémentaire, projetées au barycentre de leurs individus, avec
  les valeurs-test ;
* **modalités pondérées** : un fichier avec les individus en lignes et des poids en colonnes (par exemple la part de
  chaque segment de clientèle dans chaque entreprise). Chaque colonne est projetée comme une moyenne pondérée, avec une
  valeur p par permutation (nombre de permutations et graine réglables) ;
* **individus supplémentaires** : un fichier avec de nouvelles lignes, placées par la formule de transition. Les
  modalités inconnues sont ignorées, avec un avertissement.

### Tests

![Tests](img/window_tests_fr.png)

* **Tester la paire** : le tableau croisé, les résidus ajustés, le χ², les degrés de liberté, la valeur p
  asymptotique, la **valeur p par permutation**, le V de Cramér et la part des cases d'effectif attendu inférieur à 5.
  Une ligne sous les valeurs lit le résultat selon les conventions habituelles.
* **Toutes les paires** : le tableau de toutes les paires et la carte de chaleur du V de Cramér (\* = p < 0,05 par
  permutation). Deux variables actives avec un V supérieur à 0,7 déclenchent un avertissement de redondance.
* **Classe × variables** : le même test entre la classe et chaque variable.
* **Circularité** : l'association entre la classe et une variable active, avec cette variable dans le modèle et hors du
  modèle. Si l'association survit sans la variable, les classes ne se contentent pas de la répéter.
* **Numériques supplémentaires** : Kruskal-Wallis entre les classes, et corrélations de Pearson et de Spearman avec
  chaque axe.
* **Robustesse** : retire tour à tour chaque variable active et mesure le coefficient RV du plan et la part des
  individus qui restent dans la même classe.

## 3. Les boutons « ? »

Chaque mesure, paramètre, test et colonne de tableau a un **« ? »**. Il ouvre une courte note : ce qu'est la mesure,
comment la lire, à quoi faire attention, et une référence. Quand il y a déjà un résultat, une ligne **« Dans votre
résultat »** lit la valeur (par exemple « V = 0,41 : association modérée selon la convention de Cohen (1988) »).
**Aide → Guide des mesures** réunit toutes les notes, avec une recherche.

![Fenêtre d'aide](img/help_fr.png)

## 4. Figures

* **Faites glisser une étiquette** à la souris pour la déplacer ; la nouvelle position est enregistrée dans le projet.
  Un clic droit sur une étiquette rétablit sa position automatique, ou celle de toutes les étiquettes de la figure.
* L'aperçu garde les proportions du fichier exporté : ce que vous voyez est ce que vous obtenez.
* La figure apparaît tout de suite. Quand la disposition de ses étiquettes n'a pas encore été calculée, les étiquettes
  partent de leurs points et se placent un instant plus tard (**Ajustement des étiquettes…**). Les dispositions sont
  gardées dans le dossier de cache du système, si bien que rouvrir un projet est immédiat, et quand le programme est
  inactif il prépare les autres figures en arrière-plan.
* La barre de la figure a la vue initiale, le déplacement, le zoom, **Enregistrer la figure…** (PNG à 300 dpi, SVG ou
  PDF, le même résultat que Tout exporter), **Copier** (pour coller dans un traitement de texte) et **Rétablir les
  étiquettes**.
* Les onglets comprennent : les modalités (toutes et actives seulement), les individus (avec les contours des classes),
  une figure de **focus** par classe, les individus avec les éléments supplémentaires, le dendrogramme, les sauts, les
  valeurs propres et la carte de chaleur des associations.
* Survolez un point pour voir son nom et ses coordonnées ; cliquez sur un point pour sélectionner sa ligne dans le
  tableau des modalités ou des individus.

### Nouvelles figures

**Figures → Nouvelle figure…** (ou un clic droit sur une figure) ajoute des figures à la liste :

* **individus par modalité d'une variable** : le nuage des individus partagé selon les modalités de n'importe quelle
  variable (active, supplémentaire ou hors de l'analyse), avec le point moyen de chaque sous-nuage et l'**ellipse de
  concentration** (la dispersion du sous-nuage) ou l'**ellipse de confiance** du point moyen (95 %). Une variable
  numérique colore les points sur une échelle ;
* le nuage des modalités ou des individus **dans un autre plan** (1 × 3, 2 × 3…) ;
* dans le nuage des modalités : des **trajectoires** de variables ordinales (les modalités reliées dans l'ordre de
  l'échelle, choisi dans **Ordre des modalités…**), des **ellipses de bootstrap** des modalités étiquetées (la stabilité
  de la position de chaque modalité, 500 réplications), les individus en arrière-plan et les modalités passives ;
* le titre et la taille (en centimètres) de chaque figure.

![Individus par modalité, avec ellipses de concentration](img/fig_subclouds_fr.png)

**Figures → Gérer les figures…** liste toutes les figures : décochez celles que vous ne voulez pas dans les onglets et
dans Tout exporter, modifiez les options de n'importe laquelle (y compris les figures par défaut) ou retirez celles
que vous avez ajoutées. Les individus supplémentaires, s'il y en a, apparaissent dans le nuage des individus.

### Tableaux

Cliquez sur un en-tête pour trier (les nombres sont triés comme des nombres). La barre au-dessus des tableaux a la
**recherche**, **Copier le tableau** (ou Ctrl+C, qui copie les cellules sélectionnées : collez-les dans un tableur ou
un éditeur) et **Enregistrer le tableau…** (CSV ou XLSX, seulement le tableau de l'onglet, dans l'ordre et avec le
filtre de l'écran). En gras : les contributions au-dessus de la moyenne, les valeurs-test avec |v| ≥ 2 (bleu au-dessus
de l'attendu, rouge au-dessous) et les valeurs p inférieures à 0,05.

## 5. Enregistrer et exporter

* **Enregistrer le projet** écrit un fichier `.acm.json` avec tout ce qu'il faut pour refaire l'analyse : le chemin des
  données (relatif au projet) et son SHA-256, les rôles, les réglages des modalités, les paramètres, les noms des
  classes et la position des étiquettes. Si le fichier de données change, l'ouverture du projet vous prévient.
* **Tout exporter** demande un dossier et écrit : `figures/` (PNG à 300 dpi, SVG et PDF), `tables/` (un CSV par
  tableau), `tables.xlsx` (une feuille par tableau ; dans « au-dessus de la moyenne », les contributions supérieures à
  100/K sont en gras), la carte interactive `interactive_map.html` (elle fonctionne hors ligne) et une copie du projet.
* Tout exporter écrit aussi le **rapport** (`report.html`) et le texte des méthodes en Markdown (`methods.md`).

### Rapport

**Rapport → Texte des méthodes et lecture assistée…** ouvre un texte construit à partir du projet et des résultats,
avec :

* le **paragraphe de méthodes** : données, type d'ACM, taux d'inertie, critère d'interprétation, classification et
  choix du nombre de classes, éléments supplémentaires, tests, robustesse et référence des données (SHA-256) ;
* la **lecture assistée** : pour chaque axe, les modalités de contribution supérieure à la moyenne de chaque côté et
  les variables qui contribuent le plus ; pour chaque classe, les modalités surreprésentées (avec le % dans la classe et
  au total). C'est un brouillon : nommer les axes et les classes demande une connaissance du terrain ;
* la citation du logiciel.

Copiez le texte ou enregistrez-le en Markdown. **Rapport → Exporter le rapport (HTML)…** écrit un seul fichier avec
tout cela, les figures et les principaux tableaux mis en forme pour la publication (en-têtes traduits, décimales
fixes).

## 6. Ligne de commande

```bash
modernmca generate projet.acm.json --output resultats/
modernmca generate projet.acm.json --output resultats/ --correction raw --formats png --no-html
modernmca --language fr generate projet.acm.json --output resultats/
modernmca --selftest
```

`generate` exécute l'analyse, les tests et l'exportation exactement comme **Tout exporter**. Sous Windows, la commande
est `modernmca-cli.exe`, dans le dossier d'installation.

## 7. Langue et apparence

L'interface s'ouvre en français quand la langue du système est le français, en portugais quand c'est le portugais, et
en anglais sinon. **Fichier → Préférences** la change. La langue des figures se règle à part, dans le panneau Analyse :
vous pouvez travailler dans une langue et exporter les figures dans une autre.

L'apparence suit le système. **Affichage → Apparence** (ou **Fichier → Préférences**) passe en **Clair** ou en
**Sombre** tout de suite, sans rouvrir la fenêtre ni recalculer l'analyse, et le choix est retenu. Les figures gardent
leur fond blanc dans les deux cas, parce que ce sont les mêmes qui vont dans le fichier exporté.

## 8. Dépannage

* **Windows : « Windows a protégé votre ordinateur »** : l'installateur n'est pas encore signé. Cliquez sur
  **Informations complémentaires → Exécuter quand même**.
* **Linux : l'application ne s'ouvre pas et mentionne `xcb`** : installez les bibliothèques d'exécution de Qt
  (`sudo apt install libxcb-cursor0 libxkbcommon-x11-0` ou `sudo dnf install xcb-util-cursor libxkbcommon-x11`). Les
  paquets `.deb` et `.rpm` les installent pour vous.
* **Grands tableaux** : avec beaucoup d'étiquettes, l'ajustement automatique prend quelques secondes (il fait déjà moins
  d'itérations au-delà de 40 étiquettes). La figure apparaît tout de suite et les étiquettes se placent quand il se
  termine. Avec beaucoup d'individus, choisissez un critère d'étiquettes (typiques, frontière, contribution) plutôt que
  d'étiqueter tout le monde.
* **Tâches longues** : les tests de permutation et la robustesse s'exécutent dans leur propre file ; le bouton
  **Annuler** de la barre d'état les arrête à l'étape suivante.
* **Beaucoup d'individus** : au-delà de 8 000, la classification passe automatiquement à la méthode mixte (Ward garde
  les distances entre toutes les paires et devient lent et lourd). Choisissez la méthode dans le panneau
  Classification.
* **Vérifier une installation** : `modernmca --selftest` exécute une petite analyse de bout en bout et écrit le
  résultat dans un dossier temporaire.
