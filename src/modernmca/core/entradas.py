"""Leitura, detecção do formato e validação das entradas da ACM.

Dois formatos de entrada:

* **tabela de variáveis**: indivíduos nas linhas, variáveis nas colunas, categorias como valores;
* **tabela disjuntiva completa** (0/1): uma coluna por categoria. As colunas são agrupadas em variáveis pelo nome
  (`variavel=categoria`, `variavel:categoria` ou `variavel_categoria`), e o agrupamento é validado: em cada bloco, a
  soma de cada linha deve ser 1 (0 indica valor faltante).

A tabela disjuntiva é convertida em tabela de variáveis, de modo que as duas entradas passam pelo mesmo caminho
(e dão o mesmo resultado). A codificação disjuntiva usada no ajuste é própria (sem `OneHotEncoder`): as categorias
de cada variável ficam em ordem crescente e recebem o nome `f"{variavel}_{categoria}"`.
"""
from __future__ import annotations

import csv
import io
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .avisos import ErroACM, avisar

# ----------------------------------------------------------------------------------------------- faltantes
POLITICAS_FALTANTES = ("raise", "passive", "category", "drop")
_SINONIMOS_POLITICA = {
    "erro": "raise", "error": "raise", "raise": "raise",
    "passiva": "passive", "passive": "passive",
    "categoria": "category", "category": "category", "nd": "category",
    "excluir": "drop", "exclusao": "drop", "drop": "drop",
}


def nome_categoria(variavel, categoria) -> str:
    """Nome de uma categoria na tabela disjuntiva e nas tabelas de resultados."""
    return f"{variavel}_{categoria}"


def politica_faltantes(politica) -> str:
    """Normaliza o nome de uma política de faltantes (aceita os nomes em português)."""
    chave = str(politica).strip().lower()
    if chave not in _SINONIMOS_POLITICA:
        raise ErroACM("erro.politica_faltantes", politica=politica, validas=list(POLITICAS_FALTANTES))
    return _SINONIMOS_POLITICA[chave]


def politicas_por_variavel(missing, variaveis) -> dict[str, str]:
    """Política de faltantes de cada variável. `missing` é uma política única ou {variável: política}
    (as variáveis ausentes do dicionário ficam com 'raise'; a chave '*' muda esse padrão)."""
    if isinstance(missing, Mapping):
        padrao = politica_faltantes(missing.get("*", "raise"))
        return {v: politica_faltantes(missing.get(v, padrao)) for v in variaveis}
    pol = politica_faltantes(missing)
    return {v: pol for v in variaveis}


def _ordenar_niveis(valores) -> list:
    """Categorias distintas em ordem crescente (numérica se todas forem números; senão, alfabética)."""
    unicos = list(pd.unique(np.asarray(valores, dtype=object)))
    if all(isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) for v in unicos):
        return sorted(unicos)
    return sorted(unicos, key=str)


def preparar_variaveis(X: pd.DataFrame, missing="raise", missing_label="ND", avisos: list | None = None):
    """Aplica a política de faltantes e retira as variáveis constantes.

    Devolve `(X_limpo, categorias_passivas, linhas_excluidas)`:

    * 'drop': as linhas com faltante na variável saem da análise (aviso);
    * 'category': o faltante vira a categoria `missing_label` (ativa);
    * 'passive': o faltante vira a categoria `missing_label`, passiva (ACM específica);
    * 'raise': erro se houver faltante.

    Uma variável com uma só categoria (constante) não discrimina ninguém, mas aumentaria Q e distorceria o limiar
    1/Q e as taxas de Benzécri e de Greenacre: é excluída, com aviso.
    """
    X = X.astype(object).copy()
    politicas = politicas_por_variavel(missing, X.columns)

    excluir = pd.Series(False, index=X.index)
    for var, pol in politicas.items():
        if pol == "drop":
            excluir |= X[var].isna()
    excluidas = list(X.index[excluir])
    if excluidas:
        avisar("aviso.linhas_excluidas", avisos, n=len(excluidas), linhas=[str(i) for i in excluidas])
        X = X.loc[~excluir]

    com_faltante = [v for v, pol in politicas.items() if pol == "raise" and X[v].isna().any()]
    if com_faltante:
        raise ErroACM("erro.faltantes", variaveis=com_faltante)

    passivas = []
    for var, pol in politicas.items():
        if pol in ("category", "passive") and X[var].isna().any():
            n = int(X[var].isna().sum())
            X[var] = X[var].where(X[var].notna(), missing_label)
            if pol == "passive":
                passivas.append(nome_categoria(var, missing_label))
            avisar("aviso.faltantes_categoria" if pol == "category" else "aviso.faltantes_passiva", avisos,
                   variavel=var, n=n, rotulo=missing_label)

    constantes = [v for v in X.columns if X[v].nunique(dropna=True) < 2]
    if constantes:
        avisar("aviso.variavel_constante", avisos, variaveis=constantes)
        X = X.drop(columns=constantes)
    return X, passivas, excluidas


def codificar(X: pd.DataFrame):
    """Tabela disjuntiva completa de `X` (sem faltantes).

    Devolve `(Z, categorias, variaveis, niveis)`: a matriz 0/1 (float), o nome de cada coluna, a variável de cada
    coluna e as categorias (valores originais) de cada variável, na ordem das colunas.
    """
    n = len(X)
    blocos, categorias, variaveis, niveis = [], [], [], {}
    for var in X.columns:
        col = X[var]
        nv = _ordenar_niveis(col.dropna().to_numpy())
        niveis[var] = nv
        codigos = pd.Categorical(col.to_numpy(dtype=object), categories=nv).codes
        Zq = np.zeros((n, len(nv)))
        ok = codigos >= 0
        Zq[np.flatnonzero(ok), codigos[ok]] = 1.0
        blocos.append(Zq)
        categorias += [nome_categoria(var, c) for c in nv]
        variaveis += [var] * len(nv)
    Z = np.hstack(blocos) if blocos else np.zeros((n, 0))
    return Z, np.asarray(categorias), variaveis, niveis


# ------------------------------------------------------------------------------------------------- leitura
_VALORES_0 = {"0", "0.0", "0,0", "0.00"}
_VALORES_1 = {"1", "1.0", "1,0", "1.00"}


def _sniff_separador(amostra: str) -> str:
    try:
        return csv.Sniffer().sniff(amostra, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def ler_tabela(fonte, planilha=0, sep: str | None = None, encoding: str | None = None) -> pd.DataFrame:
    """Lê CSV (separador detectado), XLSX ou ODS com todas as células como texto (vazio = faltante).

    `fonte` pode ser um caminho ou um DataFrame (devolvido como cópia, com os valores convertidos em texto).
    """
    if isinstance(fonte, pd.DataFrame):
        df = fonte.copy()
        return df.astype(object).where(df.notna(), np.nan).map(lambda v: v if pd.isna(v) else str(v))
    caminho = Path(fonte)
    ext = caminho.suffix.lower()
    if ext in (".xlsx", ".xlsm", ".xls"):
        return pd.read_excel(caminho, sheet_name=planilha, dtype=str)
    if ext == ".ods":
        return pd.read_excel(caminho, sheet_name=planilha, dtype=str, engine="odf")
    bruto = caminho.read_bytes()
    encodings = [encoding] if encoding else ["utf-8-sig", "cp1252", "latin-1"]
    for enc in encodings:
        try:
            texto = bruto.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover - latin-1 decodifica qualquer sequência de bytes
        raise ErroACM("erro.encoding", arquivo=str(caminho))
    sep = sep or _sniff_separador("\n".join(texto.splitlines()[:20]))
    return pd.read_csv(io.StringIO(texto), sep=sep, dtype=str, skipinitialspace=True)


def _binaria(df: pd.DataFrame) -> pd.DataFrame | None:
    """A tabela convertida em inteiros 0/1, ou None se alguma célula não for 0 ou 1 (ou estiver vazia)."""
    if df.shape[1] == 0 or df.isna().any().any():
        return None
    valores = df.astype(str).apply(lambda s: s.str.strip())
    zeros = valores.isin(_VALORES_0)
    uns = valores.isin(_VALORES_1)
    if not (zeros | uns).all().all():
        return None
    return uns.astype(int)


def detectar_coluna_id(df: pd.DataFrame) -> str | None:
    """A primeira coluna, se ela identificar os indivíduos: valores distintos, sem vazios e que não sejam só 0/1."""
    if df.shape[1] < 2 or len(df) < 2:
        return None
    primeira = df.columns[0]
    col = df[primeira]
    if col.isna().any() or col.duplicated().any():
        return None
    if _binaria(df[[primeira]]) is not None:
        return None
    return primeira


def detectar_formato(df: pd.DataFrame) -> str:
    """'disjuntiva' se todas as células forem 0 ou 1; senão, 'variaveis'."""
    return "disjuntiva" if _binaria(df) is not None else "variaveis"


# ------------------------------------------------------------------------------------------- agrupamento
SEPARADORES = ("=", ":", "_")


def _prefixo_comum(colunas: list[str], sep: str) -> str:
    partes = [c.split(sep) for c in colunas]
    comum = []
    for pedacos in zip(*[p[:-1] for p in partes]):
        if len(set(pedacos)) != 1:
            break
        comum.append(pedacos[0])
    return sep.join(comum)


def _bloco_valido(B: pd.DataFrame) -> bool:
    somas = B.sum(axis=1)
    if not somas.isin([0, 1]).all() or not (somas == 1).any():
        return False
    return B.shape[1] >= 2 or bool((somas == 1).all())


def agrupar_colunas(df01: pd.DataFrame, separador: str = "auto", posicao: str = "auto") -> dict[str, dict[str, str]]:
    """Agrupa as colunas 0/1 em variáveis: {variável: {coluna: categoria}}.

    `separador`: '=', ':', '_' ou 'auto' ('=' ou ':' se todas as colunas o tiverem; senão '_').
    `posicao`: 'primeiro' (variável antes da primeira ocorrência), 'ultimo' (antes da última) ou 'validar'
    (padrão com '_'): os nomes das variáveis também podem ter '_', e cada variável é o menor prefixo cujas colunas
    formam um bloco válido (soma 1 por linha); o nome é o maior prefixo comum às colunas do bloco.
    """
    colunas = [str(c) for c in df01.columns]
    df01 = df01.set_axis(colunas, axis=1)
    if separador == "auto":
        separador = next((s for s in ("=", ":") if all(s in c for c in colunas)), "_")
    if separador not in SEPARADORES:
        raise ErroACM("erro.separador", separador=separador, validos=list(SEPARADORES))
    if posicao == "auto":
        posicao = "validar" if separador == "_" else "primeiro"

    grupos: dict[str, dict[str, str]] = {}
    if posicao in ("primeiro", "ultimo"):
        for c in colunas:
            if separador not in c:
                raise ErroACM("erro.coluna_sem_separador", coluna=c, separador=separador)
            var, cat = c.split(separador, 1) if posicao == "primeiro" else c.rsplit(separador, 1)
            grupos.setdefault(var, {})[c] = cat
        for var, mapa in grupos.items():
            if (df01[list(mapa)].sum(axis=1) > 1).any():
                raise ErroACM("erro.bloco_invalido", variavel=var)
        return grupos
    if posicao != "validar":
        raise ErroACM("erro.posicao_separador", posicao=posicao)

    prefixos: dict[str, list[str]] = {}
    for c in colunas:
        partes = c.split(separador)
        for k in range(1, len(partes)):
            prefixos.setdefault(separador.join(partes[:k]), []).append(c)
    restantes = set(colunas)
    ordem = sorted(prefixos, key=lambda p: (p.count(separador), colunas.index(prefixos[p][0])))
    for p in ordem:
        bloco = [c for c in prefixos[p] if c in restantes]
        if not bloco or not _bloco_valido(df01[bloco]):
            continue
        var = _prefixo_comum(bloco, separador) if len(bloco) > 1 else p
        if var in grupos:
            var = p
        grupos[var] = {c: c[len(var) + len(separador):] for c in bloco}
        restantes -= set(bloco)
    if restantes:
        raise ErroACM("erro.agrupamento", colunas=[c for c in colunas if c in restantes])
    return dict(sorted(grupos.items(), key=lambda kv: colunas.index(next(iter(kv[1])))))


def disjuntiva_para_variaveis(df01: pd.DataFrame, grupos: Mapping[str, Mapping[str, str]],
                              avisos: list | None = None) -> pd.DataFrame:
    """Converte a tabela 0/1 em tabela de variáveis. Coluna só com zeros (categoria vazia) é retirada, com aviso;
    linha sem nenhuma categoria num bloco vira faltante (aviso); linha com mais de uma é erro."""
    df01 = df01.set_axis([str(c) for c in df01.columns], axis=1)
    dados = {}
    for var, mapa in grupos.items():
        cols = list(mapa)
        B = df01[cols].to_numpy(dtype=int)
        vazias = [c for j, c in enumerate(cols) if B[:, j].sum() == 0]
        if vazias:
            avisar("aviso.coluna_vazia", avisos, colunas=vazias)
        somas = B.sum(axis=1)
        if (somas > 1).any():
            raise ErroACM("erro.bloco_invalido", variavel=var)
        if (somas == 0).any():
            avisar("aviso.linhas_sem_categoria", avisos, variavel=var, n=int((somas == 0).sum()))
        cats = np.array([mapa[c] for c in cols], dtype=object)
        dados[var] = np.where(somas == 1, cats[B.argmax(axis=1)], None)
    return pd.DataFrame(dados, index=df01.index).astype(object).where(lambda d: d.notna(), np.nan)


def recodificar(variaveis: pd.DataFrame, mapa: Mapping[str, Mapping[str, str]] | None) -> pd.DataFrame:
    """Aplica a recodificação do projeto: {variável: {valor original: valor novo}}.

    Vários valores com o mesmo valor novo viram uma categoria só (juntar); um valor novo vazio vira faltante. O
    arquivo de dados não muda: a recodificação é refeita a cada leitura. Sem mapa, devolve a própria tabela."""
    if not mapa or not any(mapa.values()):
        return variaveis
    V = variaveis.copy()
    for var, trocas in mapa.items():
        if var not in V.columns or not trocas:
            continue
        trocas = {str(k): v for k, v in trocas.items()}

        def novo(valor, trocas=trocas):
            if pd.isna(valor):
                return valor
            v = trocas.get(str(valor), valor)
            return np.nan if v is None or (isinstance(v, str) and not v.strip()) else (v.strip() if isinstance(v, str) else v)

        V[var] = V[var].map(novo).astype(object)
    return V


def papel_sugerido(coluna: pd.Series, max_categorias: int = 15) -> str:
    """Papel inicial de uma coluna: 'numerica' (números com mais de `max_categorias` valores distintos),
    'ignorada' (um valor distinto por linha, como um código) ou 'ativa'."""
    validos = coluna.dropna()
    distintos = validos.nunique()
    numeros = pd.to_numeric(validos.astype(str).str.replace(",", ".", regex=False), errors="coerce")
    if len(validos) and numeros.notna().all() and distintos > max_categorias:
        return "numerica"
    if len(validos) > 2 and distintos == len(coluna):
        return "ignorada"
    return "ativa"


# ------------------------------------------------------------------------------------------------ carga
@dataclass
class Leitura:
    """Resultado de `carregar`: a tabela de variáveis pronta para a ACM e o que foi detectado."""

    variaveis: pd.DataFrame
    formato: str
    coluna_id: str | None
    agrupamento: dict[str, dict[str, str]] | None
    bruta: pd.DataFrame
    avisos: list = field(default_factory=list)


def carregar(fonte, formato: str = "auto", coluna_id="auto", separador: str = "auto", posicao: str = "auto",
             planilha=0, agrupamento: Mapping[str, Mapping[str, str]] | None = None) -> Leitura:
    """Lê um arquivo (ou DataFrame), detecta a coluna de identificação e o formato e devolve a tabela de variáveis.

    `coluna_id`: 'auto', None (sem identificador) ou o nome da coluna. `formato`: 'auto', 'disjuntiva' ou
    'variaveis'. `agrupamento` (opcional) substitui o agrupamento automático das colunas 0/1.
    Se a tabela é 0/1 mas as colunas não formam blocos válidos, ela é lida como tabela de variáveis (aviso).
    """
    avisos: list = []
    bruta = ler_tabela(fonte, planilha=planilha)
    bruta.columns = [str(c) for c in bruta.columns]
    if coluna_id == "auto":
        coluna_id = detectar_coluna_id(bruta)
    if coluna_id is not None:
        if coluna_id not in bruta.columns:
            raise ErroACM("erro.coluna_inexistente", coluna=coluna_id)
        dados = bruta.set_index(coluna_id)
        if dados.index.duplicated().any():
            raise ErroACM("erro.id_duplicado", coluna=coluna_id,
                          valores=list(dados.index[dados.index.duplicated()].unique()[:5]))
    else:
        dados = bruta.copy()
        dados.index = pd.RangeIndex(1, len(dados) + 1)
    dados = dados.dropna(how="all")

    automatico = formato == "auto"
    if automatico:
        formato = detectar_formato(dados)
    if formato == "disjuntiva":
        df01 = _binaria(dados)
        if df01 is None:
            raise ErroACM("erro.nao_binaria")
        try:
            grupos = dict(agrupamento) if agrupamento is not None else agrupar_colunas(df01, separador, posicao)
        except ErroACM as erro:
            if agrupamento is not None or not automatico or erro.codigo != "erro.agrupamento":
                raise
            avisar("aviso.binaria_como_variaveis", avisos, colunas=erro.contexto.get("colunas", []))
            return Leitura(dados.astype(object).where(dados.notna(), np.nan), "variaveis", coluna_id, None, bruta, avisos)
        variaveis = disjuntiva_para_variaveis(df01, grupos, avisos)
        return Leitura(variaveis, "disjuntiva", coluna_id, grupos, bruta, avisos)
    if formato != "variaveis":
        raise ErroACM("erro.formato", formato=formato)
    variaveis = dados.astype(object).map(lambda v: v.strip() if isinstance(v, str) else v)
    variaveis = variaveis.where(variaveis.notna() & (variaveis != ""), np.nan)
    return Leitura(variaveis, "variaveis", coluna_id, None, bruta, avisos)
