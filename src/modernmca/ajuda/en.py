"""Texts of the "?" button in English."""

from .pt_BR import (R_AGRESTI, R_BUSSAB, R_COHEN, R_CRAMER, R_GOOD, R_GREEN, R_KW, R_LEBART, R_LRR, R_RV,
                    R_WARD, _e)

AJUDA = {
    # ------------------------------------------------------------------ inertia and axes
    "autovalor": _e(
        "Eigenvalue (inertia of the axis)",
        "Total inertia measures how far the individuals' profiles lie from the average profile. Each axis sums up "
        "part of that inertia, and the eigenvalue λ is the size of that part.",
        "Axes come in decreasing order of eigenvalue. In MCA only axes with λ above 1/Q (Q = number of active "
        "variables) sum up more than an average variable and are usually interpreted.",
        "Raw MCA inertia understates the weight of the first axes; to read each axis' share, use the corrected "
        "rates (Benzécri or Greenacre).", R_GREEN),
    "pct_bruto": _e(
        "% of inertia (raw)", "Share of total inertia summed up by each axis, without correction.",
        "Add up the axes to see how much a plane sums up.",
        "In MCA these percentages are always low, because disjunctive coding creates artificial dimensions; a low "
        "value does not mean an unimportant axis.", R_GREEN),
    "pct_benzecri": _e(
        "Modified rate (Benzécri)",
        "Recomputes each axis' share using only axes with λ above the threshold (1/Q; in specific MCA, the mean "
        "eigenvalue), with pseudo-eigenvalues [Q/(Q−1)·(λ − threshold)]².",
        "Can be read as the percentage of the relevant structure summed up by each axis; the rates add up to 100%.",
        "It is optimistic: it tends to give the first axes a larger share than Greenacre's.",
        "Benzécri, J.-P. Sur le calcul des taux d'inertie dans l'analyse d'un questionnaire. Les Cahiers de "
        "l'Analyse des Données, v. 4, p. 377–378, 1979."),
    "pct_greenacre": _e(
        "Adjusted inertia (Greenacre)",
        "Divides Benzécri's pseudo-eigenvalues by the adjusted inertia of the Burt table without its diagonal "
        "blocks, which only cross each variable with itself.",
        "The most conservative measure: rates do not add up to 100%, and their sum shows how much of the association "
        "between variables the retained axes capture.",
        "Does not apply to specific MCA or fuzzy coding; there the program uses another rate and warns.", R_GREEN),
    "benzecri_greenacre": _e(
        "Benzécri × Greenacre",
        "Both corrections remove from MCA inertia the artificial part created by disjunctive coding.",
        "Benzécri spreads 100% over the axes above the threshold; Greenacre compares with the inertia of the "
        "associations between pairs of variables and so gives lower values. Use one of them consistently.",
        "The axis labels of the figures name the correction in use.", R_GREEN),
    # ------------------------------------------------------------------ categories and individuals
    "coordenada": _e(
        "Coordinate", "Position of a category or individual along an axis.",
        "The sign is conventional (it can be flipped): what matters is the opposition between both sides of the "
        "centre and the distance to the centre. Categories close in the plane tend to occur in the same individuals.",
        "The closeness between a category and an individual in the same plot has no direct reading; compare "
        "categories with categories and individuals with individuals.", R_LRR),
    "contribuicao": _e(
        "Contribution",
        "How much each category (or individual) weighs in defining an axis, in % of the axis' inertia.",
        "Categories contributing above average (100/K, K = number of active categories) give the axis its meaning; "
        "read them on both sides of the centre.",
        "Rare categories may contribute a lot with few cases; check the count (n).", R_LRR),
    "cos2": _e(
        "cos² (quality of representation)",
        "Share of a point's distance to the centre that the axis (or the plane, adding both axes) reproduces.",
        "Close to 1: the point is well represented and its position in the plot is reliable; close to 0: the point "
        "departs from the centre mainly along other axes.",
        "A low cos² does not make the point less important; it only means the plane does not show it well.", R_LRR),
    "v_teste": _e(
        "Test value",
        "Shows whether the mean position of a category (or group of individuals) lies farther from the centre than "
        "a randomly drawn group of the same size would.",
        "In absolute value, above 2 roughly matches p < 0.05; the sign gives the side of the axis. In cluster "
        "profiling it compares the category's presence in the cluster with its presence overall.",
        "It is a descriptive benchmark, not a formal test: with many categories some values exceed 2 by chance.",
        R_LEBART),
    "massa": _e(
        "Mass (weight)",
        "Weight of each point in computing the axes: for a category, its relative frequency divided by Q; for an "
        "individual, 1/N.", "Frequent categories weigh more, so they lie closer to the centre.", "", R_GREEN),
    "dist_centro": _e(
        "Distance to centre", "Distance from the point to the centre of the cloud, over all axes.",
        "In standard MCA, for a category it is √(1/f − 1), f being its relative frequency: rare categories lie far "
        "from the centre.", "", R_LRR),
    "eta2": _e(
        "η² (correlation ratio)",
        "Share of the variance of the individuals' coordinates on an axis explained by a variable's categories.",
        "From 0 to 1: the larger, the more the variable separates individuals along the axis. In standard MCA the "
        "η² of all variables add up to Q·λ.", "", R_LRR),
    "ponto_medio": _e(
        "Mean point", "Mean of the coordinates of the individuals having the category (individuals' scale).",
        "Divided by √λ it gives the category's coordinate on the scale of the active categories.", "", R_LRR),
    "passiva": _e(
        "Passive category (specific MCA)",
        "A passive category does not take part in building the axes, but stays in the table: frequencies and Q are "
        "those of the full table.",
        "Use it for uninformative categories, such as missing or 'other', which would otherwise attract an axis. The "
        "passive category is shown as supplementary.",
        "Modified rates use the mean eigenvalue as threshold; Greenacre's inertia does not apply.", R_LRR),
    "especifica": _e(
        "Specific MCA", "MCA variant in which some (passive) categories are left out of the axes.",
        "Without passive categories the result is identical to standard MCA.", "", R_LRR),
    # ------------------------------------------------------------------ supplementary
    "suplementares": _e(
        "Supplementary elements",
        "Categories, groups or individuals projected onto the space already built, without influencing the axes.",
        "They show whether external information follows the space. The test value or the permutation p-value tell "
        "whether the position departs from the centre more than chance would explain.", "", R_LRR),
    "distancia_plano": _e(
        "Distance in the plane", "Distance of the weighted supplementary category to the origin, on the axes used.",
        "The larger, the more that category's profile differs from the average profile.", "", R_LRR),
    "p_permutacao_plano": _e(
        "Permutation p-value (plane)",
        "Share of permutations in which the weighted category lay as far from the centre as observed.",
        "The weights of each individual are shuffled among individuals thousands of times; p < 0.05 indicates a "
        "departure chance would hardly produce.", "", R_GOOD),
    "p_permutacao_eixo": _e(
        "Permutation p-value (axis)", "Like the plane p-value, but for the coordinate on a single axis (absolute value).",
        "Shows on which axis the departure is clearer.", "", R_GOOD),
    # ------------------------------------------------------------------ association tests
    "teste_associacao": _e(
        "Association test (χ², permutation and Cramér's V)",
        "Checks whether two categorical variables are associated by comparing the observed cross-table with the one "
        "expected if they were unrelated.",
        "Read the p-value (does chance explain the result?) together with Cramér's V (is the association strong?).",
        "Pairs with a missing value are left out of the test.", R_BUSSAB),
    "chi2": _e(
        "Chi-square (χ²)", "Gap between the observed cross-table and the one expected under independence.",
        "The larger, the larger the gap; do not read it alone: its value depends on the table size and the number "
        "of cases.", "In 2×2 tables χ² gets Yates' continuity correction (Cramér's V does not).", R_BUSSAB),
    "gl": _e("Degrees of freedom", "(rows − 1) × (columns − 1) of the cross-table.",
             "Used by the asymptotic p-value.", "", R_BUSSAB),
    "p_assintotico": _e(
        "Asymptotic p-value",
        "Probability of a result at least as extreme as the observed one if there were no relation, from the "
        "theoretical approximation.",
        "Below 0.05: significant; between 0.05 and 0.10: a hint to be read with caution.",
        "The approximation needs large expected frequencies; with small cells, prefer the permutation p-value.",
        R_BUSSAB),
    "p_permutacao": _e(
        "Permutation p-value",
        "Share of permutations yielding a statistic at least as extreme as the observed one: (permutations ≥ "
        "observed + 1) / (permutations + 1).",
        "Below 0.05: chance hardly explains the result; between 0.05 and 0.10: a hint.",
        "With few cases, a high p-value does not prove the relation is absent; it only shows the data are not "
        "enough to assert it.", R_GOOD),
    "teste_permutacao": _e(
        "Permutation test",
        "Shuffles one variable's values among individuals thousands of times, which destroys any real relation, and "
        "counts how often a result as strong as the observed one appears.",
        "It does not rely on large-sample approximations. With the same seed, the result repeats.",
        "The p-value varies slightly with the number of permutations.", R_GOOD),
    "V_Cramer": _e(
        "Cramér's V",
        "Strength of the association between two categorical variables, from 0 (none) to 1 (one determines the "
        "other).", "As a benchmark: about 0.1, weak; 0.3, moderate; 0.5 or more, strong.",
        "The conventional limits hold for small tables; with many rows and columns, read with caution.",
        f"{R_CRAMER} {R_COHEN}"),
    "pct_esperadas_menor_5": _e(
        "% of cells with expected frequency < 5",
        "Share of cross-table cells whose expected frequency under independence is below 5.",
        "Above 20%, the asymptotic p-value becomes doubtful: use the permutation p-value.", "", R_AGRESTI),
    "residuo": _e(
        "Adjusted standardized residual",
        "Difference between observed and expected in a cell, in standard deviation units.",
        "Above 2 (in absolute value): the cell has more (positive) or fewer (negative) cases than expected without a "
        "relation. It shows where the association lies.", "With many cells, some residuals exceed 2 by chance.",
        R_AGRESTI),
    "tabela": _e("Cross-table", "Counts of each combination of the two variables' categories.",
                 "Read it together with the residuals to see where the association lies.", "", R_BUSSAB),
    "matriz_associacoes": _e(
        "Association matrix", "The association test for every pair of variables.",
        "Used to check redundancy before MCA: two strongly associated active variables (V above the threshold) "
        "measure almost the same thing and count twice in the axes.", "", R_BUSSAB),
    "limiar_redundancia": _e(
        "Redundancy threshold", "Cramér's V above which the program warns that two active variables are redundant.",
        "The warning does not stop the analysis; it may suggest a robustness variant without one of them.", "",
        R_COHEN),
    "teste_circularidade": _e(
        "Circularity test",
        "Association between the cluster and an active variable with that variable inside and outside the model "
        "(MCA and clustering are redone without it).",
        "If the association only shows when the variable helps build the space, it is partly circular: the "
        "clusters were formed by that variable too.", "", R_LRR),
    "teste_kruskal": _e(
        "Kruskal-Wallis test (H)",
        "Compares a numeric variable across three or more groups using only the order of the values.",
        "The larger H, the more the groups differ; the p-value has the usual reading.",
        "Suited to small groups and skewed distributions.", R_KW),
    "H": _e("Kruskal-Wallis H", "Statistic of the Kruskal-Wallis test, from the mean ranks of each group.",
            "The larger, the more the groups differ.", "", R_KW),
    "teste_correlacao": _e(
        "Correlation with the axes",
        "Pearson and Spearman correlation between a supplementary numeric variable and the individuals' coordinates.",
        "Shows whether the variable grows along an axis.", "", R_BUSSAB),
    "pearson_r": _e(
        "Pearson correlation (r)", "How much two quantities vary together, from −1 to 1.",
        "Near 1: they grow together; near −1: one grows as the other falls; near 0: no linear relation.",
        "Sensitive to extreme cases.", R_BUSSAB),
    "spearman_rho": _e(
        "Spearman correlation (ρ)", "Like Pearson's, but computed on the order of the values.",
        "Same reading as r; less sensitive to extreme cases and to non-linear relations that keep the order.", "",
        R_BUSSAB),
    # ------------------------------------------------------------------ clustering
    "cah": _e(
        "Ascending hierarchical clustering (Ward)",
        "Groups individuals by their positions in the space: starts with each one alone and, step by step, merges "
        "the two groups whose merger least increases the within-group dispersion.",
        "The number of clusters is usually chosen before the merger causing the largest jump.",
        "Clusters depend on the axes used; check their stability in the robustness variants.", R_WARD),
    "altura": _e(
        "Merge height and inertia gain", "Ward height of each merger; the inertia gain is h²/(2N), the dispersion "
        "the merger adds.", "Gains add up to the total inertia of the axes used; costly mergers indicate well "
        "separated groups.", "", R_WARD),
    "salto": _e("Jump", "Height difference between the merger from k to k−1 clusters and the previous one.",
                "The largest jump suggests the number of clusters (suggested k); the final choice is the "
                "researcher's.", "", R_WARD),
    "k": _e("Number of clusters (k)", "Number of clusters at which the tree is cut.",
            "0 uses the k suggested by the largest jump.", "", R_WARD),
    "n_eixos_cah": _e(
        "Axes used for clustering", "How many axes (individual coordinates) enter the clustering.",
        "0 uses the axes with λ above the threshold (1/Q). Using only the interpreted axes gives clusters that match "
        "what is read in the plane.", "", R_LRR),
    "consolidar": _e(
        "Consolidation",
        "After the cut, each individual moves to the cluster with the nearest centre until none moves (k-means "
        "started from the tree's clusters).",
        "Improves cluster homogeneity; the between-cluster inertia does not decrease.", "", R_LEBART),
    "cah_resumo": _e(
        "Clustering summary", "Axes used, % of between-cluster inertia, suggested k, size of each cluster and the "
        "last merge heights.", "The % of between-cluster inertia measures how distinct the clusters are: the "
        "larger, the more different from each other and the more homogeneous inside.", "", R_WARD),
    "classe": _e("Cluster", "Cluster from the clustering (number and name).",
                 "Numbers are arbitrary; names and order can be changed in the Clustering panel.", "", R_WARD),
    "nomes_classes": _e("Cluster names and order", "Display number and name of each cluster.",
                        "Does not change the result, only the presentation.", "", ""),
    "contornos": _e("Outlines", "Closed curve around the individuals of each cluster in the plane.",
                    "Shows each cluster's extent; clusters may overlap in the plane if they are separated on other "
                    "axes.", "", ""),
    "pct_na_classe": _e("% in cluster", "Share of the cluster's individuals having the category.",
                        "Compare with the overall %: the difference is what the test value assesses.", "", R_LEBART),
    "pct_geral": _e("Overall %", "Share of all individuals having the category.", "", "", R_LEBART),
    "p_valor": _e("Hypergeometric p-value", "Exact (one-sided) probability of such a high (or low) presence of the "
                  "category in the cluster if the cluster were drawn at random.", "Same reading as other p-values.",
                  "", R_LEBART),
    "razao": _e(
        "Typical and deviant individuals",
        "Distance of each individual to its cluster's centre and to the nearest other centre; the ratio divides "
        "one by the other.", "Ratio near 0: typical individual; near 1 or above: individual on the border between "
        "clusters.", "", R_LEBART),
    "contagem": _e("Count", "Number of individuals of each cluster in each category.", "", "", ""),
    # ------------------------------------------------------------------ robustness
    "teste_robustez": _e(
        "Robustness (dropping one variable at a time)",
        "Redoes MCA and clustering without each active variable and compares with the full model.",
        "RV close to 1 and a high % of individuals in the same cluster indicate a space that does not hinge on a "
        "single variable.", "", R_RV),
    "RV": _e("RV coefficient", "Similarity between two configurations of the same individuals in a plane, from 0 "
             "to 1, regardless of rotations.", "The closer to 1, the more the relative positions match.", "", R_RV),
    "procrustes": _e("Procrustes similarity", "1 minus the disparity after fitting one configuration to the other "
                     "(translation, rotation and scaling).", "Near 1: almost identical configurations.", "", R_RV),
    "pct_mesma_classe": _e("% in the same cluster", "Share of individuals staying in the same cluster after pairing "
                           "the clusters of both partitions by largest overlap.", "Near 100%: stable typology.", "",
                           R_WARD),
    "mudam": _e("Individuals that move", "Individuals that change cluster in the variant (original cluster → paired "
                "cluster).", "", "", ""),
    # ------------------------------------------------------------------ identifiers
    "variavel": _e("Variable", "Variable of the data table.", "", "", ""),
    "categoria": _e("Category", "Category, as variable_category.", "", "", ""),
    "rotulo": _e("Label", "Text shown in figures and tables.", "Can be edited in the Categories panel.", "", ""),
    "n": _e("Count (n)", "Number of individuals (or sum of weights) of the row.",
            "Categories with few cases call for caution.", "", ""),
    "tipo": _e("Type", "Whether the variable is active (builds the axes) or supplementary.", "", "", ""),
    # ------------------------------------------------------------------ parameters
    "papel": _e(
        "Variable role",
        "Active: builds the axes. Supplementary: projected afterwards, without influence. Numeric: used in the "
        "Kruskal-Wallis and correlation tests. Ignored: left out.", "", "", R_LRR),
    "grupo": _e("Legend group", "Name that gathers variables in the figure legend (same shape and colour).",
                "By default each variable is its own group.", "", ""),
    "faltantes": _e(
        "Missing values",
        "What to do with empty cells: passive category (specific MCA), 'ND' category (active) or drop the row.",
        "A passive category keeps missing values from building their own axis; dropping reduces the number of "
        "individuals.", "Without a choice, the program stops and asks for a policy.", R_LRR),
    "estilo_categoria": _e("Shape, colour and size", "Look of each category's marker in the figures.",
                           "By default each legend group gets a shape and a colour.", "", ""),
    "modo_rotulo": _e("Label mode", "Automatic (by the criterion), always show or always hide the label.", "", "",
                      ""),
    "correcao": _e(
        "Inertia rate (raw, Benzécri or Greenacre)",
        "Chooses the rate shown in the axis labels, in the eigenvalue chart and in the explained variance. Raw "
        "inertia: λ divided by the sum of all eigenvalues. Benzécri: only axes with λ above 1/Q, with λ "
        "re-evaluated, divided by the sum of those re-evaluated values. Greenacre: the same re-evaluated λ, divided "
        "by the inertia of the off-diagonal blocks of the Burt table.",
        "Raw inertia badly underestimates the first axes, because the indicator table creates artificial "
        "dimensions; Benzécri tends to be optimistic; Greenacre lies in between and is the most used today. "
        "Coordinates, contributions and the clustering do not change: only the reported percentage does.",
        "Always state which rate was used. Specific MCA has no Greenacre adjusted inertia: the program uses the "
        "modified rate (with the mean eigenvalue as threshold) and warns you. The eigenvalue table shows all three.",
        R_GREEN),
    "n_eixos": _e("Number of axes", "How many axes appear in the tables.",
                  "Computations use every axis; this only limits the display.", "", ""),
    "plano": _e("Plane", "The two axes shown in the figures (e.g. 1 × 2, 3 × 4).", "", "", ""),
    "orientacao": _e("Axis orientation", "Fixes an axis' direction by the position of a reference category "
                     "(positive or negative side).", "The sign of axes is arbitrary; fixing it keeps the reading "
                     "stable across model versions.", "", R_LRR),
    "inverter": _e("Flip axis", "Changes the sign of every coordinate on the axis.",
                   "Changes no interpretation, only the side where each point appears.", "", ""),
    "criterio_rotulos": _e(
        "Label criterion",
        "Which categories get a label and full colour: above-average contribution on an axis of the plane "
        "(default), contribution to the plane, cos², |test value| ≥ 2, the top n, all or none.",
        "The others are faded or hidden.", "", R_LRR),
    "abaixo_criterio": _e("Below the criterion", "Fade or hide the categories that do not meet the criterion.", "",
                          "", ""),
    "ponderados": _e(
        "Weighted supplementary categories",
        "Table of weights (individuals × categories): each category is placed at the individuals' mean point, "
        "weighted by the weights, with a permutation test.", "", "", R_LRR),
    "individuos_sup": _e("Supplementary individuals", "File with other individuals (same variables), projected by "
                         "the transition formula.", "Unknown categories are ignored.", "", R_LRR),
    "n_perm": _e("Number of permutations", "How many permutations each test uses.",
                 "10,000 gives p-values stable to the third decimal.", "More permutations take longer.", R_GOOD),
    "seed": _e("Seed", "Seed of the random generator used in permutations.",
               "With the same seed, p-values repeat exactly.", "", ""),
    "preset": _e("Style", "Set of colours and shapes: 'Colours (default)' or 'Greyscale'.", "", "", ""),
    "fonte": _e("Font", "Figure font. DejaVu Serif ships with the program and gives identical figures on any "
                "system.", "", "", ""),
    "idioma_figuras": _e("Figure language", "Language of axis and legend text and decimal separator; may differ "
                         "from the interface language.", "", "", ""),
    "ajustar_rotulos": _e("Adjust labels", "Repositions labels to avoid overlaps (adjustText algorithm).",
                          "Labels dragged by hand stay where they were put. The figure appears at once and the labels "
                          "settle when the adjustment finishes; the result is kept for next time.",
                          "With many labels the adjustment takes a few seconds.", ""),
    "formato": _e("Table format", "Table of variables (categories as values) or complete disjunctive table (0/1, "
                  "one column per category).", "The format is detected automatically.", "", ""),
    "coluna_id": _e("Identifier column", "Column with each individual's name.", "", "", ""),
    "separador": _e("Separator", "How the names of 0/1 columns separate variable from category ('=', ':' or '_').",
                    "With '_', grouping is validated: in each block every row must sum to 1.", "", ""),
    "rotulos_individuos": _e(
        "Individual labels",
        ("Which individuals get a label in the individuals figures (cloud with the clusters, highlight figures "
         "and individuals with supplementary points)."),
        ("Automatic labels everyone up to 200 individuals. Above that, pick a criterion: the highlighted cluster, "
         "the typical ones (close to their cluster centre), the borderline ones (close to another cluster), the "
         "highest contribution or cos² in the plane, or only those picked by hand. Right-click a figure to change "
         "it alone."),
        "Labelling everyone in a large cloud hides the points: prefer a criterion and add individuals by hand.",
        "",
    ),
    "n_rotulos": _e(
        "How many individuals",
        "Number of labelled individuals per cluster (typical and borderline) or in total (highest contribution).",
        "Individuals at the same point share one label, so fewer labels than requested may appear.",
        "",
        "",
    ),
    "medida_rotulos": _e(
        "Measure for labelling",
        ("Contribution: how much the individual weighs in building the two axes of the plane. Quality (cos²): how "
         "well the plane represents the individual's position."),
        ("Contribution highlights those who define the axes; cos² highlights those well placed in the plane, even "
         "without weighing on the axes."),
        "",
        "",
    ),
    "coluna_rotulo": _e(
        "Label text",
        ("Text shown in each individual's label: the identifier or the value of a column of the file (for "
         "instance, a short name)."),
        ("A column with one value per row gets the 'ignored' role when the data are opened: it stays out of the "
         "analysis but can provide the label text."),
        "Empty values fall back to the identifier.",
        "",
    ),
    "tamanho_rotulo": _e(
        "Label size",
        "Font size, in points, of the individual labels.",
        "Labels of the other clusters in highlight figures are one point smaller.",
        "",
        "",
    ),
    "outras_classes": _e(
        "Labels of the other clusters",
        "In highlight figures, whether individuals of the other clusters are labelled too (in grey).",
        "Turn it off to keep only the names of the highlighted cluster.",
        "",
        "",
    ),
    "folhas_dendrograma": _e(
        "Dendrogram leaves",
        ("With up to 60 leaves, a large dendrogram shows only the last merges (each leaf is a group, with its "
         "number of individuals in parentheses). With all, each individual is a leaf, with its label text."),
        "The figure gets wider with many leaves.",
        "",
        "",
    ),
    "escolher_individuos": _e(
        "Pick individuals",
        "Searchable list of individuals, to force each label: always show or always hide.",
        ("Forced labels apply in any mode and in every individuals figure. In the 'only those picked by hand' "
         "mode, only those marked to show appear."),
        "",
        "",
    ),
    "recodificacao": _e(
        "Recoding",
        ("Changes, inside the project, the values of a variable: merge categories (give several the same new "
         "value), rename or treat as missing (empty new value)."),
        ("The analysis uses the new values; the data file stays as it was, and the recoding can be undone at any "
         "time. Category settings (label, colour, passive) apply to the new names."),
        ("Merge only categories with close meanings (for instance, neighbouring levels of a scale); merging for "
         "statistical convenience changes what the variable measures."),
        "",
    ),
    "categorias_raras": _e(
        "Rare categories",
        "Active categories with fewer than 5% of individuals.",
        ("In MCA, the weight of a category on the axes grows when it is rare: a category with few individuals can "
         "define an axis on its own. Making it passive (specific MCA) keeps it in the figure without building the "
         "axes; merging it with a neighbour of the same variable reduces the problem."),
        "The 5% limit is a usual reference, not a rule: in small samples, look at the absolute count too.",
        "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010.",
    ),
    "construtor_figuras": _e(
        "Added figures",
        ("Besides the default figures, you can add the cloud of categories or of individuals in other planes (for "
         "instance, axes 1 × 3 or 2 × 3), individuals by category of a variable, with ellipses, and categories "
         "with trajectories or bootstrap ellipses."),
        ("Added figures go into the tabs, into Export everything and into the project file. A default figure can "
         "be hidden, and its options (plane, title, size) change for it alone."),
        "",
        "",
    ),
    "subnuvens": _e(
        "Individuals by category",
        ("Splits the cloud of individuals by the categories of a variable (active, supplementary or outside the "
         "analysis) and shows the mean point of each subcloud. A numeric variable colours the points on a scale."),
        ("Distant mean points and barely overlapping ellipses indicate that the variable is associated with the "
         "plane. The variable does not need to be in the analysis: this is the structured reading of the cloud."),
        "With few individuals in a category, the ellipse is unstable.",
        "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010.",
    ),
    "elipses": _e(
        "Subcloud ellipses",
        ("Concentration ellipse: centred on the mean point of the subcloud, with half-axes equal to twice the "
         "standard deviation along each principal direction (κ = 2); it summarises the spread. Confidence "
         "ellipse: the 95% region for the mean point; it shrinks with the count."),
        ("Use the concentration ellipse to compare the extent of the subclouds and the confidence ellipse to "
         "judge whether the mean points differ."),
        ("The confidence ellipse assumes a normal approximation of the mean point: with few individuals, read it "
         "with care."),
        "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010.",
    ),
    "trajetorias": _e(
        "Trajectories",
        ("Joins the categories of an ordinal variable in the order of the scale (for instance, low → middle → "
         "high income)."),
        ("A trajectory that moves in one direction shows that the axis follows the scale; bends or turns show "
         "that the relation is not linear (Guttman effect)."),
        "Check the order of the categories: alphabetical order is not always the order of the scale.",
        "",
    ),
    "bootstrap_categorias": _e(
        "Bootstrap of categories",
        ("Resamples the individuals with replacement (500 replicates) and repositions each active category as the "
         "mean point of its individuals in the replicate, without redoing the MCA (partial bootstrap). The "
         "ellipse contains 95% of the replicates."),
        ("Small ellipses indicate categories with a stable position; large or overlapping ellipses call for "
         "caution in the interpretation, which is common in small samples."),
        "Replicates use the project seed, so the figure comes out the same each time.",
        ("Lebart, L. Which bootstrap for principal axes methods? In: Selected Contributions in Data Analysis and "
         "Classification. Springer, 2007."),
    ),
    "relatorio": _e(
        "Report and assisted reading",
        ("Builds a methods text from the project (data, type of MCA, inertia rates, interpretation criterion, "
         "clustering, supplementary elements, tests and reproducibility) and a draft reading of the axes (the "
         "above-average contributing categories on each side) and of the clusters (the over-represented "
         "categories)."),
        ("The methods text can go into the paper almost as it is; the assisted reading is a starting point: "
         "naming the axes and clusters calls for knowledge of the field."),
        "Check the cited numbers against the tables before using the text.",
        "",
    ),
    "metodo_cah": _e(
        "Clustering method",
        ("Ward with every individual: the tree is built individual by individual (it keeps the distances between "
         "all pairs, which weighs with many individuals). Mixed: k-means first gathers the individuals into 300 "
         "groups and Ward's tree is built on the groups; memory then depends on the number of groups."),
        ("Up to a few thousand individuals, use Ward with everyone (automatic does so up to 8,000). Mixed gives "
         "very similar clusters in a fraction of the time and memory; the dendrogram shows the groups as leaves."),
        "Mixed depends on the k-means seed (the project's), so the result is reproducible.",
        "Lebart, L.; Morineau, A.; Piron, M. Statistique exploratoire multidimensionnelle. Dunod, 1995.",
    ),
}
