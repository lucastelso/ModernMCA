"""Arquivo de projeto `.acm.json` (esquema versionado).

Guarda tudo o que é preciso para refazer a análise e as figuras: o caminho relativo e o SHA-256 dos dados, a
leitura, os papéis das variáveis, as configurações de cada categoria, os parâmetros da ACM e da CAH, os
suplementares, os testes, as figuras e os deslocamentos manuais dos rótulos.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path

from .core.avisos import ErroACM, avisar

ESQUEMA = 1
EXTENSAO = ".acm.json"
PAPEIS = ("ativa", "suplementar", "numerica", "ignorada")


def padrao() -> dict:
    """Projeto vazio, com os valores padrão de cada seção."""
    return {
        "esquema": ESQUEMA,
        "dados": {"caminho": None, "sha256": None, "formato": "auto", "coluna_id": "auto", "separador": "auto",
                  "posicao": "auto", "planilha": 0, "agrupamento": None},
        # variável -> {"papel": ativa|suplementar|numerica|ignorada, "nome", "grupo", "faltantes"}
        "variaveis": {},
        # variável -> {valor original: valor novo} (juntar, renomear; vazio = faltante). O arquivo não muda.
        "recodificacao": {},
        # categoria -> {"rotulo", "passiva", "marcador", "cor", "tamanho", "modo_rotulo": auto|mostrar|esconder}
        "categorias": {},
        "analise": {"correcao": "greenacre", "n_eixos": 5, "plano": [0, 1], "orientacao": {}, "inverter": [],
                    "criterio_rotulos": "contrib_eixos", "valor_criterio": None, "abaixo_criterio": "esmaecer"},
        "classificacao": {"ativa": True, "n_eixos": None, "consolidar": True, "k": None, "renumerar": {},
                          "nomes": {}, "contornos": True, "metodo": "auto"},
        # ponderados: {"caminho", "sha256", "rotulos": {coluna: rótulo}, "prefixo_rotulo", "legenda"}
        # individuos: {"caminho", "sha256"}
        "suplementares": {"ponderados": None, "individuos": None, "n_perm": 10_000, "seed": 42},
        "testes": {"ativo": True, "n_perm": 10_000, "seed": 42, "pares": "todos", "classe": True,
                   "circularidade": [], "robustez": True, "limiar_redundancia": 0.7},
        "figuras": {"preset": "dissertacao", "fonte": "DejaVu Serif", "tamanho_fonte": 12, "idioma": None,
                    "titulo_legenda": None, "legenda_suplementares": None, "ajustar_rotulos": True,
                    "limites_comuns": {"margens": [0.09, 0.18, 0.09, 0.09], "relativas": True}, "lista": None,
                    # rótulos dos indivíduos nas figuras de indivíduos e no dendrograma (padrão de todas as figuras)
                    "individuos": {"rotulos": "auto", "n": 5, "medida": "contribuicao", "coluna": None,
                                   "tamanho": 10, "outras_classes": True, "forcar": {}, "folhas": 60},
                    # id da figura -> opções que valem só para ela (ex.: {"rotulos": "todos"})
                    "opcoes": {},
                    # figuras acrescentadas pelo usuário (especificações completas) e ids das figuras escondidas
                    "extras": [], "ocultas": [],
                    # variável -> ordem das categorias (trajetórias de variáveis ordinais)
                    "ordens": {},
                    "bootstrap": {"replicas": 500, "seed": 42}},
        # figura -> {elemento: [dx, dy]}
        "deslocamentos": {},
    }


def _mesclar(base: dict, novo: dict) -> dict:
    for k, v in novo.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict) and k not in ("variaveis", "categorias",
                                                                                "deslocamentos", "orientacao",
                                                                                "renumerar", "nomes", "rotulos",
                                                                                "forcar", "opcoes", "ordens"):
            _mesclar(base[k], v)
        else:
            base[k] = v
    return base


def sha256(caminho) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


class Projeto:
    """Configuração completa de uma análise. `dados` é o dicionário do arquivo; `caminho`, onde ele está salvo."""

    def __init__(self, dados: dict | None = None, caminho=None):
        self.dados = _mesclar(padrao(), copy.deepcopy(dados or {}))
        self.caminho = Path(caminho) if caminho else None
        self.avisos: list = []

    # ------------------------------------------------------------------ arquivo
    @classmethod
    def carregar(cls, caminho) -> "Projeto":
        caminho = Path(caminho)
        with open(caminho, encoding="utf-8") as f:
            bruto = json.load(f)
        esquema = bruto.get("esquema", 0)
        if esquema > ESQUEMA:
            raise ErroACM("erro.projeto_esquema", versao=esquema, suportada=ESQUEMA)
        projeto = cls(bruto, caminho)
        projeto.verificar_arquivos()
        return projeto

    def salvar(self, caminho=None) -> Path:
        """Grava o projeto; os caminhos dos dados ficam relativos à pasta do novo arquivo."""
        destino = Path(caminho) if caminho else self.caminho
        if destino is None:
            raise ErroACM("erro.projeto_sem_caminho")
        saida = copy.deepcopy(self.dados)
        for secao in self._secoes_arquivo(saida):
            if secao.get("caminho"):
                absoluto = self._absoluto(secao["caminho"])
                # sempre com "/": o projeto salvo no Windows abre no Linux e vice-versa
                secao["caminho"] = Path(os.path.relpath(absoluto, destino.parent.resolve())).as_posix()
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, "w", encoding="utf-8") as f:
            json.dump(saida, f, ensure_ascii=False, indent=2)
        self.dados = saida
        self.caminho = destino
        return destino

    @staticmethod
    def _secoes_arquivo(dados: dict) -> list[dict]:
        secoes = [dados["dados"]]
        for chave in ("ponderados", "individuos"):
            if dados["suplementares"].get(chave):
                secoes.append(dados["suplementares"][chave])
        return secoes

    def _absoluto(self, caminho) -> Path:
        caminho = Path(caminho)
        if caminho.is_absolute() or self.caminho is None:
            return caminho.resolve()
        return (self.caminho.parent / caminho).resolve()

    def caminho_dados(self, secao: dict | None = None) -> Path:
        secao = secao if secao is not None else self.dados["dados"]
        if not secao.get("caminho"):
            raise ErroACM("erro.projeto_sem_dados")
        return self._absoluto(secao["caminho"])

    def definir_dados(self, caminho, secao: dict | None = None):
        """Aponta o projeto (ou uma seção de suplementares) para um arquivo e guarda o SHA-256."""
        secao = secao if secao is not None else self.dados["dados"]
        caminho = Path(caminho).resolve()
        secao["caminho"] = str(caminho)
        secao["sha256"] = sha256(caminho)
        return secao

    def verificar_arquivos(self) -> list:
        """Avisa quando um arquivo de dados mudou desde que o projeto foi salvo (SHA-256 diferente)."""
        for secao in self._secoes_arquivo(self.dados):
            if not secao.get("caminho"):
                continue
            caminho = self._absoluto(secao["caminho"])
            if not caminho.exists():
                avisar("aviso.projeto_arquivo_ausente", self.avisos, arquivo=str(caminho))
            elif secao.get("sha256") and sha256(caminho) != secao["sha256"]:
                avisar("aviso.projeto_arquivo_mudou", self.avisos, arquivo=str(caminho))
        return self.avisos

    # --------------------------------------------------------------- consultas
    def variavel(self, nome: str) -> dict:
        return self.dados["variaveis"].get(nome, {})

    def papel(self, nome: str) -> str:
        return self.variavel(nome).get("papel", "ativa")

    def categoria(self, nome: str) -> dict:
        return self.dados["categorias"].get(nome, {})

    def rotulos(self) -> dict[str, str]:
        return {c: e["rotulo"] for c, e in self.dados["categorias"].items() if e.get("rotulo")}

    def grupos(self) -> dict[str, str]:
        """{variável: grupo de legenda} (grupo, senão o nome de exibição, senão o código da variável)."""
        return {v: e.get("grupo") or e.get("nome") or v for v, e in self.dados["variaveis"].items()}

    def deslocamentos(self, figura: str) -> dict:
        return {k: tuple(v) for k, v in self.dados["deslocamentos"].get(figura, {}).items()}

    def guardar_deslocamento(self, figura: str, elemento: str, dx: float, dy: float):
        self.dados["deslocamentos"].setdefault(figura, {})[elemento] = [float(dx), float(dy)]

    def recodificacao(self, variavel: str) -> dict:
        return dict(self.dados.get("recodificacao", {}).get(variavel, {}))

    def definir_recodificacao(self, variavel: str, trocas: dict | None):
        """Troca a recodificação de uma variável ({valor original: valor novo}; vazio ou None remove)."""
        recod = self.dados.setdefault("recodificacao", {})
        trocas = {str(k): ("" if v is None else str(v)) for k, v in (trocas or {}).items() if str(v) != str(k)}
        if trocas:
            recod[variavel] = trocas
        else:
            recod.pop(variavel, None)

    def juntar_categorias(self, variavel: str, valores_originais, atuais, novo: str):
        """Junta numa categoria `novo` os valores originais cuja categoria atual (já recodificada) está em `atuais`."""
        trocas = self.recodificacao(variavel)
        atuais = {str(a) for a in atuais}
        for original in map(str, valores_originais):
            if str(trocas.get(original, original)) in atuais:
                trocas[original] = novo
        self.definir_recodificacao(variavel, trocas)

    def opcoes_figura(self, figura: str) -> dict:
        return self.dados["figuras"]["opcoes"].get(figura, {})

    def definir_opcao_figura(self, figura: str, chave: str, valor):
        """Opção que vale só para uma figura (None volta ao padrão do painel)."""
        opcoes = self.dados["figuras"]["opcoes"]
        if valor is None:
            opcoes.get(figura, {}).pop(chave, None)
            if not opcoes.get(figura):
                opcoes.pop(figura, None)
        else:
            opcoes.setdefault(figura, {})[chave] = valor

    def forcar_rotulo_individuo(self, individuo, modo: str | None):
        """Rótulo de um indivíduo: 'mostrar', 'esconder' ou None (segue o modo escolhido)."""
        forcar = self.dados["figuras"]["individuos"]["forcar"]
        if modo is None:
            forcar.pop(str(individuo), None)
        else:
            forcar[str(individuo)] = modo

    def restaurar_rotulos(self, figura: str, elemento: str | None = None):
        """Volta um rótulo (ou todos os da figura) à posição automática."""
        if elemento is None:
            self.dados["deslocamentos"].pop(figura, None)
        else:
            self.dados["deslocamentos"].get(figura, {}).pop(elemento, None)
