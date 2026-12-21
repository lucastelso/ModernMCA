"""English catalogue."""

TEXTOS: dict[str, str] = {
    # ------------------------------------------------------------------ core warnings
    "aviso.linhas_excluidas": "{n} individual(s) excluded from the analysis because of missing values: {linhas}.",
    "aviso.faltantes_categoria": "Variable '{variavel}': {n} missing value(s) grouped into the category '{rotulo}'.",
    "aviso.faltantes_passiva": (
        "Variable '{variavel}': {n} missing value(s) in the passive category '{rotulo}' (specific MCA)."),
    "aviso.variavel_constante": "Variable(s) with a single category excluded from the analysis: {variaveis}.",
    "aviso.coluna_vazia": "Column(s) with no individuals removed: {colunas}.",
    "aviso.linhas_sem_categoria": "Variable '{variavel}': {n} individual(s) with no category marked (treated as missing).",
    "aviso.binaria_como_variaveis": (
        "The table holds only 0 and 1, but these columns do not form blocks of one variable (row sum 1): {colunas}. "
        "It was read as a table of variables."),
    "aviso.passiva_desconhecida": "Unknown passive category(ies), ignored: {categorias}.",
    "aviso.greenacre_especifica": (
        "Greenacre's adjusted inertia does not apply to specific MCA; modified rates are used instead (threshold: "
        "mean eigenvalue)."),
    "aviso.sem_taxa_modificada": "No eigenvalue above the threshold: raw inertia rates are used.",
    "aviso.suplementar_sem_linhas": "Table '{tabela}': {n} individual(s) of the model have no row (treated as missing): {linhas}.",
    "aviso.pesos_faltantes": "{n} missing weight(s) treated as zero.",
    "aviso.categoria_desconhecida": "Category(ies) not in the model, ignored in the projection: {categorias}.",
    "aviso.faltantes_ignorados": "{n} missing value(s) ignored when projecting supplementary individuals.",
    "aviso.consolidacao_sem_convergir": "Cluster consolidation did not stabilise within {max_iter} steps.",
    "aviso.classe_esvaziada": "Consolidation emptied cluster(s): from {antes} to {depois} clusters.",
    "aviso.associacao_degenerada": "'{a}' × '{b}': one of the variables has a single category; the test does not apply.",
    "aviso.redundancia": (
        "The active variables '{a}' and '{b}' are strongly associated (Cramér's V = {v} > {limiar}): they may "
        "measure almost the same thing and count twice in the axes."),
    # ------------------------------------------------------------------ core errors
    "erro.politica_faltantes": "Unknown missing-value policy: '{politica}' (valid: {validas}).",
    "erro.faltantes": (
        "There are missing values in: {variaveis}. Choose a policy: passive category, 'ND' category or dropping "
        "the row."),
    "erro.encoding": "Could not read the file '{arquivo}' (unknown character encoding).",
    "erro.separador": "Unknown separator: '{separador}' (valid: {validos}).",
    "erro.coluna_sem_separador": "Column '{coluna}' does not contain the separator '{separador}'.",
    "erro.bloco_invalido": "Variable '{variavel}': some individuals have more than one category marked.",
    "erro.posicao_separador": "Unknown separator position: '{posicao}'.",
    "erro.agrupamento": "These columns could not be grouped into variables (row sum 1): {colunas}.",
    "erro.coluna_inexistente": "Column '{coluna}' is not in the table.",
    "erro.id_duplicado": "The identifier column '{coluna}' has repeated values: {valores}.",
    "erro.nao_binaria": "A complete disjunctive table may only hold 0 and 1 (no empty cells).",
    "erro.formato": "Unknown format: '{formato}'.",
    "erro.entrada_2d": "The input must be a table (2 dimensions); got: {formato}.",
    "erro.correcao": "Unknown correction: '{correcao}' (valid: {validas}).",
    "erro.bloco_difuso_negativo": "The fuzzy block '{bloco}' has negative or missing values.",
    "erro.bloco_difuso_soma": "The rows of the fuzzy block '{bloco}' must sum to 1.",
    "erro.poucas_variaveis": "MCA needs at least 2 active variables with more than one category (there are {q}).",
    "erro.poucos_individuos": "At least 2 individuals are needed (there are {n}).",
    "erro.sem_ativas": "All categories are passive.",
    "erro.massa_nula": "A row or column of the disjunctive table has no marks.",
    "erro.sem_eixos": "The cloud has no axis with positive inertia.",
    "erro.categoria_inexistente": "Category '{categoria}' is not in the model.",
    "erro.eixo_inexistente": "Axis {eixo} does not exist (the model has {n} axes).",
    "erro.nao_ajustado": "The model has not been fitted yet.",
    "erro.indice_suplementar": "No individual of the model appears in the table '{tabela}'.",
    "erro.sem_categorias_suplementares": "No supplementary category to project.",
    "erro.pesos_negativos": "Weights of weighted supplementary categories cannot be negative.",
    "erro.transform_difusa": "Projecting supplementary individuals is not available with fuzzy coding.",
    "erro.colunas_transform": "The table of supplementary individuals must have {esperadas} columns.",
    "erro.variaveis_ausentes": "Model variables missing from the table: {variaveis}.",
    "erro.n_classes": "Invalid number of clusters: {k} (between 1 and {n}).",
}
