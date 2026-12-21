# Histórico de mudanças

Todas as mudanças relevantes do ModernMCA (in English: [CHANGELOG.md](CHANGELOG.md)). O formato segue o
[Keep a Changelog](https://keepachangelog.com/pt-BR/) e o projeto usa [versionamento semântico](https://semver.org/lang/pt-BR/).
Toda versão tem uma seção nos dois arquivos; as notas do release no GitHub são montadas a partir dos dois.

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
