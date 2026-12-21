# ModernMCA: app de Análise de Correspondências Múltiplas

O plano completo está em `docs/plano_app.md` (fases 1 a 5). As fases são feitas uma por vez, no ramo `app`
(nunca direto no `main`), com revisão do autor entre elas.

## Regras

- Ambiente e dependências só com `uv` (`uv sync`, `uv run pytest`, `uv add`). Python ≥ 3.11 (o `.python-version`
  fixa a 3.13, que é a usada nos pacotes).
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
- `hierarchical_clustering`: `linkage(..., "ward")` + `fcluster(maxclust)` + o laço de consolidação tal como está.
- Testes de associação: as mesmas chamadas a `rng.permutation` do código da dissertação (permuta-se a segunda
  variável), o χ² de `scipy.stats.chi2_contingency` (com a correção de Yates nas tabelas 2×2, como o padrão do scipy) e
  o V de Cramér de `contingency.association` (sem correção).
- Leitura das matrizes com `dtype=str` e `index_col=0`; categoria = `f"{variavel}_{categoria}"`.

## Estrutura

`src/modernmca/core/` (núcleo estatístico), `src/modernmca/i18n/` (catálogos), `tests/` (públicos com dados
sintéticos; `test_ouro.py` com as fixtures privadas), `legado/` (versões de jun. 2026, só para consulta).
