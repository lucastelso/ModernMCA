<p align="center">
  <img src="packaging/icons/modernmca_128.png" width="96" alt="Ícone do ModernMCA">
</p>

<h1 align="center">ModernMCA</h1>

<p align="center">
  <b>Análise de Correspondências Múltiplas no seu computador: da planilha às figuras prontas para publicação, sem programar.</b><br>
  Um aplicativo de desktop para Windows e Linux e uma biblioteca Python com a interface do scikit-learn.
</p>

<p align="center">
  <a href="https://github.com/lucastelso/ModernMCA/releases/latest"><img alt="Versão mais recente" src="https://img.shields.io/github/v/release/lucastelso/ModernMCA?label=baixar&color=2ca02c"></a>
  <a href="https://github.com/lucastelso/ModernMCA/actions/workflows/ci.yml"><img alt="Testes" src="https://github.com/lucastelso/ModernMCA/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-1f77b4">
  <a href="LICENSE"><img alt="Licença AGPL-3.0" src="https://img.shields.io/badge/licen%C3%A7a-AGPL--3.0-blue"></a>
  <img alt="Português, inglês e francês" src="https://img.shields.io/badge/interface-Portugu%C3%AAs%20%7C%20English%20%7C%20Fran%C3%A7ais-ff7f0e">
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.fr.md">Français</a> · <b>Português</b> · <a href="docs/guide.pt-BR.md">Guia de uso</a> · <a href="CHANGELOG.pt-BR.md">Mudanças</a>
</p>

![Janela principal do ModernMCA: a nuvem de categorias e o seletor da taxa de inércia na barra de ferramentas](docs/img/window_categories_pt.png)

---

## O que ele faz

Abra uma tabela com os indivíduos nas linhas e as variáveis categóricas nas colunas, ou uma tabela disjuntiva completa
(0/1). O ModernMCA faz a análise, desenha as figuras e preenche as tabelas enquanto você ajusta as opções. Cada
mudança é recalculada em segundo plano.

| | |
|---|---|
| **Entradas** | CSV, XLSX e ODS. Tabela de variáveis ou tabela disjuntiva 0/1 (as colunas 0/1 são agrupadas em variáveis automaticamente, e você pode revisar o agrupamento). Política explícita para os valores faltantes. **Recodificação no projeto** (juntar, renomear, tratar como faltante) e um guia para as categorias raras (< 5%), sem mexer no arquivo de dados. |
| **ACM** | Padrão, **ACM específica** (categorias passivas, Le Roux e Rouanet) e codificação difusa. Taxas de inércia **bruta**, de **Benzécri** ou de **Greenacre**, escolhidas na barra de ferramentas. |
| **Elementos suplementares** | Variáveis categóricas e numéricas, indivíduos suplementares e um arquivo de pesos (por exemplo, clientes × clusters) projetado com teste de permutação. |
| **Classificação** | CAH de Ward nos primeiros eixos, número de classes sugerido pelo maior salto, consolidação opcional, caracterização das classes por valor-teste e indivíduos típicos e desviantes. CAH mista (k-means + Ward) para dezenas de milhares de indivíduos. |
| **Testes** | χ² com p-valor por permutação, V de Cramér, resíduos ajustados, mapa de calor de todos os pares, classe × variável, teste de circularidade, Kruskal-Wallis e correlações para as numéricas e robustez (retirando uma variável de cada vez). |
| **Ajuda em cada número** | Um botão **"?"** ao lado de cada medida, parâmetro, teste e coluna de tabela explica o que ela mede, como ler, quais são os cuidados e a referência. Quando já há resultado, acrescenta uma linha como "V = 0,41: associação moderada pela convenção de Cohen (1988)". |
| **Figuras** | Nuvens de categorias e de indivíduos, contornos das classes, uma figura por classe, dendrograma, saltos, autovalores e mapa de calor das associações. **Indivíduos por categoria** com elipses de concentração e de confiança, **trajetórias** de variáveis ordinais, **elipses de bootstrap** das categorias e qualquer plano (1 × 3, 2 × 3…). Escolha a forma, a cor e o rótulo de cada categoria, escolha quais **indivíduos recebem rótulo** (típicos, de fronteira, de maior contribuição, escolhidos à mão) e **arraste os rótulos** com o mouse. As figuras aparecem na hora; os layouts dos rótulos ficam em cache. |
| **Relatório** | Um **parágrafo de métodos** montado a partir do projeto, um rascunho da **leitura dos eixos e das classes**, tabelas prontas para publicação e um relatório HTML num único arquivo. |
| **Exportar tudo** | Um clique grava as figuras (PNG 300 dpi, SVG, PDF), todas as tabelas (CSV e uma pasta de trabalho XLSX), um mapa interativo em HTML, o relatório e o arquivo do projeto. |
| **Reprodutível** | A análise inteira fica num pequeno arquivo de projeto `.acm.json`, que a linha de comando refaz (`modernmca generate`). |

<table>
  <tr>
    <td width="50%"><img src="docs/img/window_clusters_pt.png" alt="Classificação: indivíduos com os contornos das classes e a caracterização de cada classe"></td>
    <td width="50%"><img src="docs/img/window_tests_pt.png" alt="Painel Testes: qui-quadrado, p-valor por permutação, V de Cramér e o mapa de calor de todos os pares"></td>
  </tr>
  <tr>
    <td align="center"><sub>CAH de Ward nos primeiros eixos, com a caracterização de cada classe</sub></td>
    <td align="center"><sub>Testes de associação com p-valor por permutação</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/wizard_pt.png" alt="Assistente de importação"></td>
    <td width="50%"><img src="docs/img/help_pt.png" alt="Janela de ajuda do V de Cramér"></td>
  </tr>
  <tr>
    <td align="center"><sub>O assistente de importação detecta o formato e a coluna de identificação</sub></td>
    <td align="center"><sub>Cada "?" explica a medida e lê o seu resultado</sub></td>
  </tr>
</table>

## Baixar

Pegue os arquivos na **[versão mais recente](https://github.com/lucastelso/ModernMCA/releases/latest)**.

| Sistema | Arquivo | Como instalar |
|---|---|---|
| Windows 10/11 (64 bits) | `ModernMCA-…-windows-x64-setup.exe` | Rode o instalador. Ele ainda não tem assinatura de código, então o SmartScreen avisa na primeira vez: **Mais informações → Executar assim mesmo**. Há também um `.zip` portátil. |
| Ubuntu, Debian, Mint | `modernmca_…_amd64.deb` | `sudo apt install ./modernmca_…_amd64.deb` |
| Fedora, openSUSE, RHEL | `modernmca-…x86_64.rpm` | `sudo dnf install ./modernmca-…x86_64.rpm` |
| Qualquer Linux de 2022 em diante | `ModernMCA-…-x86_64.AppImage` | `chmod +x ModernMCA-*.AppImage` e rode |

Depois de instalar, abra **Ajuda → Abrir exemplo** para carregar uma pesquisa fictícia de práticas culturais e
experimentar todos os painéis. A interface segue o idioma (português, inglês ou francês) e a aparência do sistema; em
**Arquivo → Preferências** dá para trocar o idioma e escolher entre clara e escura (também em **Exibir →
Aparência**).

<details>
<summary><b>Instalar a partir do código (qualquer sistema com Python 3.12+)</b></summary>

```bash
# com o uv (https://docs.astral.sh/uv/)
uv tool install git+https://github.com/lucastelso/ModernMCA
modernmca-gui                # o aplicativo
modernmca --selftest         # confere a instalação

# ou com o pip, num ambiente virtual
pip install git+https://github.com/lucastelso/ModernMCA
```
</details>

## Galeria

Estas figuras saíram do exemplo fictício que acompanha o programa (Ajuda → Abrir exemplo). Nenhuma linha de código: são
os arquivos gravados por **Exportar tudo**.

<table>
  <tr>
    <td width="50%"><img src="docs/img/fig_categories_cloud_pt.png" alt="Nuvem de categorias"></td>
    <td width="50%"><img src="docs/img/fig_individuals_cloud_pt.png" alt="Nuvem de indivíduos com as classes"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/img/fig_dendrogram_pt.png" alt="Dendrograma"></td>
    <td width="50%"><img src="docs/img/fig_associations_pt.png" alt="Mapa de calor do V de Cramér"></td>
  </tr>
</table>

## Linha de comando

```bash
modernmca generate projeto.acm.json --output resultados/       # todas as figuras, tabelas e o mapa em HTML
modernmca generate projeto.acm.json --output resultados/ --correction benzecri --formats png,pdf
modernmca --language en generate projeto.acm.json --output resultados/ --no-tests
modernmca --selftest                                          # roda uma análise pequena de ponta a ponta
```

No Windows, o programa de linha de comando é o `modernmca-cli.exe`, na pasta de instalação.

## Biblioteca Python

O `ModernMCA` é um transformador do scikit-learn (`fit`, `transform`, `get_params`) e funciona dentro de pipelines.

```python
from modernmca import ModernMCA
from modernmca.core import stattests
from modernmca.example import cultural_survey        # o exemplo fictício

df = cultural_survey()
ativas = ["Escolaridade", "Renda", "Música", "Leitura", "Museus", "Férias", "Esporte", "Jornal"]

acm = ModernMCA(n_components=5, correction="greenacre").fit(df[ativas])   # ou "benzecri", "none" (bruta)
acm.eigenvalues_table()          # autovalor e taxas bruta, de Benzécri e de Greenacre (e acumuladas)
acm.category_table(n=2)          # n, massa, distância ao centro, coordenadas, contribuições, cos², valor-teste
acm.variable_eta2()              # razão de correlação de cada variável com cada eixo
acm.row_coordinates()            # coordenadas dos indivíduos

acm.project_supplementary_categorical(df[["Sexo", "Faixa etária"]])
classes = acm.hierarchical_clustering(n_clusters=4, consolidate=True)

r = stattests.association(df["Música"], df["Escolaridade"], n_perm=9999, seed=42)
r.summary()   # n, χ², gl, p assintótico, p por permutação, V de Cramér, % de esperadas < 5
```

ACM específica: `ModernMCA(passive_categories=["Renda_baixa", ...])`. Faltantes: `missing="passiva"`, `"categoria"`,
`"excluir"` ou `"erro"` (ou os nomes em inglês).

Para usar o ModernMCA dentro de outro programa (dados em memória, mensagens próprias, componentes da interface), veja
[docs/technical/embedding.md](docs/technical/embedding.md) (em inglês).

## Métodos

* **A tabela disjuntiva e a métrica do χ².** A tabela categórica *X* (N indivíduos × Q variáveis) vira a tabela
  disjuntiva completa *Z* (N × J categorias). A ACM é a análise de correspondências de *Z*: a decomposição em valores
  singulares dos resíduos padronizados *S = (P − rcᵀ) / √(rcᵀ)*, com *P = Z / NQ*, dá os autovalores λ e as
  coordenadas dos indivíduos e das categorias. Cada categoria fica no baricentro dos indivíduos que a escolheram (a
  menos do fator 1/√λ).
* **Taxas de inércia.** A tabela disjuntiva cria dimensões artificiais, e por isso as taxas brutas (λ / Σλ) subestimam
  os primeiros eixos. **Benzécri** fica só com os eixos com λ > 1/Q e os reavalia como
  λ̃ = (Q/(Q−1))² (λ − 1/Q)²; a taxa é λ̃ / Σλ̃. **Greenacre** divide os mesmos λ̃ pela inércia dos blocos fora da
  diagonal da tabela de Burt, (Q/(Q−1)) (Σλ² − (J−Q)/Q²). Coordenadas, contribuições e classes são as mesmas nas três
  escolhas: só muda a porcentagem informada.
* **ACM específica** (Le Roux e Rouanet, 2010): as categorias passivas (não resposta, categorias raras ou pouco
  informativas) saem do cálculo dos eixos, mas as massas continuam as da tabela completa. As taxas modificadas usam a
  média dos autovalores como limiar.
* **Elementos suplementares**: categorias no baricentro dos seus indivíduos, com valor-teste (Lebart, Morineau e
  Piron, 1995); perfis ponderados com p-valor por permutação; novos indivíduos pela fórmula de transição.
* **Classificação**: método de Ward (1963) nos eixos acima do limiar, número de classes sugerido pelo maior salto nas
  alturas de fusão e consolidação opcional, realocando cada indivíduo ao centro mais próximo.
* **Testes**: χ² com p-valor por permutação de Monte Carlo, (b + 1)/(n_perm + 1) (Good, 2005); V de Cramér (Cramér,
  1946), lido pelas convenções de Cohen (1988); resíduos padronizados ajustados (Agresti); Kruskal-Wallis (1952);
  correlações de Pearson e de Spearman com p-valor por permutação; coeficiente RV (Robert e Escoufier, 1976) na
  robustez.

<details>
<summary><b>Referências</b></summary>

* AGRESTI, A. *An introduction to categorical data analysis*. 3. ed. Hoboken: Wiley, 2019.
* BENZÉCRI, J.-P. Sur le calcul des taux d'inertie dans l'analyse d'un questionnaire. *Les Cahiers de l'Analyse des Données*, v. 4, n. 3, p. 377–378, 1979.
* BUSSAB, W. O.; MORETTIN, P. A. *Estatística básica*. 9. ed. São Paulo: Saraiva, 2017.
* COHEN, J. *Statistical power analysis for the behavioral sciences*. 2. ed. Hillsdale: Erlbaum, 1988.
* CRAMÉR, H. *Mathematical methods of statistics*. Princeton: Princeton University Press, 1946.
* GOOD, P. *Permutation, parametric and bootstrap tests of hypotheses*. 3. ed. Nova York: Springer, 2005.
* GREENACRE, M. *Correspondence analysis in practice*. 3. ed. Boca Raton: Chapman & Hall/CRC, 2017.
* KRUSKAL, W. H.; WALLIS, W. A. Use of ranks in one-criterion variance analysis. *JASA*, v. 47, n. 260, p. 583–621, 1952.
* LE ROUX, B.; ROUANET, H. *Multiple correspondence analysis*. Thousand Oaks: Sage, 2010.
* LEBART, L.; MORINEAU, A.; PIRON, M. *Statistique exploratoire multidimensionnelle*. Paris: Dunod, 1995.
* ROBERT, P.; ESCOUFIER, Y. A unifying tool for linear multivariate statistical methods: the RV-coefficient. *Applied Statistics*, v. 25, n. 3, p. 257–265, 1976.
* WARD JUNIOR, J. H. Hierarchical grouping to optimize an objective function. *JASA*, v. 58, n. 301, p. 236–244, 1963.
</details>

## Obras de referência e fundamento epistemológico

A ACM não é só um algoritmo: é a espinha dorsal matemática da Análise Geométrica de Dados (AGD), profundamente ligada à teoria sociológica. Para entender a profundidade do que a ACM pode revelar, vale muito estudar as aplicações abaixo:

* **Pierre Bourdieu:** Bourdieu transformou a ACM de ferramenta puramente estatística em instrumento teórico. Em obras como *"A Distinção"* (1979) e *"Homo Academicus"* (1984), ele usou a ACM para construir empiricamente as noções de "espaço social" e de "campo". Para Bourdieu, as distâncias espaciais geradas pela ACM representam distâncias sociais: mostram como os capitais econômico, cultural e social se distribuem e como moldam o habitus e o estilo de vida.

* **Frédéric Lebaron:** Figura de destaque da Análise Geométrica de Dados contemporânea, Lebaron ampliou as tradições de Benzécri e de Bourdieu. Seus trabalhos aplicam com rigor a ACM a campos como a sociologia econômica e mostram como crenças macroeconômicas e estruturas institucionais de poder (por exemplo, banqueiros centrais e elites econômicas) podem ser mapeadas geometricamente, ligando estruturas algébricas robustas à interpretação sociológica. **(Lebaron, F. (2001). Economists and the economic order: the field of economists and the field of power in France. *European Societies*, 3(1), 91–110. <https://doi.org/10.1080/14616690120046969>)**

* **Elisa Klüger:** Mostrando a força da ACM na análise do Estado e das instituições, Klüger reconstrói o Banco Nacional de Desenvolvimento Econômico e Social (BNDES) como um espaço social. O trabalho mapeia as grandes inflexões de política entre o neoliberalismo (privatizações) e o desenvolvimentismo liderado pelo Estado (investimento público) nos anos 1990 e 2000, a partir das trajetórias dos presidentes e diretores do banco. Ao projetar geometricamente as propriedades sociais desses agentes (pela ACM) e cruzá-las com a análise de redes, Klüger mostra como as mudanças macro na política econômica se enraízam nos perfis e nas clivagens da elite burocrática. É uma aula de sociologia relacional aplicada às instituições econômicas. **(Klüger, E. (2018). Mapping the Inflections in the Policies of the Brazilian National Economic and Social Development Bank during the 1990s and 2000s within Social Spaces and Networks. *Historical Social Research*, 43(3), 274–302. <https://doi.org/10.12759/hsr.43.2018.3.274-302>)**

* **Rodrigo Cantu:** Investiga as clivagens políticas e ideológicas da elite empresarial brasileira durante a ascensão da extrema direita no fim dos anos 2010. Aplicando a ACM a uma base original de atores empresariais, o estudo mapeia a oposição estrutural entre apoiadores e críticos do governo. A projeção geométrica mostra que o alinhamento político é fortemente mediado pelo volume e pela estrutura do capital: os apoiadores se ligam sobretudo a empresas menores e a menos capital cultural, enquanto o grupo mais heterogêneo dos críticos está inserido em grandes empresas e em mais recursos culturais. É um exemplo claro do uso da ACM para revelar os determinantes sociais latentes da polarização política contemporânea. **(Cantu, R. (2024). Clivagens emergentes no mundo empresarial brasileiro: Apoiadores e críticos da extrema direita. *Tempo Social*, 36(3), 47–75. <https://doi.org/10.11606/0103-2070.ts.2024.226295>)**

## Desenvolvimento

Contribuições são bem-vindas: veja o **[CONTRIBUTING.pt-BR.md](CONTRIBUTING.pt-BR.md)** (como relatar um problema,
preparar o ambiente, as regras do código e as traduções) e a **[documentação técnica](docs/technical/index.md)**, em
inglês (arquitetura, fluxo da análise, arquivo de projeto, traduções, figuras, interface, testes e empacotamento).

```bash
uv sync                                  # ambiente (Python 3.14 por padrão)
uv run pytest                            # testes (os de regressão contra dados privados são pulados sem eles)
uv run modernmca-gui                     # o aplicativo a partir do código
QT_QPA_PLATFORM=offscreen uv run python scripts/screenshots.py docs/img     # refaz as capturas de tela
uv run --group packaging pyinstaller packaging/pyinstaller/modernmca.spec --noconfirm
packaging/linux/build.sh             # AppImage, .deb e .rpm a partir de dist/modernmca
```

Uma tag `v*` compila os pacotes de Linux e Windows no GitHub Actions, roda o `--selftest` em cada um (inclusive o
`.deb` no Ubuntu e no Debian, o `.rpm` no Fedora e o AppImage no Ubuntu 22.04) e publica o release. Os textos da
interface ficam em `src/modernmca/i18n/` e os da ajuda em `src/modernmca/help/`, sempre em todos os idiomas.

## Licença

Copyright © 2026 Lucas ([github.com/lucastelso](https://github.com/lucastelso)).

O ModernMCA é software livre sob a **GNU Affero General Public License, versão 3 ou (a seu critério) qualquer versão
posterior** (ver [LICENSE](LICENSE)). Você pode usá-lo, estudá-lo, modificá-lo e compartilhá-lo, inclusive
comercialmente, mas qualquer versão que distribuir, ou oferecer a usuários pela rede, precisa manter esta licença e
vir acompanhada do código-fonte completo: o programa e seus derivados não podem virar software fechado. A versão 0.1.0
foi publicada sob a licença MIT.

Os pacotes incluem o Qt, via PySide6, sob a LGPL-3.0, e outras bibliotecas de código aberto; ver
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
