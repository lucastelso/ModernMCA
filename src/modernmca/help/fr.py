"""Texts of the "?" button in French (written with ordinary spaces; `typography` adds the French no-break spaces)."""

from ..i18n.fr import typography
from .pt_BR import R_AGRESTI, R_BUSSAB, R_COHEN, R_CRAMER, R_GOOD, R_GREEN, R_KW, R_LEBART, R_LRR, R_RV, R_WARD, _e

R_LRR_SAGE = "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010."

_HELP = {
    # ------------------------------------------------------------------ inertia and axes
    "eigenvalue": _e(
        "Valeur propre (inertie de l'axe)",
        "L'inertie totale mesure à quel point les profils des individus s'écartent du profil moyen. Chaque axe résume "
        "une part de cette inertie, et la valeur propre λ est la taille de cette part.",
        "Les axes viennent par ordre décroissant de valeur propre. En ACM, seuls les axes dont λ dépasse 1/Q (Q = "
        "nombre de variables actives) résument plus qu'une variable moyenne et sont habituellement interprétés.",
        "L'inertie brute de l'ACM sous-estime le poids des premiers axes ; pour lire la part de chaque axe, utilisez "
        "les taux corrigés (Benzécri ou Greenacre).", R_GREEN),
    "pct_raw": _e(
        "% de l'inertie (brut)", "Part de l'inertie totale résumée par chaque axe, sans correction.",
        "Additionnez les axes pour savoir ce que résume un plan.",
        "En ACM ces pourcentages sont toujours faibles, car le codage disjonctif crée des dimensions artificielles ; "
        "une valeur faible ne signifie pas un axe peu important.", R_GREEN),
    "pct_benzecri": _e(
        "Taux modifié (Benzécri)",
        "Recalcule la part de chaque axe en ne gardant que les axes dont λ dépasse le seuil (1/Q ; en ACM "
        "spécifique, la moyenne des valeurs propres), avec les pseudo-valeurs propres [Q/(Q−1)·(λ − seuil)]².",
        "Se lit comme le pourcentage de la structure pertinente résumé par chaque axe ; les taux totalisent 100 %.",
        "Il est optimiste : il tend à donner aux premiers axes une part plus grande que celui de Greenacre.",
        "Benzécri, J.-P. Sur le calcul des taux d'inertie dans l'analyse d'un questionnaire. Les Cahiers de "
        "l'Analyse des Données, v. 4, p. 377–378, 1979."),
    "pct_greenacre": _e(
        "Inertie ajustée (Greenacre)",
        "Divise les pseudo-valeurs propres de Benzécri par l'inertie ajustée du tableau de Burt sans ses blocs "
        "diagonaux, qui ne croisent chaque variable qu'avec elle-même.",
        "La mesure la plus prudente : les taux ne totalisent pas 100 %, et leur somme montre quelle part de "
        "l'association entre variables les axes retenus captent.",
        "Ne s'applique pas à l'ACM spécifique ni au codage flou ; le programme utilise alors un autre taux et vous "
        "prévient.", R_GREEN),
    "benzecri_greenacre": _e(
        "Benzécri × Greenacre",
        "Les deux corrections retirent de l'inertie de l'ACM la part artificielle créée par le codage disjonctif.",
        "Benzécri répartit 100 % entre les axes au-dessus du seuil ; Greenacre compare à l'inertie des associations "
        "entre paires de variables et donne donc des valeurs plus faibles. Utilisez l'une des deux de façon "
        "cohérente.",
        "Les titres des axes des figures indiquent la correction utilisée.", R_GREEN),
    # ------------------------------------------------------------------ categories and individuals
    "coordinate": _e(
        "Coordonnée", "Position d'une modalité ou d'un individu sur un axe.",
        "Le signe est conventionnel (il peut être inversé) : ce qui compte, c'est l'opposition entre les deux côtés "
        "du centre et la distance au centre. Des modalités proches dans le plan tendent à se rencontrer chez les "
        "mêmes individus.",
        "La proximité entre une modalité et un individu sur le même graphique n'a pas de lecture directe ; comparez "
        "les modalités entre elles et les individus entre eux.", R_LRR),
    "contribution": _e(
        "Contribution",
        "Le poids de chaque modalité (ou individu) dans la définition d'un axe, en % de l'inertie de l'axe.",
        "Les modalités dont la contribution dépasse la moyenne (100/K, K = nombre de modalités actives) donnent son "
        "sens à l'axe ; lisez-les des deux côtés du centre.",
        "Les modalités rares peuvent contribuer beaucoup avec peu de cas ; regardez l'effectif (n).", R_LRR),
    "cos2": _e(
        "cos² (qualité de représentation)",
        "Part de la distance d'un point au centre que l'axe (ou le plan, en additionnant les deux axes) reproduit.",
        "Proche de 1 : le point est bien représenté et sa position sur le graphique est fiable ; proche de 0 : le "
        "point s'écarte du centre surtout selon d'autres axes.",
        "Un cos² faible ne rend pas le point moins important ; il signifie seulement que le plan le montre mal.",
        R_LRR),
    "v_test": _e(
        "Valeur-test",
        "Indique si la position moyenne d'une modalité (ou d'un groupe d'individus) est plus éloignée du centre que "
        "celle d'un groupe de même taille tiré au hasard.",
        "En valeur absolue, au-delà de 2 correspond à peu près à p < 0,05 ; le signe donne le côté de l'axe. Dans la "
        "caractérisation des classes, elle compare la présence de la modalité dans la classe à sa présence "
        "globale.",
        "C'est un repère descriptif, pas un test formel : avec beaucoup de modalités, certaines valeurs dépassent 2 "
        "par hasard.", R_LEBART),
    "mass": _e(
        "Masse (poids)",
        "Poids de chaque point dans le calcul des axes : pour une modalité, sa fréquence relative divisée par Q ; pour "
        "un individu, 1/N.", "Les modalités fréquentes pèsent plus et se trouvent donc plus près du centre.", "",
        R_GREEN),
    "dist_center": _e(
        "Distance au centre", "Distance du point au centre du nuage, sur tous les axes.",
        "En ACM standard, pour une modalité elle vaut √(1/f − 1), f étant sa fréquence relative : les modalités rares "
        "sont loin du centre.", "", R_LRR),
    "eta2": _e(
        "η² (rapport de corrélation)",
        "Part de la variance des coordonnées des individus sur un axe expliquée par les modalités d'une variable.",
        "De 0 à 1 : plus il est grand, plus la variable sépare les individus le long de l'axe. En ACM standard, les η² "
        "de toutes les variables totalisent Q·λ.", "", R_LRR),
    "mean_point": _e(
        "Point moyen", "Moyenne des coordonnées des individus qui ont la modalité (échelle des individus).",
        "Divisé par √λ, il donne la coordonnée de la modalité sur l'échelle des modalités actives.", "", R_LRR),
    "passive": _e(
        "Modalité passive (ACM spécifique)",
        "Une modalité passive ne participe pas à la construction des axes, mais reste dans le tableau : les "
        "fréquences et Q sont ceux du tableau complet.",
        "Utilisez-la pour des modalités peu informatives, comme les valeurs manquantes ou « autre », qui attireraient "
        "sinon un axe. La modalité passive est affichée comme supplémentaire.",
        "Les taux modifiés utilisent la moyenne des valeurs propres comme seuil ; l'inertie de Greenacre ne "
        "s'applique pas.", R_LRR),
    "specific": _e(
        "ACM spécifique", "Variante de l'ACM dans laquelle certaines modalités (passives) restent hors des axes.",
        "Sans modalité passive, le résultat est identique à celui de l'ACM standard.", "", R_LRR),
    # ------------------------------------------------------------------ supplementary
    "supplementary": _e(
        "Éléments supplémentaires",
        "Modalités, groupes ou individus projetés dans l'espace déjà construit, sans influencer les axes.",
        "Ils montrent si une information extérieure suit l'espace. La valeur-test ou la valeur p par permutation "
        "indiquent si la position s'écarte du centre plus que le hasard ne l'expliquerait.", "", R_LRR),
    "plane_distance": _e(
        "Distance dans le plan", "Distance de la modalité supplémentaire pondérée à l'origine, sur les axes utilisés.",
        "Plus elle est grande, plus le profil de cette modalité diffère du profil moyen.", "", R_LRR),
    "p_permutation_plane": _e(
        "Valeur p par permutation (plan)",
        "Part des permutations dans lesquelles la modalité pondérée était aussi loin du centre qu'observé.",
        "Les poids de chaque individu sont mélangés entre les individus des milliers de fois ; p < 0,05 indique un "
        "écart que le hasard produirait difficilement.", "", R_GOOD),
    "p_permutation_axis": _e(
        "Valeur p par permutation (axe)",
        "Comme la valeur p du plan, mais pour la coordonnée sur un seul axe (en valeur absolue).",
        "Montre sur quel axe l'écart est le plus net.", "", R_GOOD),
    # ------------------------------------------------------------------ association tests
    "association_test": _e(
        "Test d'association (χ², permutation et V de Cramér)",
        "Vérifie si deux variables qualitatives sont associées en comparant le tableau croisé observé à celui qu'on "
        "attendrait si elles étaient indépendantes.",
        "Lisez la valeur p (le hasard explique-t-il le résultat ?) avec le V de Cramér (l'association est-elle "
        "forte ?).",
        "Les paires avec une valeur manquante sont laissées hors du test.", R_BUSSAB),
    "chi2": _e(
        "Khi-deux (χ²)", "Écart entre le tableau croisé observé et celui attendu sous l'indépendance.",
        "Plus il est grand, plus l'écart est grand ; ne le lisez pas seul : sa valeur dépend de la taille du tableau "
        "et du nombre de cas.",
        "Dans les tableaux 2×2, le χ² reçoit la correction de continuité de Yates (le V de Cramér, non).", R_BUSSAB),
    "dof": _e("Degrés de liberté", "(lignes − 1) × (colonnes − 1) du tableau croisé.",
              "Utilisés par la valeur p asymptotique.", "", R_BUSSAB),
    "p_asymptotic": _e(
        "Valeur p asymptotique",
        "Probabilité d'un résultat au moins aussi extrême que celui observé s'il n'y avait pas de relation, d'après "
        "l'approximation théorique.",
        "Inférieure à 0,05 : significatif ; entre 0,05 et 0,10 : un indice à lire avec prudence.",
        "L'approximation demande de grands effectifs attendus ; avec de petites cases, préférez la valeur p par "
        "permutation.", R_BUSSAB),
    "p_permutation": _e(
        "Valeur p par permutation",
        "Part des permutations qui donnent une statistique au moins aussi extrême que celle observée : "
        "(permutations ≥ observé + 1) / (permutations + 1).",
        "Inférieure à 0,05 : le hasard explique difficilement le résultat ; entre 0,05 et 0,10 : un indice.",
        "Avec peu de cas, une valeur p élevée ne prouve pas l'absence de relation ; elle montre seulement que les "
        "données ne suffisent pas pour l'affirmer.", R_GOOD),
    "permutation_test": _e(
        "Test de permutation",
        "Mélange des milliers de fois les valeurs d'une variable entre les individus, ce qui détruit toute relation "
        "réelle, et compte combien de fois un résultat aussi fort que l'observé apparaît.",
        "Il ne repose pas sur des approximations de grands échantillons. Avec la même graine, le résultat se répète.",
        "La valeur p varie légèrement avec le nombre de permutations.", R_GOOD),
    "V_Cramer": _e(
        "V de Cramér",
        "Intensité de l'association entre deux variables qualitatives, de 0 (aucune) à 1 (l'une détermine "
        "l'autre).", "Comme repère : vers 0,1, faible ; 0,3, modérée ; 0,5 ou plus, forte.",
        "Les limites conventionnelles valent pour de petits tableaux ; avec beaucoup de lignes et de colonnes, lisez "
        "avec prudence.", f"{R_CRAMER} {R_COHEN}"),
    "pct_expected_below_5": _e(
        "% des cases d'effectif attendu < 5",
        "Part des cases du tableau croisé dont l'effectif attendu sous l'indépendance est inférieur à 5.",
        "Au-delà de 20 %, la valeur p asymptotique devient douteuse : utilisez la valeur p par permutation.", "",
        R_AGRESTI),
    "residual": _e(
        "Résidu standardisé ajusté",
        "Différence entre l'observé et l'attendu dans une case, en unités d'écart-type.",
        "Au-delà de 2 (en valeur absolue) : la case a plus (positif) ou moins (négatif) de cas qu'attendu sans "
        "relation. Il montre où se trouve l'association.",
        "Avec beaucoup de cases, certains résidus dépassent 2 par hasard.", R_AGRESTI),
    "table": _e("Tableau croisé", "Effectifs de chaque combinaison des modalités des deux variables.",
                "Lisez-le avec les résidus pour voir où se trouve l'association.", "", R_BUSSAB),
    "association_matrix": _e(
        "Matrice des associations", "Le test d'association pour chaque paire de variables.",
        "Sert à vérifier la redondance avant l'ACM : deux variables actives fortement associées (V au-dessus du "
        "seuil) mesurent presque la même chose et comptent double dans les axes.", "", R_BUSSAB),
    "redundancy_threshold": _e(
        "Seuil de redondance", "V de Cramér au-delà duquel le programme signale que deux variables actives sont "
        "redondantes.",
        "L'avertissement n'arrête pas l'analyse ; il peut suggérer une variante de robustesse sans l'une d'elles.", "",
        R_COHEN),
    "circularity_test": _e(
        "Test de circularité",
        "Association entre la classe et une variable active avec cette variable dans le modèle et hors du modèle "
        "(l'ACM et la classification sont refaites sans elle).",
        "Si l'association n'apparaît que lorsque la variable aide à construire l'espace, elle est en partie "
        "circulaire : les classes ont aussi été formées par cette variable.", "", R_LRR),
    "kruskal_test": _e(
        "Test de Kruskal-Wallis (H)",
        "Compare une variable numérique entre trois groupes ou plus en n'utilisant que l'ordre des valeurs.",
        "Plus H est grand, plus les groupes diffèrent ; la valeur p se lit comme d'habitude.",
        "Adapté aux petits groupes et aux distributions asymétriques.", R_KW),
    "H": _e("H de Kruskal-Wallis", "Statistique du test de Kruskal-Wallis, calculée à partir des rangs moyens de "
            "chaque groupe.", "Plus il est grand, plus les groupes diffèrent.", "", R_KW),
    "correlation_test": _e(
        "Corrélation avec les axes",
        "Corrélation de Pearson et de Spearman entre une variable numérique supplémentaire et les coordonnées des "
        "individus.", "Montre si la variable croît le long d'un axe.", "", R_BUSSAB),
    "pearson_r": _e(
        "Corrélation de Pearson (r)", "À quel point deux grandeurs varient ensemble, de −1 à 1.",
        "Proche de 1 : elles croissent ensemble ; proche de −1 : l'une croît quand l'autre décroît ; proche de 0 : pas "
        "de relation linéaire.", "Sensible aux cas extrêmes.", R_BUSSAB),
    "spearman_rho": _e(
        "Corrélation de Spearman (ρ)", "Comme celle de Pearson, mais calculée sur l'ordre des valeurs.",
        "Même lecture que r ; moins sensible aux cas extrêmes et aux relations non linéaires qui gardent l'ordre.", "",
        R_BUSSAB),
    # ------------------------------------------------------------------ clustering
    "hac": _e(
        "Classification ascendante hiérarchique (Ward)",
        "Regroupe les individus selon leurs positions dans l'espace : elle part de chacun isolé et, pas à pas, "
        "fusionne les deux groupes dont la réunion augmente le moins la dispersion intra-groupe.",
        "Le nombre de classes est en général choisi avant la fusion qui provoque le plus grand saut.",
        "Les classes dépendent des axes utilisés ; vérifiez leur stabilité dans les variantes de robustesse.",
        R_WARD),
    "height": _e(
        "Hauteur de fusion et gain d'inertie", "Hauteur de Ward de chaque fusion ; le gain d'inertie vaut h²/(2N), la "
        "dispersion que la fusion ajoute.", "Les gains totalisent l'inertie des axes utilisés ; des fusions "
        "coûteuses indiquent des groupes bien séparés.", "", R_WARD),
    "jump": _e("Saut", "Différence de hauteur entre la fusion de k en k−1 classes et la précédente.",
               "Le plus grand saut suggère le nombre de classes (k suggéré) ; le choix final revient au chercheur.", "",
               R_WARD),
    "k": _e("Nombre de classes (k)", "Nombre de classes auquel l'arbre est coupé.",
            "0 utilise le k suggéré par le plus grand saut.", "", R_WARD),
    "hac_n_axes": _e(
        "Axes utilisés pour la classification", "Combien d'axes (coordonnées des individus) entrent dans la "
        "classification.", "0 utilise les axes dont λ dépasse le seuil (1/Q). N'utiliser que les axes interprétés "
        "donne des classes qui correspondent à ce qu'on lit dans le plan.", "", R_LRR),
    "consolidate": _e(
        "Consolidation",
        "Après la coupure, chaque individu passe dans la classe du centre le plus proche, jusqu'à ce qu'aucun ne "
        "change (k-means partant des classes de l'arbre).",
        "Améliore l'homogénéité des classes ; l'inertie interclasse ne diminue pas.", "", R_LEBART),
    "hac_summary": _e(
        "Résumé de la classification", "Axes utilisés, % d'inertie interclasse, k suggéré, effectif de chaque classe et "
        "les dernières hauteurs de fusion.", "Le % d'inertie interclasse mesure à quel point les classes sont "
        "distinctes : plus il est grand, plus elles diffèrent entre elles et plus elles sont homogènes.", "", R_WARD),
    "cluster": _e("Classe", "Classe issue de la classification (numéro et nom).",
                  "Les numéros sont arbitraires ; les noms et l'ordre se changent dans le panneau Classification.", "",
                  R_WARD),
    "cluster_names": _e("Noms et ordre des classes", "Numéro d'affichage et nom de chaque classe.",
                        "Ne change pas le résultat, seulement sa présentation.", "", ""),
    "contours": _e("Contours", "Courbe fermée autour des individus de chaque classe dans le plan.",
                   "Montre l'étendue de chaque classe ; des classes peuvent se chevaucher dans le plan si elles sont "
                   "séparées sur d'autres axes.", "", ""),
    "pct_in_cluster": _e("% dans la classe", "Part des individus de la classe qui ont la modalité.",
                         "Comparez au % global : c'est la différence que la valeur-test évalue.", "", R_LEBART),
    "pct_overall": _e("% global", "Part de l'ensemble des individus qui ont la modalité.", "", "", R_LEBART),
    "p_value": _e("Valeur p hypergéométrique", "Probabilité exacte (unilatérale) d'une présence aussi forte (ou "
                  "aussi faible) de la modalité dans la classe si la classe était tirée au hasard.",
                  "Même lecture que les autres valeurs p.", "", R_LEBART),
    "ratio": _e(
        "Individus typiques et atypiques",
        "Distance de chaque individu au centre de sa classe et au centre le plus proche d'une autre classe ; le "
        "rapport divise l'une par l'autre.", "Rapport proche de 0 : individu typique ; proche de 1 ou au-delà : "
        "individu à la frontière entre classes.", "", R_LEBART),
    "count": _e("Effectif", "Nombre d'individus de chaque classe dans chaque modalité.", "", "", ""),
    # ------------------------------------------------------------------ robustness
    "robustness_test": _e(
        "Robustesse (retirer une variable à la fois)",
        "Refait l'ACM et la classification sans chaque variable active et compare au modèle complet.",
        "Un RV proche de 1 et un % élevé d'individus dans la même classe indiquent un espace qui ne dépend pas d'une "
        "seule variable.", "", R_RV),
    "RV": _e("Coefficient RV", "Similarité entre deux configurations des mêmes individus dans un plan, de 0 à 1, "
             "indépendamment des rotations.", "Plus il est proche de 1, plus les positions relatives coïncident.", "",
             R_RV),
    "procrustes": _e("Similarité de Procruste", "1 moins la disparité après l'ajustement d'une configuration à "
                     "l'autre (translation, rotation et homothétie).", "Proche de 1 : configurations presque "
                     "identiques.", "", R_RV),
    "pct_same_cluster": _e("% dans la même classe", "Part des individus qui restent dans la même classe après "
                           "l'appariement des classes des deux partitions par le plus grand recouvrement.",
                           "Proche de 100 % : typologie stable.", "", R_WARD),
    "changes": _e("Individus qui changent", "Individus qui changent de classe dans la variante (classe d'origine → "
                  "classe appariée).", "", "", ""),
    # ------------------------------------------------------------------ identifiers
    "variable": _e("Variable", "Variable du tableau de données.", "", "", ""),
    "category": _e("Modalité", "Modalité, sous la forme variable_modalité.", "", "", ""),
    "label": _e("Étiquette", "Texte affiché dans les figures et les tableaux.",
                "Se modifie dans le panneau Modalités.", "", ""),
    "n": _e("Effectif (n)", "Nombre d'individus (ou somme des poids) de la ligne.",
            "Les modalités à faible effectif demandent de la prudence.", "", ""),
    "kind": _e("Type", "Si la variable est active (construit les axes) ou supplémentaire.", "", "", ""),
    # ------------------------------------------------------------------ parameters
    "role": _e(
        "Rôle de la variable",
        "Active : construit les axes. Supplémentaire : projetée ensuite, sans influence. Numérique : utilisée dans "
        "les tests de Kruskal-Wallis et de corrélation. Ignorée : laissée de côté.", "", "", R_LRR),
    "group": _e("Groupe de légende", "Nom qui réunit des variables dans la légende de la figure (même forme et même "
                "couleur).", "Par défaut, chaque variable forme son propre groupe.", "", ""),
    "missing": _e(
        "Valeurs manquantes",
        "Que faire des cellules vides : modalité passive (ACM spécifique), modalité « ND » (active) ou exclusion de "
        "la ligne.",
        "Une modalité passive empêche les valeurs manquantes de construire leur propre axe ; l'exclusion réduit le "
        "nombre d'individus.", "Sans choix, le programme s'arrête et demande un traitement.", R_LRR),
    "category_style": _e("Forme, couleur et taille", "Aspect du marqueur de chaque modalité dans les figures.",
                         "Par défaut, chaque groupe de légende reçoit une forme et une couleur.", "", ""),
    "label_mode": _e("Mode de l'étiquette", "Automatique (selon le critère), toujours afficher ou toujours masquer "
                     "l'étiquette.", "", "", ""),
    "correction": _e(
        "Taux d'inertie (brut, Benzécri ou Greenacre)",
        "Choisit le taux affiché dans les titres des axes, dans le graphique des valeurs propres et dans la variance "
        "expliquée. Inertie brute : λ divisée par la somme de toutes les valeurs propres. Benzécri : seulement les "
        "axes dont λ dépasse 1/Q, avec λ réévaluée, divisée par la somme de ces valeurs réévaluées. Greenacre : les "
        "mêmes λ réévaluées, divisées par l'inertie des blocs hors diagonale du tableau de Burt.",
        "L'inertie brute sous-estime fortement les premiers axes, parce que le tableau disjonctif crée des dimensions "
        "artificielles ; Benzécri tend à être optimiste ; Greenacre se situe entre les deux et est le plus utilisé "
        "aujourd'hui. Les coordonnées, les contributions et la classification ne changent pas : seul le pourcentage "
        "indiqué change.",
        "Indiquez toujours le taux utilisé. L'ACM spécifique n'a pas d'inertie ajustée de Greenacre : le programme "
        "utilise le taux modifié (avec la moyenne des valeurs propres comme seuil) et vous prévient. Le tableau des "
        "valeurs propres montre les trois.", R_GREEN),
    "n_axes": _e("Nombre d'axes", "Combien d'axes apparaissent dans les tableaux.",
                 "Les calculs utilisent tous les axes ; cela ne limite que l'affichage.", "", ""),
    "plane": _e("Plan", "Les deux axes affichés dans les figures (par exemple 1 × 2, 3 × 4).", "", "", ""),
    "orientation": _e("Orientation des axes", "Fixe le sens d'un axe par la position d'une modalité de référence "
                      "(côté positif ou négatif).", "Le signe des axes est arbitraire ; le fixer garde une lecture "
                      "stable d'une version du modèle à l'autre.", "", R_LRR),
    "flip": _e("Inverser l'axe", "Change le signe de toutes les coordonnées sur l'axe.",
               "Ne change aucune interprétation, seulement le côté où chaque point apparaît.", "", ""),
    "label_criterion": _e(
        "Critère des étiquettes",
        "Quelles modalités reçoivent une étiquette et une couleur pleine : contribution supérieure à la moyenne sur un "
        "axe du plan (par défaut), contribution au plan, cos², |valeur-test| ≥ 2, les n premières, toutes ou aucune.",
        "Les autres sont estompées ou masquées.", "", R_LRR),
    "below_criterion": _e("Sous le critère", "Estomper ou masquer les modalités qui ne remplissent pas le critère.",
                          "", "", ""),
    "weighted": _e(
        "Modalités supplémentaires pondérées",
        "Tableau de poids (individus × modalités) : chaque modalité est placée au point moyen des individus, pondéré "
        "par les poids, avec un test de permutation.", "", "", R_LRR),
    "individuals_sup": _e("Individus supplémentaires", "Fichier d'autres individus (mêmes variables), projetés par la "
                          "formule de transition.", "Les modalités inconnues sont ignorées.", "", R_LRR),
    "n_perm": _e("Nombre de permutations", "Combien de permutations chaque test utilise.",
                 "10 000 donne des valeurs p stables à la troisième décimale.",
                 "Plus de permutations prennent plus de temps.", R_GOOD),
    "seed": _e("Graine", "Graine du générateur aléatoire utilisé dans les permutations.",
               "Avec la même graine, les valeurs p se répètent exactement.", "", ""),
    "preset": _e("Style", "Jeu de couleurs et de formes : « Couleurs (par défaut) » ou « Niveaux de gris ».", "", "",
                 ""),
    "font": _e("Police", "Police des figures. DejaVu Serif accompagne le programme et donne des figures identiques sur "
               "tous les systèmes.", "", "", ""),
    "figure_language": _e("Langue des figures", "Langue des textes des axes et de la légende et séparateur décimal ; "
                          "peut différer de la langue de l'interface.", "", "", ""),
    "adjust_labels": _e("Ajuster les étiquettes", "Replace les étiquettes pour éviter les chevauchements (algorithme "
                        "d'adjustText).", "Les étiquettes déplacées à la main restent où elles ont été posées. La "
                        "figure apparaît tout de suite et les étiquettes se placent quand l'ajustement se termine ; le "
                        "résultat est gardé pour la fois suivante.",
                        "Avec beaucoup d'étiquettes, l'ajustement prend quelques secondes.", ""),
    "format": _e("Format du tableau", "Tableau de variables (les modalités comme valeurs) ou tableau disjonctif "
                 "complet (0/1, une colonne par modalité).", "Le format est détecté automatiquement.", "", ""),
    "id_column": _e("Colonne d'identifiants", "Colonne avec le nom de chaque individu.", "", "", ""),
    "separator": _e("Séparateur", "Comment le nom des colonnes 0/1 sépare la variable de la modalité (« = », « : » "
                    "ou « _ »).", "Avec « _ », le regroupement est validé : dans chaque bloc, chaque ligne doit avoir "
                    "une somme égale à 1.", "", ""),
    "individual_labels": _e(
        "Étiquettes des individus",
        ("Quels individus reçoivent une étiquette dans les figures des individus (nuage avec les classes, figures de "
         "focus et individus avec les points supplémentaires)."),
        ("Automatique étiquette tout le monde jusqu'à 200 individus. Au-delà, choisissez un critère : la classe mise "
         "en avant, les typiques (proches du centre de leur classe), ceux de la frontière (proches d'une autre "
         "classe), la plus forte contribution ou le plus fort cos² dans le plan, ou seulement ceux choisis à la main. "
         "Un clic droit sur une figure la modifie seule."),
        "Étiqueter tout le monde dans un grand nuage cache les points : préférez un critère et ajoutez des individus "
        "à la main.",
        "",
    ),
    "n_labels": _e(
        "Combien d'individus",
        "Nombre d'individus étiquetés par classe (typiques et frontière) ou au total (plus forte contribution).",
        "Les individus au même point partagent une étiquette, si bien que moins d'étiquettes que demandé peuvent "
        "apparaître.",
        "",
        "",
    ),
    "label_measure": _e(
        "Mesure pour étiqueter",
        ("Contribution : le poids de l'individu dans la construction des deux axes du plan. Qualité (cos²) : à quel "
         "point le plan représente bien la position de l'individu."),
        ("La contribution met en avant ceux qui définissent les axes ; le cos² met en avant ceux qui sont bien placés "
         "dans le plan, même sans peser sur les axes."),
        "",
        "",
    ),
    "label_column": _e(
        "Texte de l'étiquette",
        ("Texte affiché dans l'étiquette de chaque individu : l'identifiant ou la valeur d'une colonne du fichier (par "
         "exemple, un nom court)."),
        ("Une colonne avec une valeur par ligne reçoit le rôle « ignorée » à l'ouverture des données : elle reste hors "
         "de l'analyse mais peut fournir le texte des étiquettes."),
        "Les valeurs vides reviennent à l'identifiant.",
        "",
    ),
    "label_size": _e(
        "Taille de l'étiquette",
        "Taille de la police, en points, des étiquettes des individus.",
        "Les étiquettes des autres classes dans les figures de focus ont un point de moins.",
        "",
        "",
    ),
    "other_clusters": _e(
        "Étiquettes des autres classes",
        "Dans les figures de focus, si les individus des autres classes sont aussi étiquetés (en gris).",
        "Désactivez-le pour ne garder que les noms de la classe mise en avant.",
        "",
        "",
    ),
    "dendrogram_leaves": _e(
        "Feuilles du dendrogramme",
        ("Avec jusqu'à 60 feuilles, un grand dendrogramme ne montre que les dernières fusions (chaque feuille est un "
         "groupe, avec son nombre d'individus entre parenthèses). Avec toutes, chaque individu est une feuille, avec "
         "le texte de son étiquette."),
        "La figure s'élargit avec beaucoup de feuilles.",
        "",
        "",
    ),
    "choose_individuals": _e(
        "Choisir des individus",
        "Liste des individus, avec recherche, pour forcer chaque étiquette : toujours afficher ou toujours masquer.",
        ("Les étiquettes forcées valent dans tous les modes et dans toutes les figures des individus. Dans le mode "
         "« seulement ceux choisis à la main », seuls ceux marqués pour être affichés apparaissent."),
        "",
        "",
    ),
    "recoding": _e(
        "Recodage",
        ("Change, dans le projet, les valeurs d'une variable : regrouper des modalités (donner à plusieurs la même "
         "nouvelle valeur), renommer ou traiter comme manquante (nouvelle valeur vide)."),
        ("L'analyse utilise les nouvelles valeurs ; le fichier de données reste tel quel, et le recodage peut être "
         "annulé à tout moment. Les réglages des modalités (étiquette, couleur, passive) s'appliquent aux nouveaux "
         "noms."),
        ("Ne regroupez que des modalités de sens proche (par exemple, des niveaux voisins d'une échelle) ; regrouper "
         "par commodité statistique change ce que la variable mesure."),
        "",
    ),
    "rare_categories": _e(
        "Modalités rares",
        "Modalités actives avec moins de 5 % des individus.",
        ("En ACM, le poids d'une modalité sur les axes augmente quand elle est rare : une modalité avec peu "
         "d'individus peut définir un axe à elle seule. La rendre passive (ACM spécifique) la garde dans la figure "
         "sans construire les axes ; la regrouper avec une voisine de la même variable réduit le problème."),
        "La limite de 5 % est un repère habituel, pas une règle : dans les petits échantillons, regardez aussi "
        "l'effectif absolu.",
        R_LRR_SAGE,
    ),
    "figure_builder": _e(
        "Figures ajoutées",
        ("En plus des figures par défaut, vous pouvez ajouter le nuage des modalités ou des individus dans d'autres "
         "plans (par exemple les axes 1 × 3 ou 2 × 3), les individus par modalité d'une variable, avec des ellipses, "
         "et les modalités avec des trajectoires ou des ellipses de bootstrap."),
        ("Les figures ajoutées vont dans les onglets, dans Tout exporter et dans le fichier du projet. Une figure par "
         "défaut peut être masquée, et ses options (plan, titre, taille) ne changent que pour elle."),
        "",
        "",
    ),
    "subclouds": _e(
        "Individus par modalité",
        ("Partage le nuage des individus selon les modalités d'une variable (active, supplémentaire ou hors de "
         "l'analyse) et montre le point moyen de chaque sous-nuage. Une variable numérique colore les points sur une "
         "échelle."),
        ("Des points moyens éloignés et des ellipses qui se recouvrent peu indiquent que la variable est associée au "
         "plan. La variable n'a pas besoin d'être dans l'analyse : c'est la lecture structurée du nuage."),
        "Avec peu d'individus dans une modalité, l'ellipse est instable.",
        R_LRR_SAGE,
    ),
    "ellipses": _e(
        "Ellipses des sous-nuages",
        ("Ellipse de concentration : centrée sur le point moyen du sous-nuage, avec des demi-axes égaux à deux fois "
         "l'écart-type selon chaque direction principale (κ = 2) ; elle résume la dispersion. Ellipse de confiance : "
         "la région à 95 % du point moyen ; elle se rétrécit avec l'effectif."),
        ("Utilisez l'ellipse de concentration pour comparer l'étendue des sous-nuages et l'ellipse de confiance pour "
         "juger si les points moyens diffèrent."),
        ("L'ellipse de confiance suppose une approximation normale du point moyen : avec peu d'individus, lisez-la "
         "avec prudence."),
        R_LRR_SAGE,
    ),
    "trajectories": _e(
        "Trajectoires",
        ("Relie les modalités d'une variable ordinale dans l'ordre de l'échelle (par exemple revenu faible → moyen → "
         "élevé)."),
        ("Une trajectoire qui avance dans une direction montre que l'axe suit l'échelle ; des coudes ou des retours "
         "montrent que la relation n'est pas linéaire (effet Guttman)."),
        "Vérifiez l'ordre des modalités : l'ordre alphabétique n'est pas toujours celui de l'échelle.",
        "",
    ),
    "bootstrap_categories": _e(
        "Bootstrap des modalités",
        ("Rééchantillonne les individus avec remise (500 réplications) et replace chaque modalité active au point "
         "moyen de ses individus dans la réplication, sans refaire l'ACM (bootstrap partiel). L'ellipse contient "
         "95 % des réplications."),
        ("De petites ellipses indiquent des modalités à position stable ; de grandes ellipses, ou qui se recouvrent, "
         "appellent à la prudence dans l'interprétation, ce qui est fréquent dans les petits échantillons."),
        "Les réplications utilisent la graine du projet, si bien que la figure sort identique à chaque fois.",
        ("Lebart, L. Which bootstrap for principal axes methods? In: Selected Contributions in Data Analysis and "
         "Classification. Springer, 2007."),
    ),
    "report": _e(
        "Rapport et lecture assistée",
        ("Construit un texte des méthodes à partir du projet (données, type d'ACM, taux d'inertie, critère "
         "d'interprétation, classification, éléments supplémentaires, tests et reproductibilité) et un brouillon de "
         "lecture des axes (les modalités de contribution supérieure à la moyenne de chaque côté) et des classes "
         "(les modalités surreprésentées)."),
        ("Le texte des méthodes peut entrer presque tel quel dans l'article ; la lecture assistée est un point de "
         "départ : nommer les axes et les classes demande une connaissance du terrain."),
        "Vérifiez les nombres cités dans les tableaux avant d'utiliser le texte.",
        "",
    ),
    "hac_method": _e(
        "Méthode de classification",
        ("Ward avec tous les individus : l'arbre est construit individu par individu (il garde les distances entre "
         "toutes les paires, ce qui pèse avec beaucoup d'individus). Mixte : les k-means réunissent d'abord les "
         "individus en 300 groupes et l'arbre de Ward est construit sur les groupes ; la mémoire dépend alors du "
         "nombre de groupes."),
        ("Jusqu'à quelques milliers d'individus, utilisez Ward avec tous (l'automatique le fait jusqu'à 8 000). Mixte "
         "donne des classes très proches en une fraction du temps et de la mémoire ; le dendrogramme montre les "
         "groupes comme feuilles."),
        "Mixte dépend de la graine des k-means (celle du projet), si bien que le résultat est reproductible.",
        "Lebart, L.; Morineau, A.; Piron, M. Statistique exploratoire multidimensionnelle. Dunod, 1995.",
    ),
}


def _typographic(entry: dict) -> dict:
    return {k: (typography(v) if k != "ref" else v) for k, v in entry.items()}


HELP = {key: _typographic(entry) for key, entry in _HELP.items()}
