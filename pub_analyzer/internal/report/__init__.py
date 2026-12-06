"""Functions to make reports.

Deprecated:
    `make_author_report` and `make_institution_report` stay importable from here for code
    written against earlier versions, which the documentation pointed at this module. Use
    [`AsyncPubAnalyzer`][pub_analyzer.api.AsyncPubAnalyzer] or
    [`PubAnalyzer`][pub_analyzer.api.PubAnalyzer] instead.
"""

import functools
import warnings
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from pub_analyzer.internal.openalex.urls import FromDate, ToDate
from pub_analyzer.internal.report import builder

__all__ = [
    "FromDate",
    "ToDate",
    "make_author_report",
    "make_institution_report",
]

_P = ParamSpec("_P")
_R = TypeVar("_R")


def _deprecated(name: str, replacement: str) -> Callable[[Callable[_P, _R]], Callable[_P, _R]]:
    """Warn on every call that a function is deprecated, then call it.

    Args:
        name: Name of the deprecated function, as imported from this module.
        replacement: What to use instead, named in the warning.

    Returns:
        Decorator wrapping the deprecated function.

    Info:
        The wrapper is not a coroutine function, even around one: it hands back the
        coroutine to await. That way the warning is raised by the call itself and points at
        the caller's line, instead of at the event loop running the coroutine.
    """

    def decorate(function: Callable[_P, _R]) -> Callable[_P, _R]:
        @functools.wraps(function)
        def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
            warnings.warn(
                f"pub_analyzer.internal.report.{name} is deprecated and will be removed in a future release. Use {replacement} instead.",
                DeprecationWarning,
                stacklevel=2,
            )
            return function(*args, **kwargs)

        return wrapper

    return decorate


make_author_report = _deprecated("make_author_report", "pub_analyzer.AsyncPubAnalyzer.author_report")(builder.make_author_report)
make_institution_report = _deprecated("make_institution_report", "pub_analyzer.AsyncPubAnalyzer.institution_report")(
    builder.make_institution_report
)
