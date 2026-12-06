# Handling errors

All library-specific errors inherit from [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError]. Catch it to handle them together, or catch a subclass to handle a particular failure:

```text
PubAnalyzerError
├── ConfigError            The configuration file exists but cannot be used.
├── InvalidReportError     The file does not contain a readable report.
├── NetworkError           OpenAlex could not be reached.
└── OpenAlexError          OpenAlex returned an HTTP error status.
    ├── AuthenticationError    The API key is missing, invalid or unauthorized.
    ├── NotFoundError          The requested entity does not exist.
    └── RateLimitError         The request rate or available credits were exceeded.
```

Import these errors directly from `pub_analyzer`:

```python
from pub_analyzer import AuthenticationError, NotFoundError, PubAnalyzer, PubAnalyzerError, RateLimitError

with PubAnalyzer() as pa:
    try:
        report = pa.author_report("A5015201707")
    except NotFoundError:
        print("OpenAlex has no such author.")
    except (AuthenticationError, RateLimitError) as exc:
        print(f"Check the API key: {exc}")
    except PubAnalyzerError as exc:
        print(f"The report failed: {exc}")
```

## What each error means

| Error                                                            | Raised when                                                                                                     | What to do                                                                                        |
| ---------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| [`AuthenticationError`][pub_analyzer.errors.AuthenticationError] | OpenAlex rejects the request with `401`, `403` or `409`. | Check the API key. The error message lists the [sources checked for a key](index.md#openalex-api-key). |
| [`RateLimitError`][pub_analyzer.errors.RateLimitError] | OpenAlex continues to return `429 Too Many Requests` after all retries. | Wait, lower `requests_per_second`, or check your API key and available credits. |
| [`NotFoundError`][pub_analyzer.errors.NotFoundError] | The requested URL does not exist, for example because the author ID is unknown. | Check the ID. |
| [`OpenAlexError`][pub_analyzer.errors.OpenAlexError] | OpenAlex returns another HTTP error status, after retries where applicable. | Try again later. |
| [`NetworkError`][pub_analyzer.errors.NetworkError] | OpenAlex remains unreachable or requests keep timing out after all retries. | Check your connection or increase `timeout`. |
| [`ConfigError`][pub_analyzer.errors.ConfigError] | No `api_key` was supplied, and the configuration file contains invalid TOML or an invalid value. | Fix or delete the file named in the error message. |
| [`InvalidReportError`][pub_analyzer.errors.InvalidReportError] | `load_report` cannot read the file as the requested report type, or the file uses a newer schema version. | Check the report type or upgrade Pub Analyzer, as directed by the message. |

Requests that fail for a potentially temporary reason are retried before an error is raised. See [client options](reports.md#client-options).

Each [`OpenAlexError`][pub_analyzer.errors.OpenAlexError] includes the response's `status_code` and the requested `url`. Request errors retain the original [HTTPX2](https://pypi.org/project/httpx2/){target=_blank} exception as their `__cause__`.

!!! Info "Your key stays out of the errors"
    Requests include the API key in the URL. Pub Analyzer replaces it with `REDACTED` in error URLs and messages, so you can log those messages or include them in bug reports without exposing your key.

## Errors in your code

Invalid arguments and unsupported operations raise standard Python exceptions:

- `ValueError`: an ID of the wrong entity type, a [`DateRange`][pub_analyzer.api.DateRange] that ends before it starts, or a client option below 1.
- `RuntimeError`: a call to a closed client, or a call to `PubAnalyzer` from its own progress callback.
- `NotImplementedError`: an institution report passed to `render_pdf`.

File system failures, such as loading a missing file or saving to a folder without write permission, raise `OSError` or one of its subclasses.
