"""Test saving, loading and rendering reports, from pub_analyzer/files.py."""

import json
from collections.abc import Callable
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from pub_analyzer import (
    REPORT_SCHEMA_VERSION,
    AuthorReport,
    InstitutionReport,
    InvalidReportError,
    files,
    load_report,
    render_pdf,
    save_report,
)
from tests.data.builders import make_author_report, make_institution_report


@pytest.mark.parametrize(
    ["make_report", "report_type"],
    [
        pytest.param(make_author_report, AuthorReport, id="author"),
        pytest.param(make_institution_report, InstitutionReport, id="institution"),
    ],
)
def test_saved_reports_load_back(
    make_report: Callable[[], AuthorReport | InstitutionReport],
    report_type: type[AuthorReport] | type[InstitutionReport],
    tmp_path: Path,
) -> None:
    """A saved report loads back equal, stamped with the current schema version."""
    report = make_report()
    path = tmp_path / "résumé.json"

    save_report(report, path)
    loaded = load_report(path, report_type)

    assert loaded == report
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == REPORT_SCHEMA_VERSION


def test_saved_reports_use_the_openalex_field_names(tmp_path: Path) -> None:
    """Fields are saved by their OpenAlex aliases, which is what loading expects."""
    path = tmp_path / "report.json"
    save_report(make_author_report(), str(path))

    saved = json.loads(path.read_text(encoding="utf-8"))

    assert "2yr_mean_citedness" in saved["author"]["summary_stats"]


def test_loading_a_report_of_another_type_explains_why(tmp_path: Path) -> None:
    """An institution report read as an author report names the file, the type expected, and the first problem."""
    path = tmp_path / "report.json"
    save_report(make_institution_report(), path)

    with pytest.raises(InvalidReportError) as caught:
        load_report(path, AuthorReport)

    message = str(caught.value)
    assert str(path) in message
    assert "AuthorReport" in message
    assert "author" in message
    assert isinstance(caught.value.__cause__, ValidationError)


def test_loading_a_report_from_a_newer_version_asks_for_an_upgrade(tmp_path: Path) -> None:
    """A report from a newer Pub Analyzer is refused, rather than read without what this version doesn't know."""
    saved = make_author_report().model_dump(mode="json", by_alias=True) | {"schema_version": REPORT_SCHEMA_VERSION + 1}
    path = tmp_path / "report.json"
    path.write_text(json.dumps(saved), encoding="utf-8")

    with pytest.raises(InvalidReportError, match="newer version of Pub Analyzer") as caught:
        load_report(path, AuthorReport)

    assert "Upgrade" in str(caught.value)


def test_reports_saved_before_schema_versions_still_load(tmp_path: Path) -> None:
    """Reports saved before they carried a version are read as version 1."""
    saved = make_author_report().model_dump(mode="json", by_alias=True)
    del saved["schema_version"]
    path = tmp_path / "report.json"
    path.write_text(json.dumps(saved), encoding="utf-8")

    assert load_report(path, AuthorReport).schema_version == 1


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(b"not json", id="not-json"),
        pytest.param(b"[]", id="not-an-object"),
        pytest.param(make_author_report().model_dump_json(by_alias=True).encode("latin-1"), id="not-utf8"),
    ],
)
def test_loading_something_that_is_not_a_report_fails(content: bytes, tmp_path: Path) -> None:
    """Anything that is not a report is an invalid report."""
    path = tmp_path / "report.json"
    path.write_bytes(content)

    with pytest.raises(InvalidReportError):
        load_report(path, AuthorReport)


def test_loading_a_missing_file_raises_os_error(tmp_path: Path) -> None:
    """A file that cannot be read is not an invalid report, but a file problem."""
    with pytest.raises(FileNotFoundError):
        load_report(tmp_path / "missing.json", AuthorReport)


@pytest.fixture
def typst(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Replace the Typst renderer, which downloads its packages on first use, with one returning a fake PDF."""
    render = Mock(return_value=b"%PDF-fake")
    monkeypatch.setattr(files, "render_report", render)
    return render


def test_render_pdf_returns_and_writes_the_pdf(typst: Mock, tmp_path: Path) -> None:
    """The PDF is returned, and written to the path given."""
    report = make_author_report()
    path = tmp_path / "report.pdf"

    pdf = render_pdf(report, path)

    typst.assert_called_once_with(report)
    assert pdf == b"%PDF-fake"
    assert path.read_bytes() == pdf


@pytest.mark.usefixtures("typst")
def test_render_pdf_without_a_path_writes_nothing(tmp_path: Path) -> None:
    """Without a path, the PDF is only returned."""
    assert render_pdf(make_author_report()) == b"%PDF-fake"
    assert not list(tmp_path.iterdir())


def test_institution_reports_cannot_be_rendered() -> None:
    """Rendering institution reports is not supported yet."""
    with pytest.raises(NotImplementedError):
        render_pdf(make_institution_report())  # ty: ignore[invalid-argument-type]
