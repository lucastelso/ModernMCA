"""Base classes compatible with scikit-learn, which is an optional dependency.

With scikit-learn installed, `ModernMCA` inherits from `sklearn.base.BaseEstimator` and `TransformerMixin` (and works in
`Pipeline`, `clone` etc.). Without it, these minimal mixins provide `get_params`, `set_params`, `fit_transform` and the
`repr`.
"""
from __future__ import annotations

import inspect

try:  # pragma: no cover - depends on the environment
    from sklearn.base import BaseEstimator, TransformerMixin

    HAS_SKLEARN = True
except ImportError:  # pragma: no cover - exercised in a test with sklearn blocked
    HAS_SKLEARN = False

    class BaseEstimator:  # type: ignore[no-redef]
        """Subset of `sklearn.base.BaseEstimator`: parameters = arguments of `__init__`."""

        @classmethod
        def _get_param_names(cls) -> list[str]:
            signature = inspect.signature(cls.__init__)
            return sorted(p.name for p in signature.parameters.values()
                          if p.name != "self" and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD))

        def get_params(self, deep: bool = True) -> dict:
            return {name: getattr(self, name) for name in self._get_param_names()}

        def set_params(self, **params):
            valid = set(self._get_param_names())
            for name, value in params.items():
                if name not in valid:
                    raise ValueError(f"Invalid parameter {name!r} for estimator {type(self).__name__}.")
                setattr(self, name, value)
            return self

        def __repr__(self) -> str:
            defaults = {p.name: p.default for p in inspect.signature(type(self).__init__).parameters.values()}
            changed = {k: v for k, v in self.get_params().items() if defaults.get(k, inspect.Parameter.empty) != v}
            return f"{type(self).__name__}({', '.join(f'{k}={v!r}' for k, v in changed.items())})"

    class TransformerMixin:  # type: ignore[no-redef]
        def fit_transform(self, X, y=None, **fit_params):
            return self.fit(X, y, **fit_params).transform(X)

__all__ = ["BaseEstimator", "TransformerMixin", "HAS_SKLEARN"]
