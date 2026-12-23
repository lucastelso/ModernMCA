# ModernMCA: app de Análise de Correspondências Múltiplas

O plano completo está em `docs/plano_app.md` (fases 1 a 5). As fases são feitas uma por vez, no ramo `app`
(nunca direto no `main`), com revisão do autor entre elas.

## Regras

- Ambiente e dependências só com `uv` (`uv sync`, `uv run pytest`, `uv add`). Python ≥ 3.12 (o `.python-version`
  fixa a 3.14, que é a usada nos pacotes; o CI testa 3.12, 3.14, 3.15 e as versões mínimas das dependências).
- **As fixtures privadas (`tests/dados_privados/`) nunca entram no git.** O repositório é público. Nada de dados,
  resultados ou frases da dissertação em arquivos versionados: os testes de ouro leem tudo das fixtures e são pulados
  quando a pasta não existe.
- **Os testes de ouro rodam antes de cada commit**: `uv run pytest` (com `tests/dados_privados/` presente, nenhum
  teste `ouro` pode ser pulado nem falhar).
- **Strings da interface só via catálogo de tradução** (`modernmca.i18n.tr`, catálogos `i18n/pt_BR.py` e `i18n/en.py`,
  sempre com as mesmas chaves). Avisos e erros do núcleo saem como `AvisoACM`/`ErroACM` (`core/avisos.py`), com um código
  que é chave do catálogo. Os nomes de coluna das tabelas (`Dim 1`, `Contr 1`, `v.teste 1`, `pct_greenacre` etc.) são
  identificadores estáveis, usados nos testes de regressão; a interface traduz os cabeçalhos na exibição.
- Commits sem a linha `Co-Authored-By` do Claude.

## Invariantes de regressão (não mudar sem rever os testes de ouro)

- `project_supplementary_weighted`: o laço de `rng.permutation` (uma permutação por iteração, `default_rng(seed)`).
- `hierarchical_clustering`: `linkage(..., "ward")` + `fcluster(maxclust)` + o laço de consolidação tal como está
  (a árvore pode ser reaproveitada, `linkage=`, mas não recalculada de outro jeito). A CAH mista (`cah_mista`) só entra
  acima de `Analise.LIMIAR_MISTA` (8 000) indivíduos no método automático, ou quando o usuário escolhe.
- Testes de associação: as mesmas chamadas a `rng.permutation` do código da dissertação (permuta-se a segunda
  variável), o χ² de `scipy.stats.chi2_contingency` (com a correção de Yates nas tabelas 2×2, como o padrão do scipy) e
  o V de Cramér de `contingency.association` (sem correção).
- Leitura das matrizes com `dtype=str` e `index_col=0`; categoria = `f"{variavel}_{categoria}"`.

## Estrutura

- `src/modernmca/core/`: núcleo estatístico (ACM, entradas e recodificação, suplementares, CAH e CAH mista, tabelas,
  robustez, testes, `elipses.py`: elipses das subnuvens e bootstrap parcial);
- `src/modernmca/viz/`: figuras (matplotlib sem pyplot, dentro de `estilo.contexto`), `subnuvens.py` (indivíduos por
  categoria), `ajuste.py` (motor dos rótulos), `rotulos.py` (cache em memória e em disco dos layouts) e o mapa
  interativo (Plotly);
- `src/modernmca/projeto.py` (arquivo `.acm.json`), `analise.py` (executa um projeto, por etapas com assinatura:
  `executar(anterior=...)` reaproveita o que não mudou; usada pela CLI e pela interface), `exportar.py` ("Exportar
  tudo"), `relatorio.py` (texto de métodos, leitura assistida, relatório HTML; textos nas chaves `rel.*`), `cli.py`
  (`modernmca gerar`, `modernmca --selftest`);
- `src/modernmca/app/`: interface PySide6 (`modernmca-gui`): `janela.py` (janela, recálculo com atraso de 300 ms em
  QThreadPool de uma thread só, porque o matplotlib não é seguro entre threads), `paineis.py`, `painel_testes.py`,
  `assistente.py` (importação), `canvas.py` (rótulos arrastáveis com blitting, barra da figura), `comum.py` (botão
  "?", guia, tabelas ordenáveis com busca, tarefas canceláveis), `interface.py` (tela inicial, instruções, avisos,
  desfazer, recentes), `figuras.py` (construtor de figuras), `recodificar.py` (recodificação e categorias raras),
  `tema.py` (aparência clara, escura ou do sistema; cores de destaque e texto auxiliar sempre via `tema.cor` e
  `tema.texto_secundario`, nunca cores fixas, para continuarem legíveis no escuro).
  Testes estatísticos rodam em `pool_testes`; figuras e cálculos que usam matplotlib, em `pool`;
- `src/modernmca/ajuda/`: textos do botão "?" (`pt_BR.py`, `en.py`, mesmas chaves). Toda coluna de tabela, medida,
  parâmetro e teste exibido precisa de verbete nos dois idiomas (`tests/test_ajuda.py`). Os textos são próprios e
  gerais: não copiar frases nem exemplos do dossiê;
- `src/modernmca/i18n/`: catálogos; `tests/`: públicos com dados sintéticos e `test_ouro.py` com as fixtures
  privadas (inclui `tests/dados_privados/dissertacao.acm.json`, o projeto de ouro); `legado/`: versões de jun. 2026.

- `src/modernmca/exemplo.py` + `src/modernmca/exemplos/`: dados sintéticos do selftest e a pesquisa fictícia de
  práticas culturais (menu Ajuda → Abrir exemplo, capturas e README). Ao mudar o gerador, rode
  `escrever_exemplos("src/modernmca/exemplos")` (o `tests/test_exemplo.py` confere os arquivos);
- `packaging/`: PyInstaller (one-dir), AppImage/.deb/.rpm (`linux/construir.sh`, nfpm), Inno Setup (`windows/`) e o
  ícone; `.github/workflows/`: `ci.yml` (testes) e `release.yml` (tag `v*` → pacotes, `--selftest` em contêineres e
  Release, com as notas dos dois changelogs);
- `README.md` (inglês) e `README.pt-BR.md`, `docs/guide.md` e `docs/guia.md`, com as imagens de `docs/img/`, geradas por
  `scripts/capturas.py` a partir do exemplo fictício (nunca com os dados privados). `docs/plano_app.md` não é versionado.

Release: atualizar a versão em `pyproject.toml` e `src/modernmca/__init__.py`, escrever a seção da versão **nos dois
changelogs** (`CHANGELOG.md` e `CHANGELOG.pt-BR.md`; o `tests/test_changelog.py` confere), criar a tag `vX.Y.Z` e
enviá-la; o workflow publica o Release com o corpo em inglês e em português (`packaging/notas_release.py`, que junta
as seções dos changelogs e `packaging/notas_release.{en,pt-BR}.md`).

Testes da interface: `pytest-qt` em modo offscreen (`QT_QPA_PLATFORM=offscreen`); nas janelas criadas em teste,
`confirmar_ao_fechar = False` (senão o diálogo "Salvar alterações?" trava o pytest).

O ajuste automático dos rótulos usa o motor `viz/ajuste.py`, adaptação do adjustText 1.4.0 que dá as mesmas
posições bit a bit (o `tests/test_ajuste.py` e um teste de ouro conferem contra o adjustText, que fica no grupo `dev`;
não mudar o motor sem eles). São 3000 iterações até 40 rótulos, como nas figuras da dissertação, e menos acima disso
(`viz/rotulos.limite_iteracoes`). Os layouts ficam em cache em memória e em disco (só posições); os testes desligam o
cache em disco (`tests/conftest.py`).

Nos testes da interface, nenhum caminho exercitado pode abrir diálogo modal (`QMessageBox`, `exec()`): no offscreen
ele trava o pytest. Use a barra de status ou métodos que recebem o valor (ex.: `juntar_categorias(cats, novo)`).
