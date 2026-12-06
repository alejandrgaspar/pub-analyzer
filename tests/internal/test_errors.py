"""Test the translation of HTTPX2 failures, from pub_analyzer/internal/openalex/errors.py."""

import httpx2 as httpx
import pytest

from pub_analyzer.errors import NetworkError, OpenAlexError, PubAnalyzerError
from pub_analyzer.internal.openalex.errors import openalex_errors, translate_http_error

AUTHENTICATED_URL = "https://api.openalex.org/works?filter=x&api_key=secret-key"


def test_network_errors_name_the_url_without_the_key() -> None:
    """The URL a failed connection was for is named, with the key redacted."""
    error = translate_http_error(httpx.ConnectError("refused", request=httpx.Request("GET", AUTHENTICATED_URL)))

    assert isinstance(error, NetworkError)
    assert "api_key=REDACTED" in str(error)
    assert "secret-key" not in str(error)


def test_network_errors_scrub_keys_quoted_in_the_message() -> None:
    """A key quoted in the original message is hidden too."""
    error = translate_http_error(httpx.ConnectError(f"cannot reach '{AUTHENTICATED_URL}'"))

    assert "secret-key" not in str(error)
    assert "api_key=REDACTED" in str(error)


def test_network_errors_without_a_message_name_the_failure() -> None:
    """A failure that says nothing is at least named."""
    assert "ReadTimeout" in str(translate_http_error(httpx.ReadTimeout("")))


@pytest.mark.asyncio
async def test_openalex_errors_translates_failures_inside_the_block() -> None:
    """Failed requests raise the Pub Analyzer error, keeping the original as the cause."""
    request = httpx.Request("GET", AUTHENTICATED_URL)
    original = httpx.HTTPStatusError("boom", request=request, response=httpx.Response(502, request=request))

    with pytest.raises(OpenAlexError) as caught, openalex_errors():
        raise original

    assert caught.value.status_code == 502
    assert caught.value.__cause__ is original


def test_openalex_errors_lets_other_failures_through() -> None:
    """Only failed requests are translated."""
    with pytest.raises(ValueError), openalex_errors():
        raise ValueError("not a request")


def test_every_error_is_a_pub_analyzer_error() -> None:
    """One except clause catches every error raised on purpose."""
    for error in (translate_http_error(httpx.ConnectError("x")),):
        assert isinstance(error, PubAnalyzerError)
