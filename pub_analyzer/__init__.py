"""Pub Analyzer: scientific production reports from OpenAlex.

Everything importable from here is the public, supported API. Modules under
`pub_analyzer.internal` may change without notice. The OpenAlex and report Models live in
`pub_analyzer.models`.

Example:
    ```python
    from pub_analyzer import PubAnalyzer, save_report

    with PubAnalyzer() as pa:
        report = pa.author_report("A5012515686")

    save_report(report, "report.json")
    ```

Info:
    Importing this package never imports the terminal interface, so it stays fast to import
    from scripts and notebooks.
"""

from pub_analyzer.api import AsyncPubAnalyzer, AuthorRef, DateRange, InstitutionRef, PubAnalyzer
from pub_analyzer.errors import (
    AuthenticationError,
    ConfigError,
    InvalidReportError,
    NetworkError,
    NotFoundError,
    OpenAlexError,
    PubAnalyzerError,
    RateLimitError,
)
from pub_analyzer.files import load_report, render_pdf, save_report
from pub_analyzer.internal.report.progress import ProgressCallback, ReportProgress, ReportStage
from pub_analyzer.models.report import REPORT_SCHEMA_VERSION, AuthorReport, InstitutionReport

__all__ = [
    "REPORT_SCHEMA_VERSION",
    "AsyncPubAnalyzer",
    "AuthenticationError",
    "AuthorRef",
    "AuthorReport",
    "ConfigError",
    "DateRange",
    "InstitutionRef",
    "InstitutionReport",
    "InvalidReportError",
    "NetworkError",
    "NotFoundError",
    "OpenAlexError",
    "ProgressCallback",
    "PubAnalyzer",
    "PubAnalyzerError",
    "RateLimitError",
    "ReportProgress",
    "ReportStage",
    "load_report",
    "render_pdf",
    "save_report",
]
