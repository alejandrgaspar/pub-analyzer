"""Save, load and render reports.

None of these touch the network, so they need no client and no API key.

Example:
    ```python
    from pub_analyzer import AuthorReport, load_report, render_pdf, save_report

    save_report(report, "report.json")
    report = load_report("report.json", AuthorReport)
    render_pdf(report, "report.pdf")
    ```
"""

import os
from pathlib import Path
from typing import TypeVar

from pydantic import TypeAdapter, ValidationError

from pub_analyzer.errors import InvalidReportError
from pub_analyzer.internal.memory import paused_gc
from pub_analyzer.internal.render import render_report
from pub_analyzer.models.report import AuthorReport, InstitutionReport

ReportT = TypeVar("ReportT", bound=AuthorReport | InstitutionReport)
"""Type of report being loaded."""


def save_report(report: AuthorReport | InstitutionReport, path: str | os.PathLike[str]) -> None:
    """Save a report as JSON, in the format [`load_report`][pub_analyzer.files.load_report] reads back.

    Args:
        report: Report to save.
        path: File to write, replaced if it exists.

    Raises:
        OSError: The file cannot be written.

    Info:
        Field names are written by their OpenAlex aliases, like `2yr_mean_citedness`.
        Reports dumped without them cannot be loaded again, which is why this exists.
    """
    Path(path).write_text(report.model_dump_json(indent=2, by_alias=True), encoding="utf-8")


def _explain_invalid_report(path: str | os.PathLike[str], report_type: type, exc: ValidationError) -> str:
    """Explain why a file does not hold a report of the type asked for.

    Args:
        path: File read.
        report_type: Type of report expected.
        exc: Validation failure.

    Returns:
        Message naming the file and the first problem found.
    """
    errors = exc.errors(include_url=False, include_input=False)

    for error in errors:
        if error["loc"] == ("schema_version",) and error["type"] == "value_error":
            return f"Cannot load {path}: {error['msg'].removeprefix('Value error, ')}."

    first = errors[0]
    location = ".".join(map(str, first["loc"])) or "the top level"
    return (
        f"{path} does not hold a valid {report_type.__name__}. It may be another type of report, not a report, or have been"
        f" saved by an older version of Pub Analyzer. Found {len(errors)} problem(s), the first at {location}: {first['msg']}."
    )


def load_report(path: str | os.PathLike[str], report_type: type[ReportT]) -> ReportT:
    """Load a report saved with [`save_report`][pub_analyzer.files.save_report] or exported by the app.

    Args:
        path: JSON file to read.
        report_type: Type of report the file holds, `AuthorReport` or `InstitutionReport`.

    Returns:
        The report.

    Raises:
        InvalidReportError: The file does not hold a report of that type, is not valid
            UTF-8 JSON, or was saved by a newer version of Pub Analyzer.
        OSError: The file cannot be read.

    Info:
        Big reports hold millions of objects, so the garbage collector is paused while one
        is parsed. The file's bytes are parsed directly: decoded to `str`, they could take up
        to four times the size of the file.

    Example:
        ```python
        from pub_analyzer import AuthorReport, load_report

        report = load_report("report.json", AuthorReport)
        ```
    """
    try:
        with paused_gc():
            return TypeAdapter(report_type).validate_json(Path(path).read_bytes())
    except ValidationError as exc:
        raise InvalidReportError(_explain_invalid_report(path, report_type, exc)) from exc


def render_pdf(report: AuthorReport, path: str | os.PathLike[str] | None = None) -> bytes:
    """Render a report to PDF, with [Typst](https://typst.app/).

    Args:
        report: Author report to render. Institution reports cannot be rendered yet.
        path: File to write the PDF to, replaced if it exists. When `None`, nothing is written.

    Returns:
        The PDF, whether or not it was written to a file.

    Raises:
        NotImplementedError: The report is an institution report.
        OSError: The file cannot be written.

    Example:
        ```python
        from pub_analyzer import render_pdf

        pdf = render_pdf(report, "report.pdf")
        ```
    """
    pdf = render_report(report)
    if pdf is None:  # pragma: no cover - Typst always returns the PDF when not given a file
        raise RuntimeError("Typst did not return the rendered PDF.")

    if path is not None:
        Path(path).write_bytes(pdf)

    return pdf
