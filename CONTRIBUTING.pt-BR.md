# Como contribuir com o ModernMCA

[English](CONTRIBUTING.md) · [Français](CONTRIBUTING.fr.md)

Obrigado pelo interesse no ModernMCA. Relatos de problemas, ideias, traduções, documentação e código são todos bem-vindos.

## Relatar um problema ou sugerir uma ideia

Abra uma [issue](https://github.com/lucastelso/ModernMCA/issues). Para um erro, informe:

* a versão (Ajuda › Sobre, ou `modernmca --version`) e o seu sistema;
* o que você fez, o que esperava e o que aconteceu (uma captura de tela ajuda);
* se possível, um pequeno arquivo de dados e o projeto (`.acm.json`) que reproduzem o erro. **Não compartilhe dados
  confidenciais**: algumas linhas inventadas costumam reproduzir o problema do mesmo jeito.

Dúvidas sobre como ler uma medida também são bem-vindas; os botões "?" e o [guia de uso](docs/guide.pt-BR.md) talvez já
as respondam.

## Preparar o ambiente

Você precisa do [uv](https://docs.astral.sh/uv/) e do Git. O uv instala sozinho o Python certo.

```bash
git clone https://github.com/lucastelso/ModernMCA.git
cd ModernMCA
uv sync                       # cria o .venv com todas as dependências
uv run modernmca-gui          # o programa a partir do código-fonte
uv run pytest                 # os testes
```

Os testes de ouro comparam os resultados com os de uma dissertação cujos dados são privados; sem `tests/private_data/`
eles são pulados, e isso é o esperado. Todo o resto precisa passar.

Antes de mexer no código, leia a [documentação técnica](docs/technical/index.md) (em inglês), ao menos a
[arquitetura](docs/technical/architecture.md).

## Fazer uma mudança

1. Faça um fork do repositório e crie um ramo a partir do `main` (`fix-…`, `feature-…`).
2. Mantenha a mudança focada: um pull request por assunto.
3. Acrescente ou atualize testes: a correção de um erro vem com um teste que falha sem ela.
4. Rode `uv run pytest` (os testes da interface rodam sem tela com `QT_QPA_PLATFORM=offscreen`).
5. Abra um pull request explicando o que muda e por quê. Capturas de tela ajudam nas mudanças da interface.

### Regras do código

* **Inglês** no código, nos comentários, nas docstrings, nas mensagens de commit e na documentação técnica.
* **Todo texto visível passa pelo catálogo de tradução** (`modernmca.i18n.tr`) e existe em todos os idiomas
  (`i18n/en.py`, `fr.py`, `pt_BR.py`). Se você não escreve algum idioma, ponha lá também o texto em inglês e avise no
  pull request: alguém traduz. O `tests/test_i18n.py` lista as chaves que faltam.
* Toda nova medida, parâmetro, teste ou coluna de tabela precisa de um **verbete do "?"** em `modernmca/help/` em todos
  os idiomas (o `tests/test_help.py` confere).
* Formate os números para exibição com `i18n.localize_number`; tire as cores de `app.theme.color` e
  `app.theme.secondary_text`, nunca de valores fixos.
* O núcleo estatístico (`modernmca/core/`) não usa Qt nem matplotlib. As figuras usam o matplotlib sem pyplot.
* Não mude os algoritmos listados como invariantes de regressão no `CLAUDE.md` (permutações, classificação de Ward, χ² e
  V de Cramér) sem discutir antes: eles reproduzem resultados publicados.
* Nos testes da interface, nenhum caminho pode abrir diálogo modal, e as janelas de teste usam
  `confirm_on_close = False`.
* Nunca envie dados ou resultados de pesquisas reais.

## Traduções

A interface, a ajuda e a documentação existem em inglês, francês e português do Brasil. Para melhorar uma tradução,
edite o catálogo (`src/modernmca/i18n/<idioma>.py`), os textos da ajuda (`src/modernmca/help/<idioma>.py`) ou os
documentos (`README.<idioma>.md`, `docs/guide.<idioma>.md`). Mantenha as chaves e os `{campos}` de cada mensagem. Para
acrescentar um idioma, siga [Adding a language](docs/technical/i18n-and-help.md#adding-a-language).

## Licença

O ModernMCA é software livre sob a GNU Affero General Public License, versão 3 ou posterior. Ao contribuir, você
concorda que a sua contribuição seja distribuída sob a mesma licença.

## Conduta

Seja respeitoso e construtivo. Parta do princípio da boa-fé, critique ideias e não pessoas e mantenha a conversa no
assunto. Nenhum tipo de assédio é tolerado.
