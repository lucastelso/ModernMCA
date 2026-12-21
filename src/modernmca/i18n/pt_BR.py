"""Catálogo em português do Brasil."""

TEXTOS: dict[str, str] = {
    # ------------------------------------------------------------------ avisos do núcleo
    "aviso.linhas_excluidas": "{n} indivíduo(s) excluído(s) da análise por valor faltante: {linhas}.",
    "aviso.faltantes_categoria": "Variável '{variavel}': {n} valor(es) faltante(s) agrupado(s) na categoria '{rotulo}'.",
    "aviso.faltantes_passiva": (
        "Variável '{variavel}': {n} valor(es) faltante(s) na categoria passiva '{rotulo}' (ACM específica)."),
    "aviso.variavel_constante": "Variável(is) com uma só categoria excluída(s) da análise: {variaveis}.",
    "aviso.coluna_vazia": "Coluna(s) sem nenhum indivíduo retirada(s): {colunas}.",
    "aviso.linhas_sem_categoria": "Variável '{variavel}': {n} indivíduo(s) sem categoria marcada (tratado como faltante).",
    "aviso.binaria_como_variaveis": (
        "A tabela só tem 0 e 1, mas estas colunas não formam blocos de uma variável (soma 1 por linha): {colunas}. "
        "Ela foi lida como tabela de variáveis."),
    "aviso.passiva_desconhecida": "Categoria(s) passiva(s) inexistente(s), ignorada(s): {categorias}.",
    "aviso.greenacre_especifica": (
        "A inércia ajustada de Greenacre não se aplica à ACM específica; usam-se as taxas modificadas (limiar: média "
        "dos autovalores)."),
    "aviso.sem_taxa_modificada": "Nenhum autovalor acima do limiar: as taxas de inércia são as brutas.",
    "aviso.suplementar_sem_linhas": "Tabela '{tabela}': {n} indivíduo(s) do modelo sem linha (tratados como faltantes): {linhas}.",
    "aviso.pesos_faltantes": "{n} peso(s) faltante(s) tratado(s) como zero.",
    "aviso.categoria_desconhecida": "Categoria(s) que não existem no modelo, ignoradas na projeção: {categorias}.",
    "aviso.faltantes_ignorados": "{n} valor(es) faltante(s) ignorado(s) na projeção dos indivíduos suplementares.",
    "aviso.consolidacao_sem_convergir": "A consolidação das classes não se estabilizou em {max_iter} passos.",
    "aviso.classe_esvaziada": "A consolidação esvaziou classe(s): de {antes} para {depois} classes.",
    "aviso.associacao_degenerada": "'{a}' × '{b}': uma das variáveis tem uma só categoria; o teste não se aplica.",
    "aviso.redundancia": (
        "As variáveis ativas '{a}' e '{b}' estão fortemente associadas (V de Cramér = {v} > {limiar}): elas podem "
        "medir quase a mesma coisa e pesar em dobro nos eixos."),
    # ------------------------------------------------------------------ erros do núcleo
    "erro.politica_faltantes": "Política de faltantes desconhecida: '{politica}' (válidas: {validas}).",
    "erro.faltantes": (
        "Há valores faltantes em: {variaveis}. Escolha uma política: categoria passiva, categoria 'ND' ou exclusão "
        "da linha."),
    "erro.encoding": "Não foi possível ler o arquivo '{arquivo}' (codificação de caracteres desconhecida).",
    "erro.separador": "Separador desconhecido: '{separador}' (válidos: {validos}).",
    "erro.coluna_sem_separador": "A coluna '{coluna}' não tem o separador '{separador}'.",
    "erro.bloco_invalido": "Variável '{variavel}': há indivíduos com mais de uma categoria marcada.",
    "erro.posicao_separador": "Posição do separador desconhecida: '{posicao}'.",
    "erro.agrupamento": "Não foi possível agrupar estas colunas em variáveis (soma 1 por linha): {colunas}.",
    "erro.coluna_inexistente": "A coluna '{coluna}' não existe na tabela.",
    "erro.id_duplicado": "A coluna de identificação '{coluna}' tem valores repetidos: {valores}.",
    "erro.nao_binaria": "A tabela disjuntiva só pode ter 0 e 1 (sem células vazias).",
    "erro.formato": "Formato desconhecido: '{formato}'.",
    "erro.entrada_2d": "A entrada precisa ser uma tabela (2 dimensões); recebido: {formato}.",
    "erro.correcao": "Correção desconhecida: '{correcao}' (válidas: {validas}).",
    "erro.bloco_difuso_negativo": "O bloco difuso '{bloco}' tem valores negativos ou faltantes.",
    "erro.bloco_difuso_soma": "As linhas do bloco difuso '{bloco}' precisam somar 1.",
    "erro.poucas_variaveis": "A ACM precisa de ao menos 2 variáveis ativas com mais de uma categoria (há {q}).",
    "erro.poucos_individuos": "São necessários ao menos 2 indivíduos (há {n}).",
    "erro.sem_ativas": "Todas as categorias estão passivas.",
    "erro.massa_nula": "Há linha ou coluna sem nenhuma marcação na tabela disjuntiva.",
    "erro.sem_eixos": "A nuvem não tem nenhum eixo com inércia positiva.",
    "erro.categoria_inexistente": "A categoria '{categoria}' não existe no modelo.",
    "erro.eixo_inexistente": "O eixo {eixo} não existe (o modelo tem {n} eixos).",
    "erro.nao_ajustado": "O modelo ainda não foi ajustado.",
    "erro.indice_suplementar": "Nenhum indivíduo do modelo aparece na tabela '{tabela}'.",
    "erro.sem_categorias_suplementares": "Nenhuma categoria suplementar para projetar.",
    "erro.pesos_negativos": "Os pesos dos suplementares ponderados não podem ser negativos.",
    "erro.transform_difusa": "A projeção de indivíduos suplementares não está disponível na codificação difusa.",
    "erro.colunas_transform": "A tabela dos indivíduos suplementares precisa ter {esperadas} colunas.",
    "erro.variaveis_ausentes": "Faltam variáveis do modelo na tabela: {variaveis}.",
    "erro.n_classes": "Número de classes inválido: {k} (entre 1 e {n}).",
}
