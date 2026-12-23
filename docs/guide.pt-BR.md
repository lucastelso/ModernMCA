# Guia de uso do ModernMCA

[English](guide.md) · [Français](guide.fr.md) · [Voltar ao README](../README.pt-BR.md)

Este guia percorre o programa de cima para baixo: abrir os dados, os seis painéis da esquerda, as figuras e as tabelas
da direita, salvar e exportar. As capturas usam a pesquisa fictícia de práticas culturais que acompanha o programa
(**Ajuda → Abrir exemplo**).

![Tela inicial](img/start_pt.png)

Sem dados abertos, a **tela inicial** mostra os quatro passos do trabalho, os botões para abrir dados, um projeto ou
o exemplo e os arquivos recentes (também em **Arquivo → Abrir recente**).

![Janela principal](img/window_categories_pt.png)

A janela tem quatro partes:

1. a **barra de ferramentas**: abrir dados, abrir projeto, salvar, exportar tudo e a **taxa de inércia** (Bruta |
   Benzécri | Greenacre);
2. os **painéis** à esquerda: Variáveis, Categorias, Análise, Classificação, Suplementares e Testes. No topo de cada
   um, uma faixa diz o que ele faz e o que fazer nele (o "×" esconde a faixa; **Exibir → Instruções nos painéis** traz
   de volta);
3. as **figuras** à direita, uma aba por figura;
4. as **tabelas** abaixo das figuras, uma aba por tabela, com busca, cópia e salvamento.

Cada mudança num painel é recalculada cerca de 300 ms depois, em segundo plano, e só refaz o que depende dela: mudar
uma cor ou um rótulo não refaz a ACM. **Editar → Desfazer** (Ctrl+Z) e **Refazer** (Ctrl+Shift+Z) voltam e avançam
nas mudanças do projeto. A barra de status mostra o andamento, o botão **Cancelar** das tarefas longas e o botão
**⚠ avisos**, que abre a central de avisos: cada aviso da análise com o que ele significa e o que fazer.

Atalhos: Alt+1 a Alt+6 trocam de painel, Ctrl+PgDown e Ctrl+PgUp trocam de figura e F5 recalcula.

## 1. Abrir os dados

Use **Arquivo → Abrir dados…**, a barra de ferramentas ou arraste o arquivo para a janela. São aceitos CSV (qualquer
separador, UTF-8 ou Latin-1), XLSX e ODS, em dois formatos:

* **tabela de variáveis**: uma linha por indivíduo e uma coluna por variável categórica, com as categorias como
  valores (`médio`, `superior`, …);
* **tabela disjuntiva completa (0/1)**: uma coluna por categoria, como `Escolaridade_superior` ou
  `Escolaridade=superior`. As colunas são agrupadas em variáveis por um separador (`_`, `=`, `:`), na primeira ou na
  última ocorrência. No modo automático, vale o agrupamento em que cada bloco soma 1 em todas as linhas.

![Assistente de importação](img/wizard_pt.png)

O **assistente de importação** mostra o formato detectado, a coluna de identificação (uma coluna com um valor diferente
por linha) e uma prévia. Numa tabela 0/1, dá para renomear a variável ou a categoria de cada coluna antes de confirmar.

Ao abrir os dados, cada coluna recebe um papel sugerido: **ativa** para as categóricas, **numérica suplementar** para
as numéricas com muitos valores e **ignorada** para os identificadores. Confira no painel Variáveis.

## 2. Os painéis

### Variáveis

| Coluna | O que faz |
|---|---|
| Papel | ativa (forma os eixos), suplementar (projetada depois), numérica suplementar (Kruskal-Wallis e correlações) ou ignorada |
| Nome | nome mostrado nas figuras e nas tabelas |
| Grupo da legenda | variáveis do mesmo grupo dividem a forma e a cor na nuvem de categorias |
| Faltantes | perguntar (erro), categoria passiva (ACM específica), categoria 'ND' ou excluir a linha |

Uma variável constante e uma categoria vazia saem da análise, com aviso: elas inflariam Q e distorceriam as taxas.

Com o botão direito numa variável, **Recodificar as categorias…** abre a recodificação (veja abaixo).

### Categorias

Uma linha por categoria: **rótulo** (como aparece nas figuras), **passiva** (fora do cálculo dos eixos: ACM
específica), **forma**, **cor**, **tamanho**, **rótulo na figura** (automático, sempre mostrar, sempre esconder) e o
efetivo (**n** e **%**). Categorias com menos de 5% dos indivíduos aparecem com o % em vermelho: elas pesam muito nos
eixos.

* A **busca** no topo filtra as categorias pelo nome ou pelo rótulo.
* Selecione várias linhas e use o **botão direito** para mudar a forma, a cor, o rótulo na figura ou a passiva de todas
  de uma vez, ou para voltar ao padrão.
* **Juntar as selecionadas…** (botão direito, com categorias de uma mesma variável) reúne as categorias numa só.
* **Categorias raras…** lista as categorias ativas abaixo de 5% e oferece as duas saídas usuais: torná-las passivas ou
  juntá-las a outra categoria da mesma variável.

**Recodificação.** A recodificação de uma variável mostra os valores originais com o efetivo e o **valor novo** de
cada um. Valores com o mesmo valor novo viram uma categoria só; um valor novo vazio vira faltante (e a política de
faltantes da variável passa a "categoria passiva", se estava em "perguntar"). O arquivo de dados não muda: a
recodificação fica no projeto e pode ser desfeita a qualquer momento.

### Análise

* **Taxa de inércia**: bruta, de Benzécri ou de Greenacre (também na barra de ferramentas). Muda a porcentagem no
  rótulo dos eixos, no gráfico dos autovalores e na variância explicada. As coordenadas e as classes não mudam.
  Greenacre é a escolha mais comum; a tabela de autovalores mostra sempre as três. Na ACM específica não existe a
  inércia ajustada de Greenacre, e o programa usa a taxa modificada, com aviso.
* **Plano**: os dois eixos mostrados (1 × 2, 3 × 4, …), com **inverter** para cada eixo.
* **Orientação**: fixa o sinal de um eixo pelo lado de uma categoria de referência. O sinal de um eixo é arbitrário;
  fixá-lo mantém as figuras estáveis quando os dados mudam.
* **Critério dos rótulos**: quais categorias recebem rótulo e cor plena, por exemplo contribuição acima da média
  (100/K) num dos eixos do plano. As demais ficam esmaecidas ou ocultas.
* **Estilo, fonte, tamanho da fonte, idioma das figuras** e **ajustar rótulos** (afasta automaticamente os rótulos
  sobrepostos).

### Classificação

CAH de Ward sobre as coordenadas dos primeiros eixos (por padrão, os eixos com λ acima do limiar 1/Q). O painel mostra
o **k sugerido pelo maior salto** nas alturas de fusão e a inércia entre classes. O **método** pode ser Ward com todos
os indivíduos ou a CAH mista (k-means em 300 grupos e Ward sobre os grupos), que dá classes muito próximas com uma
fração do tempo e da memória quando há muitos indivíduos; no automático, a mista entra acima de 8 000 indivíduos. Você escolhe o número de classes, se
quer **consolidar** (realocar cada indivíduo ao centro mais próximo) e o número de exibição e o **nome** de cada
classe. As tabelas mostram os membros, as fusões, a caracterização de cada classe por valor-teste e os indivíduos
típicos e desviantes.

O quadro **Figuras dos indivíduos** controla os rótulos dos indivíduos na nuvem dos indivíduos, nas figuras de foco e
no dendrograma:

* **Rótulos dos indivíduos**: automático (todos até 200 indivíduos), todos, nenhum, só a classe em foco (nas figuras de
  foco), os mais típicos de cada classe, os de fronteira de cada classe, os de maior contribuição ou cos² no plano, ou
  só os escolhidos à mão. **Quantos** define o N dos critérios.
* **Texto do rótulo**: o identificador ou qualquer coluna do arquivo. Uma coluna com um valor por linha (um nome, por
  exemplo) recebe o papel *ignorada* ao abrir os dados: fica fora da análise, mas pode dar o texto dos rótulos.
* **Escolher indivíduos…** abre uma lista com busca para forçar o rótulo de cada um (sempre mostrar ou sempre
  esconder). Também dá para clicar com o botão direito sobre um ponto da figura. Os rótulos forçados valem em qualquer
  modo.
* **Tamanho dos rótulos**, **rotular as outras classes nas figuras de foco** e **folhas do dendrograma** (até 60, as
  últimas fusões, ou todas, cada uma com o seu rótulo).
* Com o botão direito no fundo de uma figura de indivíduos, os rótulos mudam só nela (**Rótulos dos indivíduos nesta
  figura**).

![Classificação](img/window_clusters_pt.png)

### Suplementares

* variáveis suplementares: as que têm o papel suplementar, projetadas no baricentro dos seus indivíduos, com
  valor-teste;
* **categorias ponderadas**: um arquivo com os indivíduos nas linhas e pesos nas colunas (por exemplo, a parcela de
  cada cluster de clientes em cada empresa). Cada coluna é projetada como média ponderada, com p-valor por permutação
  (número de permutações e semente configuráveis);
* **indivíduos suplementares**: um arquivo com novas linhas, posicionadas pela fórmula de transição. Categorias
  desconhecidas são ignoradas, com aviso.

### Testes

![Testes](img/window_tests_pt.png)

* **Testar o par**: a tabela cruzada, os resíduos ajustados, o χ², os graus de liberdade, o p-valor assintótico, o
  **p-valor por permutação**, o V de Cramér e a parcela de caselas com frequência esperada abaixo de 5. Uma linha
  abaixo dos valores lê o resultado pelas convenções usuais.
* **Todos os pares**: a tabela de todos os pares e o mapa de calor do V de Cramér (\* = p < 0,05 por permutação). Duas
  variáveis ativas com V acima de 0,7 geram um aviso de redundância.
* **Classe × variáveis**: o mesmo teste entre a classe e cada variável.
* **Circularidade**: a associação entre a classe e uma variável ativa, com essa variável dentro e fora do modelo. Se a
  associação se mantém sem a variável, as classes não são só uma repetição dela.
* **Numéricas suplementares**: Kruskal-Wallis entre as classes e correlações de Pearson e de Spearman com cada eixo.
* **Robustez**: retira cada variável ativa, uma de cada vez, e mede o coeficiente RV do plano e a parcela de
  indivíduos que continuam na mesma classe.

## 3. Os botões "?"

Cada medida, parâmetro, teste e coluna de tabela tem um **"?"**. Ele abre uma nota curta: o que a medida é, como ler,
os cuidados e uma referência. Quando já há resultado, uma linha **"No seu resultado"** lê o valor (por exemplo,
"V = 0,41: associação moderada pela convenção de Cohen (1988)"). **Ajuda → Guia das medidas** reúne todas as notas, com
busca.

![Janela de ajuda](img/help_pt.png)

## 4. Figuras

* **Arraste um rótulo** com o mouse para movê-lo; a nova posição fica salva no projeto. Com o botão direito sobre um
  rótulo, dá para restaurar a posição automática dele ou de todos os rótulos da figura.
* A prévia mantém as proporções do arquivo exportado: o que você vê é o que sai no arquivo.
* A figura aparece na hora. Quando o layout dos rótulos ainda não foi calculado, eles começam junto aos pontos e se
  acomodam logo depois (**Ajustando os rótulos…**). Os layouts ficam guardados na pasta de cache do sistema, então
  reabrir um projeto é imediato, e com o programa parado as outras figuras são preparadas em segundo plano.
* A barra da figura tem vista inicial, mover, zoom, **Salvar figura…** (PNG a 300 dpi, SVG ou PDF, o mesmo resultado do
  Exportar tudo), **Copiar** (para colar num editor de texto) e **Restaurar rótulos**.
* As abas incluem: categorias (todas e só as ativas), indivíduos (com os contornos das classes), uma figura de
  **foco** por classe, indivíduos com os suplementares, dendrograma, saltos, autovalores e o mapa de calor das
  associações.
* Passe o mouse sobre um ponto para ver o nome e as coordenadas; clique num ponto para selecionar a linha dele na
  tabela das categorias ou dos indivíduos.

### Figuras novas

**Figuras → Nova figura…** (ou o botão direito numa figura) acrescenta figuras à lista:

* **indivíduos por categoria de uma variável**: a nuvem dos indivíduos dividida pelas categorias de qualquer variável
  (ativa, suplementar ou fora da análise), com o ponto médio de cada subnuvem e a **elipse de concentração** (a
  dispersão da subnuvem) ou a **elipse de confiança** do ponto médio (95%). Uma variável numérica colore os pontos numa
  escala;
* a nuvem das categorias ou dos indivíduos **em outro plano** (1 × 3, 2 × 3…);
* na nuvem das categorias: **trajetórias** das variáveis ordinais (as categorias ligadas na ordem da escala, que você
  escolhe em **Ordem das categorias…**), **elipses de bootstrap** das categorias rotuladas (a estabilidade da posição
  de cada categoria, 500 réplicas), os indivíduos ao fundo e as categorias passivas;
* título e tamanho (em centímetros) de cada figura.

![Indivíduos por categoria, com as elipses de concentração](img/fig_subclouds_pt.png)

**Figuras → Gerenciar figuras…** mostra todas as figuras: desmarque as que não quer nas abas e no Exportar tudo,
edite as opções de qualquer uma (inclusive das figuras padrão) ou remova as acrescentadas. Os indivíduos suplementares,
quando há, aparecem na nuvem dos indivíduos.

### Tabelas

Clique num cabeçalho para ordenar (os números são ordenados como números). A barra acima das tabelas tem a **busca**,
**Copiar tabela** (ou Ctrl+C, que copia as caselas selecionadas: cole numa planilha ou num editor) e **Salvar
tabela…** (CSV ou XLSX, só a tabela da aba, na ordem e com o filtro da tela). Em negrito: contribuições acima da média,
valores-teste com |v| ≥ 2 (em azul acima do esperado, em vermelho abaixo) e p-valores abaixo de 0,05.

## 5. Salvar e exportar

* **Salvar projeto** grava um arquivo `.acm.json` com tudo o que é preciso para refazer a análise: o caminho dos dados
  (relativo ao projeto) e o SHA-256 deles, os papéis, as configurações das categorias, os parâmetros, os nomes das
  classes e as posições dos rótulos. Se o arquivo de dados mudar, o programa avisa ao abrir o projeto.
* **Exportar tudo** pede uma pasta e grava: `figures/` (PNG a 300 dpi, SVG e PDF), `tables/` (um CSV por tabela),
  `tables.xlsx` (uma aba por tabela; em "acima da média", as contribuições acima de 100/K ficam em negrito), o mapa
  interativo `interactive_map.html` (funciona sem internet) e uma cópia do projeto.
* O Exportar tudo também grava o **relatório** (`report.html`) e o texto de métodos em Markdown (`methods.md`).

### Relatório

**Relatório → Texto de métodos e leitura assistida…** abre um texto, montado a partir do projeto e dos resultados,
com:

* o **parágrafo de métodos**: dados, tipo de ACM, taxas de inércia, critério de interpretação, CAH e escolha do número
  de classes, suplementares, testes, robustez e a referência dos dados (SHA-256);
* a **leitura assistida**: para cada eixo, as categorias de contribuição acima da média de cada lado e as variáveis que
  mais contribuem; para cada classe, as categorias sobrerrepresentadas (com o % na classe e no conjunto). É um
  rascunho: nomear os eixos e as classes pede o conhecimento do campo;
* a citação do programa.

Copie o texto ou salve-o em Markdown. **Relatório → Exportar relatório (HTML)…** grava um único arquivo com tudo isso,
as figuras e as principais tabelas formatadas para publicação (cabeçalhos traduzidos, casas decimais fixas).

## 6. Linha de comando

```bash
modernmca generate projeto.acm.json --output resultados/
modernmca generate projeto.acm.json --output resultados/ --correction raw --formats png --no-html
modernmca --language en generate projeto.acm.json --output resultados/
modernmca --selftest
```

O `generate` roda a análise, os testes e a exportação exatamente como **Exportar tudo**. No Windows, o comando é o
`modernmca-cli.exe`, na pasta de instalação.

## 7. Idioma e aparência

A interface abre em português quando o idioma do sistema é português, em francês quando é francês e em inglês nos
demais casos. **Arquivo → Preferências** muda isso. O idioma das figuras é separado, no painel Análise: dá para
trabalhar num idioma e exportar as figuras em outro.

A aparência segue a do sistema. **Exibir → Aparência** (ou **Arquivo → Preferências**) troca para **Clara** ou
**Escura** na hora, sem reabrir a janela nem refazer a análise, e a escolha fica guardada para as próximas vezes. As
figuras continuam com fundo branco nos dois casos, porque são as mesmas que vão para o arquivo exportado.

## 8. Problemas comuns

* **Windows: "O Windows protegeu o computador"**: o instalador ainda não tem assinatura de código. Clique em **Mais
  informações → Executar assim mesmo**.
* **Linux: o programa não abre e menciona `xcb`**: instale as bibliotecas do Qt
  (`sudo apt install libxcb-cursor0 libxkbcommon-x11-0` ou `sudo dnf install xcb-util-cursor libxkbcommon-x11`). Os
  pacotes `.deb` e `.rpm` já instalam essas dependências.
* **Tabelas grandes**: com muitos rótulos, o ajuste automático leva alguns segundos (ele já faz menos iterações acima
  de 40 rótulos). A figura aparece logo e os rótulos se acomodam quando o ajuste termina. Com muitos indivíduos,
  escolha um critério de rótulo (típicos, fronteira, contribuição) em vez de rotular todos.
* **Tarefas longas**: os testes por permutação e a robustez rodam numa fila própria; o botão **Cancelar**, na barra de
  status, para a tarefa no próximo passo.
* **Muitos indivíduos**: acima de 8 000, a CAH passa à mista automaticamente (a de Ward guarda as distâncias entre
  todos os pares e fica lenta e pesada). Escolha o método no painel Classificação.
* **Conferir uma instalação**: `modernmca --selftest` roda uma análise pequena de ponta a ponta e grava o resultado
  numa pasta temporária.
