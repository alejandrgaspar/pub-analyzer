"""Render reports."""

import logging
import pathlib
import time
from importlib.metadata import version

from pub_analyzer.models.report import AuthorReport, InstitutionReport

logger = logging.getLogger(__name__)

TEMPLATES_PATH = pathlib.Path(__file__).parent.resolve() / "templates"
"""Directory holding the Typst templates reports are rendered with."""


def render_report(report: AuthorReport | InstitutionReport, file_path: pathlib.Path | None = None) -> bytes | None:
    """Render report to PDF.

    Args:
        report: Report Model.
        file_path: Path to save the compiled file.

    Returns:
        PDF bytes or None if output file path is defined.

    Raises:
        SyntaxError: If typst compiler syntax error.
        NotImplementedError: The report is an institution report, which cannot be rendered yet.

    Info:
        Typst is imported on the first render rather than with this module, so importing
        Pub Analyzer stays fast for callers that never render a PDF.
    """
    if isinstance(report, InstitutionReport):
        raise NotImplementedError("Only author reports can be rendered to PDF for now.")

    import typst

    typst_file = TEMPLATES_PATH / "author_report.typ"
    sys_inputs = {"report": report.model_dump_json(by_alias=True), "version": version("pub-analyzer")}

    start_time = time.time()
    if file_path:
        result = typst.compile(input=typst_file, output=file_path, sys_inputs=sys_inputs)
    else:
        result = typst.compile(input=typst_file, sys_inputs=sys_inputs)

    logger.info(f"Typst compile time: {round((time.time() - start_time), 2)} seconds.")
    return result
