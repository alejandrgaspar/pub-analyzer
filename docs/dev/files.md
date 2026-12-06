# Saving, loading and rendering

Saving and loading reports work locally, without a client or API key. PDF rendering may need an internet connection on its first run to download typesetting packages.

## JSON

Use [`save_report`][pub_analyzer.files.save_report] to save a report as JSON. To read it back, call [`load_report`][pub_analyzer.files.load_report] with the expected report type:

```python
from pub_analyzer import AuthorReport, load_report, save_report

save_report(report, "report.json")

report = load_report("report.json", AuthorReport)
```

These files use the same format as the app's **Export** and **Load report** features, so you can move reports between your code and the app.

!!! Warning "Use `save_report` to preserve field names"
    Report files use OpenAlex field names, including names such as `2yr_mean_citedness` that are not valid Python identifiers. `save_report` preserves these names automatically. If you serialize a report directly with Pydantic, pass `by_alias=True` so the file can be loaded again:

    ```python
    report.model_dump_json(by_alias=True)
    ```

Large reports can take time and substantial memory to load. Although `load_report` uses Pydantic's efficient parsing, a file of several hundred megabytes can still occupy gigabytes of memory.

### Schema versions

Each report records its format version in `schema_version`. This version changes only when the report structure changes in a way that affects compatibility with older files. The current version is available as `pub_analyzer.REPORT_SCHEMA_VERSION`.

- Reports saved before schema versioning was introduced load as version 1.
- Reports with a newer schema version raise [`InvalidReportError`][pub_analyzer.errors.InvalidReportError], with a message asking you to upgrade Pub Analyzer.

## Using the data elsewhere

Reports are [Pydantic](https://docs.pydantic.dev){target=_blank} models. Convert them to plain Python data with one call:

```python
data = report.model_dump(mode="json", by_alias=True)
```

To analyze a report with [pandas](https://pandas.pydata.org){target=_blank}, install pandas separately and build a DataFrame from the fields you need:

```python
import pandas as pd

works = pd.DataFrame(
    {
        "title": work_report.work.title,
        "year": work_report.work.publication_year,
        "type": work_report.work.type,
        "type_a": work_report.citation_summary.type_a_count,
        "type_b": work_report.citation_summary.type_b_count,
    }
    for work_report in report.works
)

print(works.groupby("year")[["type_a", "type_b"]].sum())
```

## PDF

Use [`render_pdf`][pub_analyzer.files.render_pdf] to generate the same author report PDF that the app exports:

```python
from pub_analyzer import render_pdf

render_pdf(report, "report.pdf")
```

The function also returns the PDF as bytes. Omit the path if you want to use the result without saving a file:

```python
pdf = render_pdf(report)
```

PDFs are typeset with [Typst](https://typst.app/){target=_blank}, which is included with Pub Analyzer. The first time you generate a PDF, Typst needs an internet connection to download the document's packages. Those packages are then cached for later use.

!!! Warning "Author reports only"
    `render_pdf` currently supports author reports only and raises `NotImplementedError` for institution reports. Finding a useful PDF layout for the much larger institution reports remains an open problem. Ideas and suggestions are welcome on [GitHub discussions](https://github.com/alejandrgaspar/pub-analyzer/discussions){target=_blank}.
