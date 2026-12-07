# Making reports

The examples on this page use the blocking client, [`PubAnalyzer`][pub_analyzer.api.PubAnalyzer]. To use them with [`AsyncPubAnalyzer`][pub_analyzer.api.AsyncPubAnalyzer], add `await` to the same method calls.

## Finding authors and institutions

Search by name, just as you would in the app's search bar:

```python
from pub_analyzer import PubAnalyzer

with PubAnalyzer() as pa:
    for author in pa.search_authors("Paolo Amore"):
        print(author.id, author.display_name, author.hint, author.works_count)
```

Each author result includes a `hint` with the author's institution to help distinguish people with the same name. Use `search_institutions` to search for institutions in the same way.

Client methods that accept an author support any of these forms:

- An OpenAlex key, such as `"A5012515686"`.
- A full OpenAlex URL, such as `"https://openalex.org/A5012515686"`, copied from the OpenAlex website.
- An author model, including a search result.

Institution methods accept the same forms, with keys starting with `I`, such as `"I916541031"`. Passing an ID of the wrong type, such as an institution ID to an author method, raises `ValueError` before any request is sent.

Use `get_author` or `get_institution` to retrieve the full OpenAlex record without generating a report:

```python
with PubAnalyzer() as pa:
    author = pa.get_author("A5012515686")

print(author.summary_stats.h_index)
```

## Author reports

```python
with PubAnalyzer() as pa:
    report = pa.author_report("A5012515686")
```

The client first retrieves the author's full record unless you pass a complete [`Author`][pub_analyzer.models.author.Author] model. If you already have one from `get_author`, pass it to avoid that extra request.

### Date ranges

Use a [`DateRange`][pub_analyzer.api.DateRange] to limit a report to a specific period. Both boundaries are inclusive, and either can be left open:

```python
from datetime import date

from pub_analyzer import DateRange, PubAnalyzer

with PubAnalyzer() as pa:
    report = pa.author_report(
        "A5012515686",
        published=DateRange(start=date(2020, 1, 1), end=date(2024, 12, 31)),
        cited=DateRange(start=date(2022, 1, 1)),
    )
```

- `published` includes only works published within the range.
- `cited` counts only citations from works published within the range.

These correspond to the app's two date filters. A range that ends before it starts raises `ValueError`.

### Several profiles of one person

OpenAlex sometimes splits one person's publications across several author profiles. Include works from those additional profiles with `extra_profiles`, replacing `A5...` with their IDs:

```python
with PubAnalyzer() as pa:
    report = pa.author_report("A5012515686", extra_profiles=["A5..."])
```

## Institution reports

```python
with PubAnalyzer() as pa:
    report = pa.institution_report("I916541031", published=DateRange(start=date(2024, 1, 1)))
```

Institution reports accept the same arguments as author reports.

!!! Warning "Institutions are big"
    An institution may have hundreds of thousands of works. Generating its report can take substantial time, memory and OpenAlex credits. Start with a short `published` range.

## What a report holds

Reports are [Pydantic](https://docs.pydantic.dev){target=_blank} models. The [report model reference](../api/models/report.md) describes them in detail.

| Field                 | What it holds                                                                                                                      |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `author` | The author in an author report. Its `counts_by_year` reflects the works and citations retrieved for the report, including the date filters. |
| `institution` | The institution in an institution report. Its `counts_by_year` reflects the report's date filters in the same way. |
| `works` | One [`WorkReport`][pub_analyzer.models.report.WorkReport] per work, containing its details, citing works and citation counts. |
| `citation_summary` | Type A and type B citation counts across all works. |
| `open_access_summary` | The number of works with each open access status. |
| `works_type_summary` | The number of works of each type, such as articles or books. |
| `sources_summary` | Journals and other sources hosting the works, sorted by their 2-year mean citedness, highest first. |
| `schema_version` | The report's format version. See [schema versions](files.md#schema-versions). |

For example, list each work with its citation counts:

```python
for work_report in report.works:
    summary = work_report.citation_summary
    print(f"{work_report.work.title}: {summary.type_a_count} type A, {summary.type_b_count} type B")
```

### Citation types

Every citation is classified as one of two types:

- **Type A**: the citing and cited works have no authors in common.
- **Type B**: the citing and cited works share at least one author. This is a broad definition of self-citation.

!!! Note "Early stages"
    Before Pub Analyzer had a terminal interface, I built it to reproduce an Excel spreadsheet that classified citations using tables of an author's publications and the works citing them. I later expanded it to retrieve publications automatically. That's when I found OpenAlex, and the project grew from there.

## Following progress

Generating a report can take seconds or minutes, depending on the number of works and citations. Pass an `on_progress` callback to track it. The callback receives a [`ReportProgress`][pub_analyzer.internal.report.progress.ReportProgress] object whenever progress advances:

```python
from pub_analyzer import PubAnalyzer, ReportProgress


def show(progress: ReportProgress) -> None:
    print(progress.description)  # Like "Retrieving citations 12/40"


with PubAnalyzer() as pa:
    report = pa.author_report("A5012515686", on_progress=show)
```

Besides `description`, the progress object includes the current `stage`, the number of steps `done`, the `total` steps and the stage's completion `percentage`. The `total` is `None` until it is known.

!!! Warning "Keep it quick"
    With `AsyncPubAnalyzer`, the callback runs on the event loop, so blocking it also blocks the report. With `PubAnalyzer`, it runs on the client's background thread and must not call the client itself.

## Many reports at once

All operations on a client share its request limits. By default, a client sends at most 20 requests per second and keeps at most 10 requests in flight, even when generating several reports concurrently. You can start the reports together and let the client pace the requests:

```python
import asyncio

from pub_analyzer import AsyncPubAnalyzer, save_report

AUTHORS = ["A5012515686", "A5088021854", "A5058237853"]


async def main() -> None:
    async with AsyncPubAnalyzer() as pa:
        reports = await asyncio.gather(*(pa.author_report(author) for author in AUTHORS), return_exceptions=True)

    for author, report in zip(AUTHORS, reports):
        if isinstance(report, Exception):
            print(f"{author} failed: {report}")
        else:
            save_report(report, f"{author}.json")


asyncio.run(main())
```

`return_exceptions=True` lets the remaining reports continue if one fails. Use a single client so all reports share the same request limits; separate clients each maintain their own limits.

!!! Tip "Mind your credits"
    OpenAlex limits daily API usage. A report makes at least one request for every cited work, so a batch of prolific authors can exhaust your daily credits.

## Client options

Both clients take the same options:

| Option                | Default | What it does                                                                                       |
| --------------------- | ------- | -------------------------------------------------------------------------------------------------- |
| `api_key` | `None` | OpenAlex API key. When `None`, the client checks the [configured key sources](index.md#openalex-api-key). |
| `requests_per_second` | `20` | Maximum requests sent to OpenAlex per second. OpenAlex allows up to 100. |
| `max_concurrency` | `10` | Maximum requests in flight at once. |
| `max_attempts` | `4` | Maximum attempts per request, including the first, for failures that can be retried. |
| `timeout` | `30.0` | Timeout in seconds for a request. |
| `http_client` | `None` | An optional HTTPX2 client for sending requests. See below. |

A request is retried if OpenAlex is unreachable, the request times out, or the response indicates a potentially temporary failure, such as `429 Too Many Requests` or `503 Service Unavailable`. The delay between attempts doubles with each retry and respects OpenAlex's `Retry-After` header when present.

### Your own HTTP client

To use a proxy or customize how requests are sent, supply your own [HTTPX2](https://pypi.org/project/httpx2/){target=_blank} client:

```python
import asyncio

import httpx2

from pub_analyzer import AsyncPubAnalyzer


async def main() -> None:
    async with httpx2.AsyncClient(proxy="http://proxy.example.org:8080", http2=True, timeout=30.0) as http_client:
        async with AsyncPubAnalyzer(http_client=http_client) as pa:
            report = await pa.author_report("A5012515686")


asyncio.run(main())
```

You are responsible for closing a supplied HTTP client; Pub Analyzer leaves it open when its own client closes. The supplied client's timeout and headers are used unchanged, so Pub Analyzer's `timeout` option does not apply.

!!! Note "One event loop per client"
    An `AsyncPubAnalyzer` is tied to the event loop where it is first used. If you make separate `asyncio.run` calls, create a new client in each one.
