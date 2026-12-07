"""Main Report widgets."""

import datetime
import pathlib
from enum import Enum
from time import time
from typing import ClassVar

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, Label, ProgressBar, Static, TabbedContent, TabPane

from pub_analyzer.api import DateRange
from pub_analyzer.errors import (
    AuthenticationError,
    ConfigError,
    InvalidReportError,
    NetworkError,
    OpenAlexError,
    PubAnalyzerError,
    RateLimitError,
)
from pub_analyzer.files import load_report
from pub_analyzer.internal.config import config_path
from pub_analyzer.internal.openalex.client import API_KEY_ENV_VAR, API_KEY_SETTINGS_URL
from pub_analyzer.internal.report.progress import ReportProgress
from pub_analyzer.models.author import Author
from pub_analyzer.models.institution import Institution
from pub_analyzer.models.report import AuthorReport, InstitutionReport
from pub_analyzer.widgets.common import FileSystemSelector, Select
from pub_analyzer.widgets.common.client import get_client

from .author import AuthorReportPane
from .export import ExportReportPane
from .institution import InstitutionReportPane
from .source import SourcesReportPane
from .work import WorkReportPane


def build_report_error_message(exc: PubAnalyzerError) -> str:
    """Explain why a report could not be generated.

    Args:
        exc: Failure raised while making the report.

    Returns:
        Message to show the user, never containing the API key.

    Info:
        The client's own messages tell developers how to pass a key in code. These point app
        users at the API key button instead.
    """
    if isinstance(exc, ConfigError):
        return str(exc)

    if isinstance(exc, NetworkError):
        return f"The report could not be generated because the OpenAlex API could not be reached. {exc}"

    if not isinstance(exc, OpenAlexError):
        return f"The report could not be generated. {exc}"

    # The URL of the error never carries the API key.
    status_error = f"HTTP Exception for url: {exc.url}. Status code: {exc.status_code}"

    if isinstance(exc, AuthenticationError | RateLimitError):
        return (
            "OpenAlex rejected the request. This usually means the API key is missing, invalid,"
            f" or out of credits for today. Get a key from {API_KEY_SETTINGS_URL}, save it with the API key button"
            f" at the bottom of the sidebar (it is stored in {config_path()}) or set the {API_KEY_ENV_VAR} environment"
            f" variable, and try again. {status_error}"
        )

    return f"The report could not be generated due to a problem with the OpenAlex API. {status_error}"


def date_range(start: datetime.datetime | None, end: datetime.datetime | None) -> DateRange | None:
    """Turn the ends of a date filter into the range a report takes.

    Args:
        start: First day, or `None` when open.
        end: Last day, or `None` when open.

    Returns:
        The range, or `None` when the filter is off and both ends are open.
    """
    if start is None and end is None:
        return None

    return DateRange(start=start, end=end)


class ReportWidget(Static):
    """Base report widget."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding(key="ctrl+y", action="toggle_works", description="Toggle empty works"),
    ]

    show_empty_works: reactive[bool] = reactive(True)

    async def action_toggle_works(self) -> None:
        """Toggle show empty works attribute."""
        self.show_empty_works = not self.show_empty_works
        await self.query_one(WorkReportPane).toggle_empty_works(self.show_empty_works)


class AuthorReportWidget(ReportWidget):
    """Author report generator view."""

    def __init__(self, report: AuthorReport) -> None:
        self.report = report
        super().__init__()

    def compose(self) -> ComposeResult:
        """Create main info container and with all the widgets."""
        with TabbedContent(id="main-container"):
            with TabPane("Author"):
                yield AuthorReportPane(report=self.report)
            with TabPane("Works"):
                yield WorkReportPane(report=self.report)
            with TabPane("Sources"):
                yield SourcesReportPane(report=self.report)
            with TabPane("Export"):
                suggest_prefix = self.report.author.display_name.lower().split()[0]
                yield ExportReportPane(report=self.report, suggest_prefix=suggest_prefix)


class InstitutionReportWidget(ReportWidget):
    """Institution report generator view."""

    def __init__(self, report: InstitutionReport) -> None:
        self.report = report
        super().__init__()

    def compose(self) -> ComposeResult:
        """Create main info container and with all the widgets."""
        with TabbedContent(id="main-container"):
            with TabPane("Institution"):
                yield InstitutionReportPane(report=self.report)
            with TabPane("Works"):
                yield WorkReportPane(report=self.report)
            with TabPane("Sources"):
                yield SourcesReportPane(report=self.report)
            with TabPane("Export"):
                suggest_prefix = self.report.institution.display_name.lower().replace(" ", "-")
                yield ExportReportPane(report=self.report, suggest_prefix=suggest_prefix)


class ReportProgressWidget(Static):
    """Shows how far along a report is while it is being built."""

    def compose(self) -> ComposeResult:
        """Compose the description and the bar tracking it."""
        with Vertical(classes="report-progress-container"):
            yield Label("Starting report...", classes="report-progress-description")
            yield ProgressBar(total=None, show_eta=False)

    def update_progress(self, progress: ReportProgress) -> None:
        """Show a progress update.

        Args:
            progress: How far along the report is.
        """
        self.query_one(Label).update(progress.description)

        progress_bar = self.query_one(ProgressBar)
        progress_bar.update(total=progress.total if progress.is_measurable else None, progress=progress.done)


class CreateReportWidget(Static):
    """Base Widget report wrapper to load data from API."""

    def compose(self) -> ComposeResult:
        """Create main info container and show the report progress."""
        yield ReportProgressWidget()
        yield Container()

    def on_mount(self) -> None:
        """Hiding the empty container and calling the data in the background."""
        self.query_one(Container).display = False
        self.run_worker(self.mount_report(), exclusive=True)

    async def make_report(self) -> Widget:
        """Make report and create the widget."""
        raise NotImplementedError

    def report_progress(self, progress: ReportProgress) -> None:
        """Forward a progress update to the widget showing it.

        Args:
            progress: How far along the report is.

        Info:
            Called from the worker building the report, which runs on the event loop, so
            the widget can be updated directly.
        """
        self.query_one(ReportProgressWidget).update_progress(progress)

    async def mount_report(self) -> None:
        """Mount report."""
        try:
            start = time()
            report_widget = await self.make_report()
            elapsed = time() - start
        except PubAnalyzerError as exc:
            self.query_one(ReportProgressWidget).display = False
            self.app.notify(
                title="Error making report!",
                message=build_report_error_message(exc),
                severity="error",
                timeout=60.0,
            )
            return None

        self.app.notify(
            title="Report created!",
            message=f"Elapsed {elapsed:.2f}s",
            severity="information",
            timeout=20.0,
        )

        container = self.query_one(Container)
        await container.mount(report_widget)

        # Show results
        self.query_one(ReportProgressWidget).display = False
        container.display = True


class CreateAuthorReportWidget(CreateReportWidget):
    """Widget Author report wrapper to load data from API."""

    def __init__(
        self,
        author: Author,
        pub_from_date: datetime.datetime | None = None,
        pub_to_date: datetime.datetime | None = None,
        cited_from_date: datetime.datetime | None = None,
        cited_to_date: datetime.datetime | None = None,
    ) -> None:
        self.author = author

        # Author publication date range
        self.pub_from_date = pub_from_date
        self.pub_to_date = pub_to_date

        # Cited date range
        self.cited_from_date = cited_from_date
        self.cited_to_date = cited_to_date

        super().__init__()

    async def make_report(self) -> AuthorReportWidget:
        """Make report and create the widget."""
        report = await get_client(self).author_report(
            self.author,
            published=date_range(self.pub_from_date, self.pub_to_date),
            cited=date_range(self.cited_from_date, self.cited_to_date),
            on_progress=self.report_progress,
        )
        return AuthorReportWidget(report=report)


class CreateInstitutionReportWidget(CreateReportWidget):
    """Widget Institution report wrapper to load data from API."""

    def __init__(
        self,
        institution: Institution,
        pub_from_date: datetime.datetime | None = None,
        pub_to_date: datetime.datetime | None = None,
        cited_from_date: datetime.datetime | None = None,
        cited_to_date: datetime.datetime | None = None,
    ) -> None:
        self.institution = institution

        # Institution publication date range
        self.pub_from_date = pub_from_date
        self.pub_to_date = pub_to_date

        # Cited date range
        self.cited_from_date = cited_from_date
        self.cited_to_date = cited_to_date

        super().__init__()

    async def make_report(self) -> InstitutionReportWidget:
        """Make report and create the widget."""
        report = await get_client(self).institution_report(
            self.institution,
            published=date_range(self.pub_from_date, self.pub_to_date),
            cited=date_range(self.cited_from_date, self.cited_to_date),
            on_progress=self.report_progress,
        )
        return InstitutionReportWidget(report=report)


READ_REPORT_GROUP = "read-report"
"""Group of the workers reading a report from disk."""


class LoadReportWidget(Static):
    """Widget report wrapper to load data from disk."""

    class EntityType(Enum):
        """Entity reports type."""

        AUTHOR = AuthorReport
        INSTITUTION = InstitutionReport

    class EntityTypeSelector(Select[EntityType]):
        """Entity type Selector."""

    class ReportRead(Message, bubble=False):
        """A report was read from disk."""

        def __init__(self, report: AuthorReport | InstitutionReport) -> None:
            self.report = report
            super().__init__()

    class ReportNotLoaded(Message, bubble=False):
        """The file chosen cannot be read, or does not hold a report of the type chosen."""

        def __init__(self, reason: str) -> None:
            self.reason = reason
            super().__init__()

    def __init__(self, entity_handler: EntityType = EntityType.AUTHOR) -> None:
        self.entity_handler = entity_handler
        super().__init__()

    @on(FileSystemSelector.FileSelected)
    def enable_button(self, event: FileSystemSelector.FileSelected) -> None:
        """Enable button on file select."""
        if event.file_selected:
            self.query_one(Button).disabled = False
        else:
            self.query_one(Button).disabled = True

    @on(Button.Pressed, "#load-report-button")
    def load_report(self) -> None:
        """Load the report chosen, showing that it is loading meanwhile."""
        file_path = self.query_one(FileSystemSelector).path_selected
        if not file_path:
            return

        self.loading = True
        self.read_report(file_path, self.entity_handler.value)

    @work(thread=True, exclusive=True, group=READ_REPORT_GROUP)
    def read_report(self, file_path: pathlib.Path, report_type: type[AuthorReport] | type[InstitutionReport]) -> None:
        """Read a report in a thread, so the app keeps responding while it is parsed.

        The report, or the error, is sent in a message rather than kept as the worker's result.
        Textual leaves the last worker of each thread referenced from that thread, so a result
        kept there would stay in memory after the report is closed.

        Info:
            Pydantic still holds the GIL, so the app stops responding, while it parses the JSON at
            the start and while it frees it at the end. For a 750 MB report, that's about a second
            and a half each time.
        """
        try:
            report = load_report(file_path, report_type)
        except InvalidReportError as exc:
            self.post_message(self.ReportNotLoaded(str(exc)))
        except OSError as exc:
            self.post_message(self.ReportNotLoaded(f"{file_path} could not be read: {exc.strerror}"))
        else:
            self.post_message(self.ReportRead(report))

    @on(ReportNotLoaded)
    def explain_report_not_loaded(self, message: ReportNotLoaded) -> None:
        """Explain why the file chosen could not be loaded."""
        self.loading = False
        self.app.notify(title="Error loading report!", message=message.reason, severity="error", timeout=20.0, markup=False)

    @on(ReportRead)
    async def show_report(self, message: ReportRead) -> None:
        """Replace the Load report page with the report read."""
        from pub_analyzer.widgets.body import MainContent

        report = message.report
        if isinstance(report, AuthorReport):
            report_widget: ReportWidget = AuthorReportWidget(report=report)
            title = report.author.display_name
        else:
            report_widget = InstitutionReportWidget(report=report)
            title = report.institution.display_name

        main_content = self.app.query_one(MainContent)
        await main_content.query("*").exclude("#page-title").remove()
        await main_content.mount(report_widget)
        main_content.update_title(title=title)

    @on(Select.Changed)
    async def on_select_entity(self, event: Select.Changed) -> None:
        """Change entity handler."""
        match event.value:
            case self.EntityType.AUTHOR:
                self.entity_handler = self.EntityType.AUTHOR
            case self.EntityType.INSTITUTION:
                self.entity_handler = self.EntityType.INSTITUTION
            case _:
                raise NotImplementedError

    def compose(self) -> ComposeResult:
        """Compose load report widget."""
        with Horizontal(classes="filesystem-selector-container"):
            entity_options = [(name.title(), endpoint) for name, endpoint in self.EntityType.__members__.items()]

            yield FileSystemSelector(
                path=pathlib.Path.home(),
                only_dir=False,
                extension=[
                    ".json",
                ],
                dialog_title="Report File",
            )
            yield self.EntityTypeSelector(options=entity_options, value=self.entity_handler, allow_blank=False)

        with Horizontal(classes="button-container"):
            yield Button("Load Report", variant="primary", disabled=True, id="load-report-button")
