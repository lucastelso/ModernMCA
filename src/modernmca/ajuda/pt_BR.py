"""Textos do botão "?" em português."""

R_BUSSAB = "Bussab, W. O.; Morettin, P. A. Estatística básica. 9. ed. São Paulo: Saraiva, 2017."
R_GOOD = "Good, P. Permutation, parametric and bootstrap tests of hypotheses. 3. ed. New York: Springer, 2005."
R_CRAMER = "Cramér, H. Mathematical methods of statistics. Princeton: Princeton University Press, 1946."
R_COHEN = "Cohen, J. Statistical power analysis for the behavioral sciences. 2. ed. Hillsdale: Erlbaum, 1988."
R_KW = ("Kruskal, W. H.; Wallis, W. A. Use of ranks in one-criterion variance analysis. Journal of the American "
        "Statistical Association, v. 47, p. 583–621, 1952.")
R_LRR = "Le Roux, B.; Rouanet, H. Multiple correspondence analysis. Thousand Oaks: Sage, 2010."
R_GREEN = "Greenacre, M. Correspondence analysis in practice. 3. ed. Boca Raton: Chapman & Hall/CRC, 2017."
R_WARD = ("Ward Junior, J. H. Hierarchical grouping to optimize an objective function. Journal of the American "
          "Statistical Association, v. 58, p. 236–244, 1963.")
R_RV = ("Robert, P.; Escoufier, Y. A unifying tool for linear multivariate statistical methods: the RV-coefficient. "
        "Applied Statistics, v. 25, p. 257–265, 1976.")
R_LEBART = "Lebart, L.; Morineau, A.; Piron, M. Statistique exploratoire multidimensionnelle. Paris: Dunod, 1995."
R_AGRESTI = "Agresti, A. An introduction to categorical data analysis. 3. ed. Hoboken: Wiley, 2019."


def _e(titulo, mede, leitura, cuidados="", ref=""):
    return {"titulo": titulo, "mede": mede, "leitura": leitura, "cuidados": cuidados, "ref": ref}


AJUDA = {
    # ------------------------------------------------------------------ inércia e eixos
    "autovalor": _e(
        "Autovalor (inércia do eixo)",
        "A inércia total mede o quanto os perfis dos indivíduos se afastam do perfil médio. Cada eixo resume uma "
        "parte dessa inércia, e o autovalor λ é o tamanho dessa parte.",
        "Os eixos vêm em ordem decrescente de autovalor. Na ACM, só os eixos com λ acima de 1/Q (Q = nº de variáveis "
        "ativas) resumem mais do que uma variável média e costumam ser interpretados.",
        "A inércia bruta da ACM subestima a importância dos primeiros eixos; para ler a parcela de cada eixo, use as "
        "taxas corrigidas (Benzécri ou Greenacre).", R_GREEN),
    "pct_bruto": _e(
        "% da inércia (bruta)", "Parcela da inércia total que cada eixo resume, sem correção.",
        "Some os eixos para saber quanto um plano resume.",
        "Na ACM essas porcentagens são sempre baixas, porque a codificação disjuntiva cria dimensões artificiais; "
        "não leia um valor baixo como sinal de um eixo pouco importante.", R_GREEN),
    "pct_benzecri": _e(
        "Taxa modificada (Benzécri)",
        "Recalcula a parcela de cada eixo considerando só os eixos com λ acima do limiar (1/Q; na ACM específica, a "
        "média dos autovalores), com pseudoautovalores [Q/(Q−1)·(λ − limiar)]².",
        "Pode ser lida como a porcentagem da estrutura relevante resumida por cada eixo; as taxas somam 100%.",
        "É otimista: tende a dar aos primeiros eixos uma parcela maior que a de Greenacre.",
        "Benzécri, J.-P. Sur le calcul des taux d'inertie dans l'analyse d'un questionnaire. Les Cahiers de "
        "l'Analyse des Données, v. 4, p. 377–378, 1979."),
    "pct_greenacre": _e(
        "Inércia corrigida (Greenacre)",
        "Divide os pseudoautovalores de Benzécri pela inércia ajustada da tabela de Burt sem os blocos diagonais, "
        "que só repetem cada variável consigo mesma.",
        "É a medida mais conservadora: as taxas não somam 100%, e a soma indica quanto da associação entre as "
        "variáveis os eixos considerados captam.",
        "Não se aplica à ACM específica nem à codificação difusa; nesses casos o programa usa outra taxa e avisa.",
        R_GREEN),
    "benzecri_greenacre": _e(
        "Benzécri × Greenacre",
        "As duas correções tiram da inércia da ACM a parte artificial criada pela codificação disjuntiva.",
        "Benzécri distribui 100% entre os eixos acima do limiar; Greenacre compara com a inércia das associações "
        "entre pares de variáveis e por isso dá valores menores. Use uma delas de forma consistente no texto.",
        "O rótulo dos eixos nas figuras indica a correção em uso.", R_GREEN),
    # ------------------------------------------------------------------ categorias e indivíduos
    "coordenada": _e(
        "Coordenada",
        "Posição de uma categoria ou de um indivíduo ao longo de um eixo.",
        "O sinal é convencional (pode ser invertido): o que importa é a oposição entre os dois lados do centro e a "
        "distância ao centro. Categorias próximas no plano tendem a aparecer nos mesmos indivíduos.",
        "A proximidade entre uma categoria e um indivíduo no mesmo gráfico não tem leitura direta; compare categorias "
        "com categorias e indivíduos com indivíduos.", R_LRR),
    "contribuicao": _e(
        "Contribuição",
        "Quanto cada categoria (ou indivíduo) pesa na definição de um eixo, em % da inércia do eixo.",
        "As categorias com contribuição acima da média (100/K, K = nº de categorias ativas) são as que dão sentido "
        "ao eixo; leia-as dos dois lados do centro.",
        "Categorias raras podem ter contribuição alta com poucos casos; confira o efetivo (n).", R_LRR),
    "cos2": _e(
        "cos² (qualidade de representação)",
        "Parcela da distância de um ponto ao centro que o eixo (ou o plano, somando os dois eixos) reproduz.",
        "Perto de 1: o ponto está bem representado e a sua posição no gráfico é confiável; perto de 0: o ponto se "
        "afasta do centro sobretudo em outros eixos.",
        "Um cos² baixo não diminui a importância do ponto; só indica que o plano não o mostra bem.", R_LRR),
    "v_teste": _e(
        "Valor-teste",
        "Indica se a posição média de uma categoria (ou de um grupo de indivíduos) se afasta do centro mais do que "
        "um grupo do mesmo tamanho sorteado ao acaso.",
        "Em valor absoluto, acima de 2 corresponde aproximadamente a p < 0,05; o sinal indica o lado do eixo. Na "
        "caracterização das classes, compara a presença de uma categoria na classe com a presença no total.",
        "É uma referência descritiva, não um teste formal: com muitas categorias, alguns valores passam de 2 por acaso.",
        R_LEBART),
    "massa": _e(
        "Massa (peso)",
        "Peso de cada ponto no cálculo dos eixos: para uma categoria, a sua frequência relativa dividida por Q; para "
        "um indivíduo, 1/N.",
        "Categorias frequentes pesam mais; por isso ficam mais perto do centro.", "", R_GREEN),
    "dist_centro": _e(
        "Distância ao centro",
        "Distância do ponto ao centro da nuvem, considerando todos os eixos.",
        "Na ACM padrão, para uma categoria vale √(1/f − 1), com f a sua frequência relativa: categorias raras ficam "
        "longe do centro.", "", R_LRR),
    "eta2": _e(
        "η² (razão de correlação)",
        "Parcela da variância das coordenadas dos indivíduos num eixo explicada pelas categorias de uma variável.",
        "Vai de 0 a 1: quanto maior, mais a variável separa os indivíduos ao longo do eixo. Na ACM padrão, a soma dos "
        "η² das variáveis é Q·λ.", "", R_LRR),
    "ponto_medio": _e(
        "Ponto médio",
        "Média das coordenadas dos indivíduos que possuem a categoria (escala da nuvem dos indivíduos).",
        "Dividido por √λ, dá a coordenada da categoria na escala das categorias ativas.", "", R_LRR),
    "passiva": _e(
        "Categoria passiva (ACM específica)",
        "Uma categoria passiva não participa da construção dos eixos, mas continua na tabela: as frequências e Q são "
        "os da tabela completa.",
        "Use para categorias pouco informativas, como faltantes ou 'outros', que de outro modo atrairiam um eixo. A "
        "categoria passiva aparece como suplementar.",
        "As taxas modificadas usam como limiar a média dos autovalores; a inércia de Greenacre não se aplica.", R_LRR),
    "especifica": _e(
        "ACM específica",
        "Variante da ACM em que algumas categorias (passivas) ficam fora do cálculo dos eixos.",
        "Sem categorias passivas, o resultado é idêntico ao da ACM padrão.", "", R_LRR),
    # ------------------------------------------------------------------ suplementares
    "suplementares": _e(
        "Elementos suplementares",
        "Categorias, grupos ou indivíduos projetados no espaço já construído, sem influir nos eixos.",
        "Servem para ver se uma informação externa acompanha o espaço. O valor-teste ou o p-valor por permutação "
        "indicam se a posição se afasta do centro mais do que o acaso explicaria.", "", R_LRR),
    "distancia_plano": _e(
        "Distância no plano",
        "Distância da categoria suplementar ponderada à origem, nos eixos considerados.",
        "Quanto maior, mais o perfil dessa categoria se diferencia do perfil médio.", "", R_LRR),
    "p_permutacao_plano": _e(
        "p-valor por permutação (plano)",
        "Proporção das permutações em que a categoria ponderada ficou tão longe do centro quanto a observada.",
        "Os pesos de cada indivíduo são embaralhados entre os indivíduos milhares de vezes; p < 0,05 indica um "
        "afastamento que o acaso dificilmente produziria.", "", R_GOOD),
    "p_permutacao_eixo": _e(
        "p-valor por permutação (eixo)",
        "Como o p-valor do plano, mas para a coordenada em um só eixo (em valor absoluto).",
        "Indica em qual eixo o afastamento é mais nítido.", "", R_GOOD),
    # ------------------------------------------------------------------ testes de associação
    "teste_associacao": _e(
        "Teste de associação (χ², permutação e V de Cramér)",
        "Verifica se duas variáveis categóricas estão associadas, comparando a tabela cruzada observada com a "
        "esperada sem relação entre elas.",
        "Leia juntos o p-valor (o acaso explica o resultado?) e o V de Cramér (a associação é forte?).",
        "Os pares com valor faltante saem do teste.", R_BUSSAB),
    "chi2": _e(
        "Qui-quadrado (χ²)",
        "Afastamento entre a tabela cruzada observada e a esperada se as variáveis fossem independentes.",
        "Quanto maior, maior o afastamento; não leia sozinho: o valor depende do tamanho da tabela e do número de "
        "casos.",
        "Nas tabelas 2×2 o χ² recebe a correção de continuidade de Yates (o V de Cramér não).", R_BUSSAB),
    "gl": _e(
        "Graus de liberdade", "(linhas − 1) × (colunas − 1) da tabela cruzada.",
        "Usados pelo p-valor assintótico.", "", R_BUSSAB),
    "p_assintotico": _e(
        "p-valor assintótico",
        "Probabilidade de um resultado ao menos tão extremo quanto o observado se não houvesse relação, pela "
        "aproximação da distribuição teórica.",
        "Abaixo de 0,05: significativo; entre 0,05 e 0,10: indício a ler com cautela.",
        "A aproximação pede frequências esperadas grandes; com caselas pequenas, prefira o p-valor por permutação.",
        R_BUSSAB),
    "p_permutacao": _e(
        "p-valor por permutação",
        "Proporção das permutações em que apareceu uma estatística ao menos tão extrema quanto a observada: (nº de "
        "permutações ≥ observado + 1) / (nº de permutações + 1).",
        "Abaixo de 0,05: o acaso dificilmente explica o resultado; entre 0,05 e 0,10: indício.",
        "Com poucos casos, um p-valor alto não prova que a relação não existe; só indica que os dados não bastam "
        "para afirmá-la.", R_GOOD),
    "teste_permutacao": _e(
        "Teste de permutação",
        "Embaralha os valores de uma das variáveis entre os indivíduos milhares de vezes, o que desfaz qualquer "
        "relação real, e conta em que proporção das vezes aparece um resultado tão forte quanto o observado.",
        "Dispensa as aproximações que exigem amostras grandes. Com a mesma semente, o resultado se repete.",
        "O p-valor tem uma pequena variação conforme o número de permutações.", R_GOOD),
    "V_Cramer": _e(
        "V de Cramér",
        "Intensidade da associação entre duas variáveis categóricas, de 0 (nenhuma) a 1 (uma determina a outra).",
        "Como referência: cerca de 0,1, fraca; 0,3, moderada; 0,5 ou mais, forte.",
        "Os limites convencionais valem para tabelas pequenas; em tabelas com muitas linhas e colunas, leia com "
        "cautela.", f"{R_CRAMER} {R_COHEN}"),
    "pct_esperadas_menor_5": _e(
        "% de caselas com frequência esperada < 5",
        "Parcela das caselas da tabela cruzada cuja frequência esperada sob independência é menor que 5.",
        "Acima de 20%, a aproximação do p-valor assintótico fica duvidosa: use o p-valor por permutação.", "",
        R_AGRESTI),
    "residuo": _e(
        "Resíduo padronizado ajustado",
        "Diferença entre o observado e o esperado numa casela, em unidades de desvio-padrão.",
        "Acima de 2 (em valor absoluto): a casela tem mais (positivo) ou menos (negativo) casos do que o esperado "
        "sem relação. Mostra onde está a associação.", "Com muitas caselas, alguns resíduos passam de 2 por acaso.",
        R_AGRESTI),
    "tabela": _e("Tabela cruzada", "Contagens de cada combinação de categorias das duas variáveis.",
                 "Leia junto com os resíduos para ver onde está a associação.", "", R_BUSSAB),
    "matriz_associacoes": _e(
        "Matriz de associações",
        "O teste de associação para todos os pares de variáveis.",
        "Serve para verificar redundâncias antes da ACM: duas variáveis ativas muito associadas (V acima do limiar) "
        "medem quase a mesma coisa e pesam em dobro nos eixos.", "", R_BUSSAB),
    "limiar_redundancia": _e(
        "Limiar de redundância", "V de Cramér acima do qual o programa avisa que duas variáveis ativas são redundantes.",
        "O aviso não impede a análise; pode motivar uma variante de robustez sem uma das variáveis.", "", R_COHEN),
    "teste_circularidade": _e(
        "Teste de circularidade",
        "Associação entre a classe e uma variável ativa com a variável dentro e fora do modelo (a ACM e a CAH são "
        "refeitas sem ela).",
        "Se a associação só aparece quando a variável ajuda a construir o espaço, ela é em parte circular: as "
        "classes foram formadas também por essa variável.", "", R_LRR),
    "teste_kruskal": _e(
        "Teste de Kruskal-Wallis (H)",
        "Compara uma variável numérica entre três ou mais grupos usando só a ordem dos valores.",
        "Quanto maior o H, mais os grupos diferem; o p-valor tem a leitura habitual.",
        "É adequado a grupos pequenos e distribuições assimétricas.", R_KW),
    "H": _e("H de Kruskal-Wallis", "Estatística do teste de Kruskal-Wallis, a partir das médias dos postos de cada "
            "grupo.", "Quanto maior, mais os grupos diferem.", "", R_KW),
    "teste_correlacao": _e(
        "Correlação com os eixos",
        "Correlação de Pearson e de Spearman entre uma variável numérica suplementar e as coordenadas dos indivíduos.",
        "Mostra se a variável cresce ao longo de um eixo.", "", R_BUSSAB),
    "pearson_r": _e(
        "Correlação de Pearson (r)", "O quanto duas quantidades variam juntas, de −1 a 1.",
        "Perto de 1: crescem juntas; perto de −1: uma cresce quando a outra diminui; perto de 0: sem relação linear.",
        "Sensível a casos extremos.", R_BUSSAB),
    "spearman_rho": _e(
        "Correlação de Spearman (ρ)", "Como a de Pearson, mas calculada sobre a ordem dos valores.",
        "Mesma leitura de r; menos sensível a casos extremos e a relações não lineares que mantêm a ordem.", "",
        R_BUSSAB),
    # ------------------------------------------------------------------ classificação
    "cah": _e(
        "Classificação hierárquica ascendente (Ward)",
        "Agrupa os indivíduos pelas suas posições no espaço: começa com cada um isolado e une, passo a passo, os dois "
        "grupos cuja fusão menos aumenta a dispersão interna.",
        "O número de classes costuma ser escolhido antes da fusão que provoca o maior salto.",
        "As classes dependem dos eixos usados; confira a estabilidade nas variantes de robustez.", R_WARD),
    "altura": _e(
        "Altura e ganho de inércia da fusão",
        "Altura de Ward de cada fusão; o ganho de inércia é h²/(2N), a dispersão que a fusão acrescenta.",
        "Os ganhos somam a inércia total dos eixos usados; fusões caras indicam grupos bem separados.", "", R_WARD),
    "salto": _e(
        "Salto",
        "Diferença de altura entre a fusão que leva de k para k−1 classes e a anterior.",
        "O maior salto sugere o número de classes (k sugerido); a escolha final é do pesquisador.", "", R_WARD),
    "k": _e("Número de classes (k)", "Número de classes em que a árvore é cortada.",
            "0 usa o k sugerido pelo maior salto.", "", R_WARD),
    "n_eixos_cah": _e(
        "Eixos da classificação",
        "Quantos eixos (coordenadas dos indivíduos) entram na classificação.",
        "0 usa os eixos com λ acima do limiar (1/Q). Usar só os eixos interpretados dá classes que correspondem ao "
        "que se lê no plano.", "", R_LRR),
    "consolidar": _e(
        "Consolidação",
        "Depois do corte, cada indivíduo passa à classe de centro mais próximo, até nenhum mudar (k-médias a partir "
        "das classes da árvore).",
        "Melhora a homogeneidade das classes; a parcela de inércia entre classes não diminui.", "", R_LEBART),
    "cah_resumo": _e(
        "Resumo da classificação",
        "Eixos usados, % da inércia entre as classes, k sugerido, efetivo de cada classe e as últimas alturas.",
        "A % de inércia entre classes mede o quanto as classes se distinguem: quanto maior, mais diferentes entre si "
        "e mais homogêneas por dentro.", "", R_WARD),
    "classe": _e("Classe", "Classe da CAH (número e nome).",
                 "Os números são arbitrários; nomes e ordem podem ser trocados no painel Classificação.", "", R_WARD),
    "nomes_classes": _e("Nomes e ordem das classes", "Número de exibição e nome de cada classe.",
                        "Não muda o resultado, só a apresentação.", "", ""),
    "contornos": _e("Contornos", "Curva fechada em volta dos indivíduos de cada classe no plano.",
                    "Mostra a extensão de cada classe; classes podem se sobrepor no plano se forem separadas em outros "
                    "eixos.", "", ""),
    "pct_na_classe": _e("% na classe", "Parcela dos indivíduos da classe que têm a categoria.",
                        "Compare com a % geral: a diferença é o que o valor-teste avalia.", "", R_LEBART),
    "pct_geral": _e("% geral", "Parcela de todos os indivíduos que têm a categoria.", "", "", R_LEBART),
    "p_valor": _e("p-valor hipergeométrico", "Probabilidade exata (unilateral) de uma presença tão alta (ou baixa) "
                  "da categoria na classe se a classe fosse sorteada ao acaso.", "Mesma leitura dos demais p-valores.",
                  "", R_LEBART),
    "razao": _e(
        "Típicos e desviantes",
        "Distância de cada indivíduo ao centro da sua classe e ao centro da classe mais próxima; a razão divide uma "
        "pela outra.",
        "Razão perto de 0: indivíduo típico; perto de 1 ou acima: indivíduo na fronteira entre classes.", "",
        R_LEBART),
    "contagem": _e("Contagem", "Número de indivíduos de cada classe em cada categoria.", "", "", ""),
    # ------------------------------------------------------------------ robustez
    "teste_robustez": _e(
        "Robustez (uma variável retirada de cada vez)",
        "Refaz a ACM e a CAH sem cada variável ativa e compara com o modelo completo.",
        "RV perto de 1 e alta % de indivíduos na mesma classe indicam um espaço que não depende de uma só variável.",
        "", R_RV),
    "RV": _e("Coeficiente RV", "Semelhança entre duas configurações dos mesmos indivíduos num plano, de 0 a 1, "
             "indiferente a rotações.", "Quanto mais perto de 1, mais as posições relativas coincidem.", "", R_RV),
    "procrustes": _e("Similaridade de Procrustes", "1 menos a disparidade depois de ajustar uma configuração à outra "
                     "(translação, rotação e escala).", "Perto de 1: configurações quase iguais.", "", R_RV),
    "pct_mesma_classe": _e("% na mesma classe", "Parcela dos indivíduos que ficam na mesma classe, depois de parear "
                           "as classes das duas partições pela maior sobreposição.", "Perto de 100%: tipologia estável.",
                           "", R_WARD),
    "mudam": _e("Indivíduos que mudam", "Os indivíduos que mudam de classe na variante (classe original → classe "
                "pareada).", "", "", ""),
    # ------------------------------------------------------------------ identificadores
    "variavel": _e("Variável", "Variável da tabela de dados.", "", "", ""),
    "categoria": _e("Categoria", "Categoria, no formato variável_categoria.", "", "", ""),
    "rotulo": _e("Rótulo", "Texto exibido nas figuras e tabelas.", "Pode ser editado no painel Categorias.", "", ""),
    "n": _e("Efetivo (n)", "Número de indivíduos (ou soma dos pesos) da linha.",
            "Categorias com poucos casos pedem cautela na interpretação.", "", ""),
    "tipo": _e("Tipo", "Se a variável é ativa (constrói os eixos) ou suplementar.", "", "", ""),
    # ------------------------------------------------------------------ parâmetros
    "papel": _e(
        "Papel da variável",
        "Ativa: constrói os eixos. Suplementar: é projetada depois, sem influir. Numérica: entra nos testes de "
        "Kruskal-Wallis e de correlação. Ignorada: fica de fora.", "", "", R_LRR),
    "grupo": _e("Grupo de legenda", "Nome que reúne variáveis na legenda das figuras (mesma forma e cor).",
                "Por padrão, cada variável é o seu próprio grupo.", "", ""),
    "faltantes": _e(
        "Valores faltantes",
        "O que fazer com as células vazias: categoria passiva (ACM específica), categoria 'ND' (ativa) ou excluir a "
        "linha.",
        "A categoria passiva evita que os faltantes construam um eixo próprio; a exclusão reduz o número de "
        "indivíduos.", "Sem escolha, o programa interrompe a análise e pede uma política.", R_LRR),
    "estilo_categoria": _e("Forma, cor e tamanho", "Aparência do marcador de cada categoria nas figuras.",
                           "Por padrão, cada grupo de legenda recebe uma forma e uma cor.", "", ""),
    "modo_rotulo": _e("Modo do rótulo", "Automático (pelo critério), sempre mostrar ou sempre esconder o rótulo.",
                      "", "", ""),
    "correcao": _e(
        "Taxa de inércia (bruta, Benzécri ou Greenacre)",
        "Escolhe a taxa que aparece no rótulo dos eixos, no gráfico dos autovalores e na variância explicada. "
        "Inércia bruta: λ dividido pela soma de todos os autovalores. Benzécri: só os eixos com λ acima de 1/Q, "
        "com λ reavaliado, divididos pela soma desses eixos reavaliados. Greenacre: os mesmos λ reavaliados, "
        "divididos pela inércia dos blocos fora da diagonal da tabela de Burt.",
        "A inércia bruta subestima muito a importância dos primeiros eixos, porque a tabela disjuntiva cria "
        "dimensões artificiais; Benzécri tende a ser otimista; Greenacre fica entre as duas e é a mais usada hoje. "
        "As coordenadas, as contribuições e a classificação não mudam: só muda a porcentagem informada.",
        "Diga sempre qual taxa foi usada. Na ACM específica não há inércia ajustada de Greenacre: o programa usa a "
        "taxa modificada (com o limiar na média dos autovalores) e avisa. A tabela de autovalores mostra as três.",
        R_GREEN),
    "n_eixos": _e("Número de eixos", "Quantos eixos aparecem nas tabelas.",
                  "Os cálculos usam todos os eixos; este número só limita a exibição.", "", ""),
    "plano": _e("Plano", "Os dois eixos mostrados nas figuras (ex.: 1 × 2, 3 × 4).", "", "", ""),
    "orientacao": _e("Orientação dos eixos", "Fixa o sentido de um eixo pela posição de uma categoria de referência "
                     "(lado positivo ou negativo).", "O sinal dos eixos é arbitrário; fixá-lo mantém a leitura estável "
                     "entre versões do modelo.", "", R_LRR),
    "inverter": _e("Inverter eixo", "Troca o sinal de todas as coordenadas do eixo.",
                   "Não muda nenhuma interpretação, só o lado em que cada ponto aparece.", "", ""),
    "criterio_rotulos": _e(
        "Critério dos rótulos",
        "Quais categorias recebem rótulo e cor plena: contribuição acima da média em algum eixo do plano (padrão), "
        "contribuição ao plano, cos², |valor-teste| ≥ 2, as n maiores, todas ou nenhuma.",
        "As demais ficam esmaecidas ou ocultas.", "", R_LRR),
    "abaixo_criterio": _e("Abaixo do critério", "Esmaecer ou ocultar as categorias que não atendem ao critério.",
                          "", "", ""),
    "ponderados": _e(
        "Suplementares ponderados",
        "Tabela de pesos (indivíduos × categorias): cada categoria é posicionada no ponto médio dos indivíduos, "
        "ponderado pelos pesos, com teste de permutação.", "", "", R_LRR),
    "individuos_sup": _e("Indivíduos suplementares", "Arquivo com outros indivíduos (mesmas variáveis), projetados "
                         "pela fórmula de transição.", "Categorias desconhecidas são ignoradas.", "", R_LRR),
    "n_perm": _e("Número de permutações", "Quantas permutações cada teste usa.",
                 "10.000 dá p-valores estáveis na terceira casa decimal.", "Mais permutações levam mais tempo.",
                 R_GOOD),
    "seed": _e("Semente", "Semente do gerador de números aleatórios das permutações.",
               "Com a mesma semente, os p-valores se repetem exatamente.", "", ""),
    "preset": _e("Estilo", "Conjunto de cores e formas: 'Cores (padrão)' ou 'Tons de cinza'.", "", "", ""),
    "fonte": _e("Fonte", "Fonte das figuras. A DejaVu Serif vem com o programa e garante figuras iguais em qualquer "
                "sistema.", "", "", ""),
    "idioma_figuras": _e("Idioma das figuras", "Idioma do texto dos eixos e da legenda e separador decimal; pode "
                         "diferir do idioma da interface.", "", "", ""),
    "ajustar_rotulos": _e("Ajustar rótulos", "Reposiciona os rótulos para evitar sobreposição (algoritmo do adjustText).",
                          "Rótulos arrastados à mão ficam onde foram postos. A figura aparece logo e os rótulos se "
                          "acomodam quando o ajuste termina; o resultado fica guardado para as próximas vezes.",
                          "Com muitos rótulos, o ajuste leva alguns segundos.",
                          ""),
    "formato": _e("Formato da tabela", "Tabela de variáveis (categorias como valores) ou tabela disjuntiva completa "
                  "(0/1, uma coluna por categoria).", "O formato é detectado automaticamente.", "", ""),
    "coluna_id": _e("Coluna de identificação", "Coluna com o nome de cada indivíduo.", "", "", ""),
    "separador": _e("Separador", "Como os nomes das colunas 0/1 separam a variável da categoria ('=', ':' ou '_').",
                    "Com '_', o agrupamento é validado: em cada bloco a soma de cada linha deve ser 1.", "", ""),
    "rotulos_individuos": _e(
        "Rótulos dos indivíduos",
        ("Quais indivíduos recebem rótulo nas figuras de indivíduos (nuvem com as classes, figuras de foco e "
         "indivíduos com suplementares)."),
        ("Automático rotula todos até 200 indivíduos. Com mais, escolha um critério: a classe em foco, os típicos "
         "(perto do centro da própria classe), os de fronteira (perto de outra classe), os de maior contribuição "
         "ou cos² no plano, ou só os escolhidos à mão. Clique com o botão direito numa figura para mudar só ela."),
        "Rotular todos numa nuvem grande cobre os pontos: prefira um critério e complete com os escolhidos à mão.",
        "",
    ),
    "n_rotulos": _e(
        "Quantos indivíduos",
        "Número de indivíduos rotulados por classe (típicos e fronteira) ou no total (maior contribuição).",
        "Indivíduos no mesmo ponto dividem um rótulo, por isso podem aparecer menos rótulos que o número pedido.",
        "",
        "",
    ),
    "medida_rotulos": _e(
        "Medida para rotular",
        ("Contribuição: o peso do indivíduo na formação dos dois eixos do plano. Qualidade (cos²): o quanto a "
         "posição do indivíduo é bem representada pelo plano."),
        ("A contribuição destaca quem define os eixos; o cos² destaca quem está bem posicionado no plano, mesmo "
         "sem pesar nos eixos."),
        "",
        "",
    ),
    "coluna_rotulo": _e(
        "Texto do rótulo",
        ("Texto mostrado no rótulo de cada indivíduo: o identificador ou o valor de uma coluna do arquivo (por "
         "exemplo, um nome curto)."),
        ("Uma coluna com um valor por linha recebe o papel 'ignorada' ao abrir os dados: ela não entra na "
         "análise, mas pode dar o texto dos rótulos."),
        "Valores vazios voltam ao identificador.",
        "",
    ),
    "tamanho_rotulo": _e(
        "Tamanho dos rótulos",
        "Tamanho da fonte, em pontos, dos rótulos dos indivíduos.",
        "Os rótulos das outras classes nas figuras de foco saem um ponto menores.",
        "",
        "",
    ),
    "outras_classes": _e(
        "Rótulos das outras classes",
        "Nas figuras de foco, se os indivíduos das demais classes também recebem rótulo (em cinza).",
        "Desligue para deixar a figura de foco só com os nomes da classe destacada.",
        "",
        "",
    ),
    "folhas_dendrograma": _e(
        "Folhas do dendrograma",
        ("Com até 60 folhas, um dendrograma grande mostra só as últimas fusões (cada folha é um grupo, com o "
         "número de indivíduos entre parênteses). Com todas, cada indivíduo vira uma folha, com o texto do "
         "rótulo."),
        "A figura fica mais larga com muitas folhas.",
        "",
        "",
    ),
    "escolher_individuos": _e(
        "Escolher indivíduos",
        "Lista dos indivíduos com busca, para forçar o rótulo de cada um: sempre mostrar ou sempre esconder.",
        ("Os rótulos forçados valem em qualquer modo e em todas as figuras de indivíduos. No modo 'só os "
         "escolhidos à mão', aparecem apenas os marcados para mostrar."),
        "",
        "",
    ),
    "recodificacao": _e(
        "Recodificação",
        ("Troca, dentro do projeto, os valores de uma variável: juntar categorias (dar o mesmo valor novo a "
         "várias), renomear ou tratar como faltante (valor novo vazio)."),
        ("A análise usa os valores novos; o arquivo de dados continua como estava, e a recodificação pode ser "
         "desfeita a qualquer momento. As configurações das categorias (rótulo, cor, passiva) valem para os nomes "
         "novos."),
        ("Junte só categorias com sentido próximo (por exemplo, faixas vizinhas de uma escala); juntar por "
         "conveniência estatística muda o que a variável mede."),
        "",
    ),
    "categorias_raras": _e(
        "Categorias raras",
        "Categorias ativas com menos de 5% dos indivíduos.",
        ("Na ACM, o peso de uma categoria nos eixos cresce quando ela é rara: uma categoria com poucos indivíduos "
         "pode, sozinha, definir um eixo. Tornar a categoria passiva (ACM específica) a mantém na figura sem que "
         "ela construa os eixos; juntá-la a uma vizinha da mesma variável reduz o problema."),
        "O limite de 5% é uma referência usual, não uma regra: em amostras pequenas, olhe também o efetivo absoluto.",
        "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010.",
    ),
    "construtor_figuras": _e(
        "Figuras acrescentadas",
        ("Além das figuras padrão, dá para acrescentar a nuvem das categorias ou dos indivíduos em outros planos "
         "(por exemplo, eixos 1 × 3 ou 2 × 3), os indivíduos por categoria de uma variável, com elipses, e as "
         "categorias com trajetórias ou com elipses de bootstrap."),
        ("As figuras acrescentadas entram nas abas, no Exportar tudo e no arquivo do projeto. Uma figura padrão "
         "pode ser escondida e as suas opções (plano, título, tamanho) mudam só nela."),
        "",
        "",
    ),
    "subnuvens": _e(
        "Indivíduos por categoria",
        ("Divide a nuvem dos indivíduos pelas categorias de uma variável (ativa, suplementar ou fora da análise) "
         "e mostra o ponto médio de cada subnuvem. Uma variável numérica colore os pontos numa escala."),
        ("Pontos médios afastados e elipses pouco sobrepostas indicam que a variável se associa ao plano. A "
         "variável não precisa ter entrado na análise: é a leitura estruturada da nuvem."),
        "Com poucos indivíduos numa categoria, a elipse fica instável.",
        "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010.",
    ),
    "elipses": _e(
        "Elipses das subnuvens",
        ("Elipse de concentração: centrada no ponto médio da subnuvem, com semieixos iguais a duas vezes o "
         "desvio-padrão em cada direção principal (κ = 2); resume a dispersão. Elipse de confiança: a região de "
         "95% para o ponto médio; encolhe com o efetivo."),
        ("Use a de concentração para comparar a extensão das subnuvens e a de confiança para julgar se os pontos "
         "médios diferem."),
        "A elipse de confiança supõe aproximação normal do ponto médio: com poucos indivíduos, leia com cuidado.",
        "Le Roux, B.; Rouanet, H. Multiple Correspondence Analysis. Sage, 2010.",
    ),
    "trajetorias": _e(
        "Trajetórias",
        "Liga as categorias de uma variável ordinal na ordem da escala (por exemplo, renda baixa → média → alta).",
        ("Uma trajetória que avança numa direção mostra que o eixo acompanha a escala; dobras ou voltas mostram "
         "que a relação não é linear (efeito Guttman)."),
        "Confira a ordem das categorias: a ordem alfabética nem sempre é a da escala.",
        "",
    ),
    "bootstrap_categorias": _e(
        "Bootstrap das categorias",
        ("Reamostra os indivíduos com reposição (500 réplicas) e reposiciona cada categoria ativa como ponto "
         "médio dos seus indivíduos na réplica, sem refazer a ACM (bootstrap parcial). A elipse contém 95% das "
         "réplicas."),
        ("Elipses pequenas indicam categorias de posição estável; elipses grandes ou sobrepostas pedem cautela na "
         "interpretação, o que é comum em amostras pequenas."),
        "As réplicas usam a semente do projeto, então a figura sai igual a cada vez.",
        ("Lebart, L. Which bootstrap for principal axes methods? In: Selected Contributions in Data Analysis and "
         "Classification. Springer, 2007."),
    ),
    "relatorio": _e(
        "Relatório e leitura assistida",
        ("Monta um texto de métodos a partir do projeto (dados, tipo de ACM, taxas de inércia, critério de "
         "interpretação, CAH, suplementares, testes e reprodutibilidade) e um rascunho da leitura dos eixos (as "
         "categorias de contribuição acima da média de cada lado) e das classes (as categorias "
         "sobrerrepresentadas)."),
        ("O texto de métodos pode ir para o trabalho quase como está; a leitura assistida é um ponto de partida: "
         "nomear os eixos e as classes pede o conhecimento do campo."),
        "Confira os números citados com as tabelas antes de usar o texto.",
        "",
    ),
    "metodo_cah": _e(
        "Método da classificação",
        ("Ward com todos os indivíduos: a árvore é construída indivíduo a indivíduo (guarda as distâncias entre "
         "todos os pares, o que pesa com muitos indivíduos). Mista: o k-means reúne primeiro os indivíduos em 300 "
         "grupos e a árvore de Ward é construída sobre os grupos; a memória passa a depender do número de grupos."),
        ("Até alguns milhares de indivíduos, use Ward com todos (o automático faz isso até 8 000). A mista dá "
         "classes muito próximas com uma fração do tempo e da memória; o dendrograma mostra os grupos como "
         "folhas."),
        "A mista depende da semente do k-means (a do projeto), então o resultado é reproduzível.",
        "Lebart, L.; Morineau, A.; Piron, M. Statistique exploratoire multidimensionnelle. Dunod, 1995.",
    ),
}
