"""Translation of HTTPX2 failures into [Pub Analyzer errors][pub_analyzer.errors]."""

import re
from collections.abc import Iterator
from contextlib import contextmanager

import httpx2

from pub_analyzer.errors import AuthenticationError, NetworkError, NotFoundError, OpenAlexError, PubAnalyzerError, RateLimitError
from pub_analyzer.internal.config import config_path
from pub_analyzer.internal.openalex.client import API_KEY_ENV_VAR, API_KEY_PARAM, API_KEY_SETTINGS_URL, redact_api_key

AUTHENTICATION_STATUS_CODES = frozenset({httpx2.codes.UNAUTHORIZED, httpx2.codes.FORBIDDEN, httpx2.codes.CONFLICT})
"""Statuses OpenAlex answers with when a key is missing, rejected, or not allowed to make a request."""

_API_KEY_IN_TEXT = re.compile(rf"({API_KEY_PARAM}=)[^&\s'\"]+")
"""An API key carried by a URL anywhere in a message."""


def _scrub(text: str) -> str:
    """Hide any API key a message carries, as part of a URL it quotes.

    Args:
        text: Message, possibly quoting an authenticated URL.

    Returns:
        The message with every API key replaced by a placeholder.
    """
    return _API_KEY_IN_TEXT.sub(r"\1REDACTED", text)


def _request_url(exc: httpx2.HTTPError) -> str | None:
    """Get the URL a failed request was for, with the API key redacted.

    Args:
        exc: Failure, which may not carry its request.

    Returns:
        Redacted URL, or `None` when the failure does not say.
    """
    try:
        return redact_api_key(exc.request.url)
    except RuntimeError:
        return None


def _status_error(exc: httpx2.HTTPStatusError) -> OpenAlexError:
    """Pick the error matching the status OpenAlex answered with.

    Args:
        exc: Error status received.

    Returns:
        Error explaining the status.
    """
    status_code = exc.response.status_code
    status = f"{status_code} {httpx2.codes.get_reason_phrase(status_code)}".strip()
    url = _request_url(exc) or ""

    if status_code in AUTHENTICATION_STATUS_CODES:
        message = (
            f"OpenAlex rejected the request ({status}). The API key is missing, invalid, or not allowed to make it."
            f" Get a key from {API_KEY_SETTINGS_URL}, then pass it as `api_key`, set the {API_KEY_ENV_VAR} environment"
            f" variable, or save it in {config_path()}. URL: {url}"
        )
        return AuthenticationError(message, status_code=status_code, url=url)

    if status_code == httpx2.codes.TOO_MANY_REQUESTS:
        message = (
            f"OpenAlex kept refusing requests ({status}): there were too many, or the API key ran out of credits"
            f" for today. Without an API key, OpenAlex answers only a handful of requests; get one from"
            f" {API_KEY_SETTINGS_URL}. URL: {url}"
        )
        return RateLimitError(message, status_code=status_code, url=url)

    if status_code == httpx2.codes.NOT_FOUND:
        return NotFoundError(f"OpenAlex has nothing at {url} ({status}).", status_code=status_code, url=url)

    return OpenAlexError(f"OpenAlex answered {status} for {url}.", status_code=status_code, url=url)


def translate_http_error(exc: httpx2.HTTPError) -> PubAnalyzerError:
    """Turn a failed request into the Pub Analyzer error explaining it.

    Args:
        exc: Failure raised by HTTPX2.

    Returns:
        Error to raise instead, never carrying the API key in its message.
    """
    if isinstance(exc, httpx2.HTTPStatusError):
        return _status_error(exc)

    url = _request_url(exc)
    where = f" at {url}" if url else ""

    return NetworkError(_scrub(f"OpenAlex could not be reached{where}: {str(exc) or type(exc).__name__}"))


@contextmanager
def openalex_errors() -> Iterator[None]:
    """Raise the matching Pub Analyzer error for any request that fails inside the block.

    Raises:
        PubAnalyzerError: A request failed. The HTTPX2 exception is kept as its `__cause__`.

    Example:
        ```python
        with openalex_errors():
            author = await client.get_author(url)
        ```
    """
    try:
        yield
    except httpx2.HTTPError as exc:
        raise translate_http_error(exc) from exc
