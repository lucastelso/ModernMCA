"""Classes base compatíveis com o scikit-learn, que é dependência opcional.

Com o scikit-learn instalado, `ModernMCA` herda de `sklearn.base.BaseEstimator` e `TransformerMixin` (e funciona em
`Pipeline`, `clone` etc.). Sem ele, estes mixins mínimos oferecem `get_params`, `set_params`, `fit_transform` e o `repr`.
"""
from __future__ import annotations

import inspect

try:  # pragma: no cover - depende do ambiente
    from sklearn.base import BaseEstimator, TransformerMixin

    TEM_SKLEARN = True
except ImportError:  # pragma: no cover - exercitado em teste com o sklearn bloqueado
    TEM_SKLEARN = False

    class BaseEstimator:  # type: ignore[no-redef]
        """Subconjunto de `sklearn.base.BaseEstimator`: parâmetros = argumentos de `__init__`."""

        @classmethod
        def _get_param_names(cls) -> list[str]:
            assinatura = inspect.signature(cls.__init__)
            return sorted(p.name for p in assinatura.parameters.values()
                          if p.name != "self" and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD))

        def get_params(self, deep: bool = True) -> dict:
            return {nome: getattr(self, nome) for nome in self._get_param_names()}

        def set_params(self, **params):
            validos = set(self._get_param_names())
            for nome, valor in params.items():
                if nome not in validos:
                    raise ValueError(f"Invalid parameter {nome!r} for estimator {type(self).__name__}.")
                setattr(self, nome, valor)
            return self

        def __repr__(self) -> str:
            padroes = {p.name: p.default for p in inspect.signature(type(self).__init__).parameters.values()}
            mudados = {k: v for k, v in self.get_params().items() if padroes.get(k, inspect.Parameter.empty) != v}
            return f"{type(self).__name__}({', '.join(f'{k}={v!r}' for k, v in mudados.items())})"

    class TransformerMixin:  # type: ignore[no-redef]
        def fit_transform(self, X, y=None, **fit_params):
            return self.fit(X, y, **fit_params).transform(X)

__all__ = ["BaseEstimator", "TransformerMixin", "TEM_SKLEARN"]
