# Histórico de mudanças

Todas as mudanças relevantes do ModernMCA (in English: [CHANGELOG.md](CHANGELOG.md); en français :
[CHANGELOG.fr.md](CHANGELOG.fr.md)). O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/) e o projeto
usa [versionamento semântico](https://semver.org/lang/pt-BR/). Toda versão tem uma seção em cada arquivo; as notas do
release no GitHub são montadas a partir deles.

## [0.5.1] - 2026-12-25

Figuras melhores e análises mais rápidas com milhares de indivíduos. Os números são os mesmos da 0.5.0.

### Novidades

- `docs/technical/embedding.md` (em inglês): as funções que desenham as figuras agora fazem parte daquilo com que outro
  programa pode contar.
- `viz.labels.place(..., watch=...)`: um programa que não precisa mais da figura pode interromper a colocação dos
  rótulos.

### Mudanças

- **Tamanho do texto das figuras**: a opção agora vale também para os rótulos das categorias, as legendas e os títulos
  dos eixos, que tinham tamanho fixo. No tamanho padrão, as figuras são as mesmas.
- **Tons de cinza**: os rótulos são escritos em cinza-escuro, legível sobre as formas claras; a partir do sétimo grupo
  ou cluster, as mesmas formas voltam vazadas, em vez de repetir as primeiras.
- **Robustez**: a comparação dos planos (RV) não monta mais tabelas de indivíduos por indivíduos. Com 5 mil indivíduos
  e 12 variáveis, as variantes levam 12 s em vez de 63 s, com os mesmos valores.
- **Clusters e variáveis numéricas** com milhares de indivíduos: a consolidação e o teste por permutação das
  correlações com os eixos ficaram cerca de 4 vezes mais rápidos, e todos os testes por permutação usam menos memória,
  com os mesmos resultados.

## [0.5.0] - 2026-12-24

Para programas construídos sobre o ModernMCA. O aplicativo e os seus resultados são os mesmos da 0.4.0.

### Novidades

- **Dados em memória**: `analysis.Analysis(project, reading=..., weights=..., individuals=...)` aceita tabelas do pandas
  no lugar dos arquivos citados no projeto, com os mesmos resultados. `inputs.from_dataframe` prepara a tabela
  principal.
- **Mensagens e ajuda de outro aplicativo**: `i18n.register` e `help.register` acrescentam os textos dele aos catálogos
  do ModernMCA, em todos os idiomas, e os botões "?" e os cabeçalhos das tabelas passam a encontrá-los.
- **`stattests.index_blocks`** agora é pública: as permutações com semente dos testes, para uso em outros testes.
- `docs/technical/embedding.md` (em inglês) lista aquilo com que outro programa pode
  contar. A partir desta versão, as mudanças nesses nomes são descritas aqui.

### Mudanças

- **Importação mais leve**: `import modernmca`, `modernmca.i18n`, `modernmca.help` e `modernmca.app.theme` não carregam
  mais o pandas, o scipy e o matplotlib; `ModernMCA` é carregada no primeiro uso.

## [0.4.0] - 2026-12-23

Francês, um código em inglês aberto a contribuições e documentação técnica.

### Novidades

- **Francês**: toda a interface, a ajuda "?", as figuras, o relatório e a linha de comando, um exemplo em francês
  (*enquête culturelle*), o README, o guia de uso e o histórico de mudanças. A interface segue o idioma do sistema
  (inglês, francês ou português); **Arquivo → Preferências** muda isso, e o idioma das figuras pode ser escolhido à
  parte.
- **Guias de contribuição** em inglês, francês e português e a **documentação técnica** (`docs/technical/`, em inglês:
  arquitetura, fluxo da análise, arquivo de projeto, traduções, figuras e rótulos, interface, testes, empacotamento).

### Mudanças

- **O código agora está em inglês** (módulos, funções, parâmetros, comentários e mensagens para desenvolvedores), para
  que qualquer pessoa possa ler e contribuir. Isso muda os nomes da biblioteca Python: por exemplo,
  `modernmca.analise` agora é `modernmca.analysis`, `core.testes` é `core.stattests`, `orientar` é `orient` e
  `hierarchical_clustering(n_classes=..., consolidar=...)` recebe `n_clusters` e `consolidate`. Os nomes em português
  das políticas de faltantes e das correções (`passiva`, `bruta`…) continuam aceitos.
- **Os arquivos de projeto usam o esquema 2**, com chaves em inglês. Projetos salvos nas versões 0.1 a 0.3 abrem como
  antes e são salvos no esquema novo (depois disso, não abrem mais na 0.3.x).
- **Linha de comando**: `modernmca generate projeto.acm.json --output pasta/` com `--formats`, `--no-tests`,
  `--no-html`, `--correction raw|benzecri|greenacre` e `--language`. As grafias antigas em português (`gerar`,
  `--saida`…) continuam funcionando.
- **Os arquivos exportados e as colunas têm nomes em inglês**: `figures/`, `tables/`, `tables.xlsx`, `methods.md`,
  `report.html`, `interactive_map.html` e colunas como `Ctr 1`, `v.test 1` e `variable_a` (a interface e o relatório
  continuam mostrando os cabeçalhos no seu idioma).
- As preferências (idioma, aparência, arquivos recentes) são mantidas da versão anterior.

### Corrigido

- A inércia entre classes no painel Classificação usava ponto decimal em todos os idiomas.
- Na caracterização das classes e em classe × variáveis, o tipo de variável e a classe aparecem no idioma da interface.

## [0.3.1] - 2026-12-23

Aparência clara ou escura.

### Novidades

- **Aparência**: clara, escura ou a do sistema, em **Exibir → Aparência** e em **Arquivo → Preferências**. Vale na
  hora, sem reabrir a janela nem refazer a análise, e fica guardada. As figuras continuam com fundo branco, como no
  arquivo exportado.

### Corrigido

- Textos e destaques com cores fixas agora ficam legíveis no fundo escuro, também quando o próprio sistema está no
  escuro: a linha de resultado da ajuda, dicas e legendas, os valores-teste em azul e vermelho, as categorias raras,
  as mensagens de erro, as faixas de instrução, os ícones dos marcadores e as caixas de seleção.
- O OK das Preferências não reabre mais a janela quando o idioma não mudou.

## [0.3.0] - 2026-12-23

Mais rápido, mais fácil de usar e com recursos novos de análise geométrica de dados.

### Novidades

- **Rótulos dos indivíduos** nas figuras da classificação, no painel Classificação: automático (até 200), todos,
  nenhum, só a classe em foco, os típicos ou os de fronteira de cada classe, os de maior contribuição ou cos² no plano
  e os escolhidos à mão (lista com busca ou botão direito sobre o ponto); texto do rótulo de qualquer coluna do
  arquivo; dendrograma com todas as folhas. Com o botão direito, os rótulos mudam só numa figura.
- **Interface**: tela inicial com os passos e os arquivos recentes; faixas de instrução nos painéis; desfazer e
  refazer; central de avisos com o que fazer em cada um; tabelas ordenáveis, com busca, cópia (Ctrl+C), salvamento e
  destaques; painel Categorias com busca, efetivos e edição em lote; dica ao passar o mouse nos pontos e clique que
  seleciona a linha na tabela; barra da figura com Salvar figura (300 dpi) e Copiar; botão Cancelar.
- **Preparação dos dados** no projeto: juntar, renomear e tratar categorias como faltantes, sem mexer no arquivo;
  aviso e diálogo para as categorias raras (< 5%).
- **Figuras novas** (Figuras → Nova figura…): indivíduos por categoria de qualquer variável com elipses de
  concentração e de confiança, nuvens em outros planos, trajetórias de variáveis ordinais, elipses de bootstrap das
  categorias; título e tamanho por figura; indivíduos suplementares na nuvem dos indivíduos.
- **Relatório**: texto de métodos montado a partir do projeto, leitura assistida dos eixos e das classes, tabelas
  formatadas para publicação e relatório HTML (também no Exportar tudo, com `metodos.md`).
- **CAH mista** (k-means + Ward) para muitos indivíduos: 20 000 indivíduos em menos de 1 s e 0,2 GB (antes 13 s e
  3,3 GB). Automática acima de 8 000 indivíduos.

### Mudou

- **Desempenho**: o ajuste dos rótulos usa um motor próprio com o algoritmo do adjustText e as mesmas posições, até
  7 vezes mais rápido; a figura aparece na hora e os rótulos se acomodam depois; os layouts ficam em cache no disco;
  só se recalcula o que depende da mudança; as tabelas são calculadas em segundo plano. No exemplo, a primeira figura
  aparece em cerca de 1 s (antes, 7,5 s).
- Os resultados dos testes continuam no painel enquanto os dados, os papéis e as classes não mudam.
- O mapa interativo usa a forma e a cor escolhidas para cada categoria.

### Corrigido

- O "salvar" da barra das figuras gravava na resolução da tela (~70 dpi); agora grava como o Exportar tudo (300 dpi).

## [0.2.0] - 2026-12-21

Testes mais rápidos, um app mais leve, uma licença copyleft e um novo endereço: <https://github.com/lucastelso/ModernMCA>.

### Mudou

- **Licença: GNU AGPL v3 ou posterior** (era MIT). O ModernMCA continua software livre, e qualquer versão distribuída,
  ou oferecida a usuários pela rede, precisa manter esta licença e vir com o código-fonte completo. A versão 0.1.0
  continua sob a licença MIT. A janela Sobre mostra a licença e o link do código-fonte.
- **Repositório renomeado** para `lucastelso/ModernMCA` (o endereço antigo redireciona).
- **Python 3.12 ou mais novo** (os pacotes levam o Python 3.14); NumPy ≥ 2.0 e pandas ≥ 2.2.2. Testado no Python 3.12,
  3.14 e 3.15, e com as versões mais antigas aceitas das dependências.
- Arrastar um rótulo não move mais os outros: o posicionamento automático é calculado para todos os rótulos, e o rótulo
  arrastado fica exatamente onde foi solto, também nas figuras exportadas.

### Desempenho

- **Testes por permutação cerca de 20 vezes mais rápidos** (24,6 s → 1,1 s nos 55 pares do exemplo fictício, com
  10 000 permutações): o χ² de todas as tabelas permutadas sai de uma vez, com as mesmas operações de ponto flutuante do
  SciPy, e as permutações são compartilhadas por todos os pares. Os p-valores são idênticos aos da versão 0.1.0.
- Redesenhar uma figura depois de arrastar um rótulo ou mudar uma cor é instantâneo (cerca de 6 s → 0,15 s): o
  posicionamento dos rótulos fica em cache.
- A janela abre na metade do tempo: o SciPy e o adjustText são carregados em segundo plano, no primeiro cálculo.

### Pacotes

- **Downloads cerca de 30% menores** (instalador do Windows 101 → 71 MB, `.deb` e `.rpm` de cerca de 150 → 102 MB,
  AppImage 134 → 109 MB): ficam de fora as bibliotecas do GTK, os plugins do Qt que o app não usa, as traduções do Qt
  para outros idiomas e a parte Python do Plotly; `.deb` e `.rpm` usam compressão xz.
- A interface também é testada num X11 virtual, em instalações limpas de Ubuntu, Debian e Fedora.

### Corrigido

- Os pacotes Linux agora levam todas as bibliotecas X11 (xcb) de que o Qt precisa: na 0.1.0 a interface não abria em
  sistemas sem `libxcb-icccm4`, `libxcb-keysyms1` ou `libxcb-shape0`.

## [0.1.0] - 2026-12-21

Primeira versão do aplicativo de desktop.

### Adicionado

- **Aplicativo de desktop** (PySide6) em português e inglês, que segue o idioma do sistema, com:
  - um assistente de importação para CSV, XLSX e ODS, como tabela de variáveis ou tabela disjuntiva 0/1, com
    agrupamento automático das colunas 0/1;
  - painéis de variáveis (papel, nome, grupo da legenda, faltantes), categorias (rótulo, passiva, forma, cor, tamanho,
    modo do rótulo), análise, classificação, elementos suplementares e testes;
  - um **seletor da taxa de inércia na barra de ferramentas: bruta, Benzécri ou Greenacre**;
  - um botão "?" em cada medida, parâmetro, teste e coluna de tabela, com a leitura do resultado atual, e um guia
    pesquisável das medidas;
  - rótulos arrastáveis salvos no projeto, recálculo em segundo plano e **Exportar tudo** (figuras em PNG 300 dpi, SVG
    e PDF, tabelas em CSV e XLSX, mapa interativo em HTML, arquivo do projeto);
  - **Ajuda → Abrir exemplo**: uma pesquisa fictícia sobre práticas culturais.
- **Núcleo estatístico** (`modernmca.core`): ACM padrão, específica (categorias passivas) e difusa; categorias
  suplementares, perfis ponderados com testes por permutação e indivíduos suplementares; CAH de Ward com consolidação,
  k sugerido pelo maior salto e descrição das classes por valores-teste; χ² com p-valores por permutação, V de Cramér,
  resíduos ajustados, Kruskal-Wallis, correlações, teste de circularidade e robustez (RV, Procrustes, concordância das
  classes).
- **Arquivo de projeto** `.acm.json` e a linha de comando: `modernmca gerar` (com `--correcao bruta|benzecri|greenacre`)
  e `modernmca --selftest`.
- **Pacotes**: instalador e zip portátil para Windows, `.deb`, `.rpm` e AppImage, compilados e testados no GitHub
  Actions.

### Corrigido (em relação aos scripts de 2026 guardados em `legado/`)

- `fit` não sobrescreve mais `n_components`, então `get_params` e `clone` funcionam.
- As taxas de inércia são calculadas para todos os eixos (planos 3 × 4 e além), e o limiar 1/Q é a mesma desigualdade
  estrita em todo lugar.
- Categorias vazias e variáveis constantes são retiradas com aviso, em vez de distorcer Q e as taxas corrigidas; os
  valores faltantes seguem uma política explícita.
- O laço de consolidação da classificação tem limite de iterações; categorias desconhecidas em `transform` são
  ignoradas com aviso.
- Os testes por permutação são vetorizados e dão os mesmos p-valores dos laços originais, com a mesma semente.
- A legenda da nuvem de categorias mostra marcadores opacos.
