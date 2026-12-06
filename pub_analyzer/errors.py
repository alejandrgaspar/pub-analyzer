"""Errors raised by Pub Analyzer.

Every error Pub Analyzer raises on purpose derives from
[`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError], so a single `except` clause
catches them all:

```text
PubAnalyzerError
├── ConfigError            The configuration file exists but cannot be used.
├── InvalidReportError     A file does not hold a report Pub Analyzer can read.
├── NetworkError           OpenAlex could not be reached.
└── OpenAlexError          OpenAlex answered with an error status.
    ├── AuthenticationError    The API key is missing, invalid or not allowed.
    ├── NotFoundError          The entity asked for does not exist.
    └── RateLimitError         Too many requests, or the API key ran out of credits.
```

Errors coming from a failed request keep the underlying HTTPX2 exception as their
`__cause__`.

Info:
    This module imports nothing from the rest of the package, so any part of it can
    raise these errors.
"""


class PubAnalyzerError(Exception):
    """Base class of every error Pub Analyzer raises."""


class ConfigError(PubAnalyzerError):
    """The configuration file exists but cannot be used."""


class InvalidReportError(PubAnalyzerError):
    """A file does not hold a report Pub Analyzer can read.

    It may not be a report at all, be a report of another type, or have been saved by a
    newer version of Pub Analyzer.
    """


class NetworkError(PubAnalyzerError):
    """OpenAlex could not be reached, even after retrying."""


class OpenAlexError(PubAnalyzerError):
    """OpenAlex answered with an error status, even after retrying the ones worth retrying.

    Attributes:
        status_code: HTTP status OpenAlex answered with.
        url: URL requested, with the API key redacted.
    """

    def __init__(self, message: str, *, status_code: int, url: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.url = url


class AuthenticationError(OpenAlexError):
    """OpenAlex rejected the API key: it is missing, invalid, or not allowed to make the request."""


class NotFoundError(OpenAlexError):
    """The entity asked for does not exist in OpenAlex."""


class RateLimitError(OpenAlexError):
    """OpenAlex kept refusing requests for going over the rate limit or the daily credits.

    Without an API key, OpenAlex answers only a handful of requests before refusing them
    this way.
    """
