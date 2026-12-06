# Report

!!! Warning "Deprecated"
    `make_author_report` and `make_institution_report` in `pub_analyzer.internal.report` are deprecated and will be removed in a future release. They still work but emit a `DeprecationWarning`. Use the [clients](../client.md) as shown below and in the [Dev Guide](../../dev/index.md).

Earlier versions of this documentation used internal functions to generate reports. The public clients now handle author lookup, offer both blocking and asynchronous methods, and raise [library-specific errors](../errors.md).

## Moving to the clients

=== "Before"

    ```python
    import asyncio
    from datetime import datetime

    from pub_analyzer.internal.report import FromDate, ToDate, make_author_report
    from pub_analyzer.models.author import Author

    author = Author(**kwargs)
    report = asyncio.run(
        make_author_report(
            author=author,
            pub_from_date=FromDate(datetime(2020, 1, 1)),
            pub_to_date=ToDate(datetime(2024, 12, 31)),
        )
    )

    with open("report.json", mode="w", encoding="utf-8") as file:
        file.write(report.model_dump_json(indent=2, by_alias=True))
    ```

=== "After"

    ```python
    from datetime import date

    from pub_analyzer import DateRange, PubAnalyzer, save_report

    with PubAnalyzer() as pa:
        report = pa.author_report(
            "A5015201707",
            published=DateRange(start=date(2020, 1, 1), end=date(2024, 12, 31)),
        )

    save_report(report, "report.json")
    ```

| Before                                                    | After                                                                                  |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `make_author_report(author=author)`                       | `pa.author_report(author)`, which also accepts an author ID                           |
| `make_institution_report(institution=institution)`        | `pa.institution_report(institution)`                                                   |
| `pub_from_date=FromDate(...)`, `pub_to_date=ToDate(...)`  | `published=DateRange(start=..., end=...)`                                              |
| `cited_from_date=FromDate(...)`, `cited_to_date=ToDate(...)` | `cited=DateRange(start=..., end=...)`                                               |
| `extra_profiles=[...]`                                    | `extra_profiles=[...]`, which also accepts IDs                                        |
| `on_progress=...`                                         | `on_progress=...`                                                                      |
| `report.model_dump_json(by_alias=True)` written to a file | [`save_report(report, path)`][pub_analyzer.files.save_report]                          |
| `httpx2.HTTPStatusError`, `httpx2.TransportError`         | [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and its subclasses     |

The report format is unchanged apart from the new `schema_version` field. Previously saved reports still load without conversion.
