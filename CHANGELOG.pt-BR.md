# Histórico de mudanças

Todas as mudanças relevantes do ModernMCA (in English: [CHANGELOG.md](CHANGELOG.md)). O formato segue o
[Keep a Changelog](https://keepachangelog.com/pt-BR/) e o projeto usa [versionamento semântico](https://semver.org/lang/pt-BR/).
Toda versão tem uma seção nos dois arquivos; as notas do release no GitHub são montadas a partir dos dois.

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
