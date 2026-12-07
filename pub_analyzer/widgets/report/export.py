"""Export report widget."""

import pathlib
from datetime import datetime
from enum import Enum

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.widgets import Button, Label

from pub_analyzer.files import render_pdf, save_report
from pub_analyzer.models.report import AuthorReport, InstitutionReport
from pub_analyzer.widgets.common import FileSystemSelector, Input, Select


class ExportReportPane(VerticalScroll):
    """Export report pane Widget."""

    DEFAULT_CSS = """
    ExportReportPane {
        layout: vertical;
        overflow-x: hidden;
        overflow-y: auto;
    }
    """

    class ExportFileType(Enum):
        """File types."""

        JSON = 0
        PDF = 1

    class ExportTypeSelector(Select[ExportFileType]):
        """Export file type selector."""

    class ExportFinished(Message, bubble=False):
        """An export ended, whether or not it succeeded."""

    def __init__(self, report: AuthorReport | InstitutionReport, suggest_prefix: str = "") -> None:
        self.report = report
        self.suggest_prefix = suggest_prefix
        super().__init__()

    @on(Select.Changed)
    async def on_select_entity(self, event: Select.Changed) -> None:
        """Change entity endpoint."""
        file_name_input = self.query_one(Input)
        match event.value:
            case self.ExportFileType.JSON:
                file_name_input.value = f"{self.suggest_prefix}-{datetime.now().strftime('%m-%d-%Y')}.json"
            case self.ExportFileType.PDF:
                file_name_input.value = f"{self.suggest_prefix}-{datetime.now().strftime('%m-%d-%Y')}.pdf"
            case _:
                file_name_input.value = f"{self.suggest_prefix}-{datetime.now().strftime('%m-%d-%Y')}"

    @on(FileSystemSelector.FileSelected)
    def enable_button(self, event: FileSystemSelector.FileSelected) -> None:
        """Enable button on file select."""
        if event.file_selected:
            self.query_one(Button).disabled = False
        else:
            self.query_one(Button).disabled = True

    @work(exclusive=True, thread=True)
    def _export_report(self, file_type: ExportFileType, file_path: pathlib.Path) -> None:
        """Export the report, then tell the pane the export ended.

        Info:
            The app shows the outcome, so it is seen even if the report is closed meanwhile.
        """
        try:
            match file_type:
                case self.ExportFileType.JSON:
                    save_report(self.report, file_path)
                case self.ExportFileType.PDF if isinstance(self.report, AuthorReport):
                    # The file type selector only offers PDF for author reports.
                    render_pdf(self.report, file_path)
        except OSError as exc:
            self._notify_export_error(f"{file_path} could not be written: {exc.strerror or exc}")
        except RuntimeError as exc:
            # Typst raises it when it can't typeset the PDF, as when its packages can't be downloaded.
            self._notify_export_error(f"The PDF could not be typeset. {exc}")
        else:
            self.app.call_from_thread(
                self.app.notify,
                title="Report exported successfully!",
                message=f"The report was exported correctly. You can go see it at [i]{file_path}[/]",
                timeout=20.0,
            )
        finally:
            self.post_message(self.ExportFinished())

    def _notify_export_error(self, message: str) -> None:
        """Explain why the export failed, from the thread exporting."""
        self.app.call_from_thread(
            self.app.notify, title="Error exporting report!", message=message, severity="error", timeout=20.0, markup=False
        )

    @on(ExportFinished)
    def enable_export(self) -> None:
        """Let the report be exported again, for example in the other format, to the directory chosen."""
        self.query_one("#export-report-button", Button).disabled = self.query_one(FileSystemSelector).path_selected is None

    @on(Button.Pressed, "#export-report-button")
    async def export_report(self) -> None:
        """Handle export report button."""
        export_path = self.query_one(FileSystemSelector).path_selected
        file_name = self.query_one(Input).value
        file_type = self.query_one(self.ExportTypeSelector).value

        if export_path and file_name and file_type:
            # Disabled until the export ends, so a second press doesn't write the file twice.
            self.query_one("#export-report-button", Button).disabled = True
            self._export_report(file_type=file_type, file_path=export_path.joinpath(file_name))

    def compose(self) -> ComposeResult:
        """Compose content pane."""
        suggest_file_name = f"{self.suggest_prefix}-{datetime.now().strftime('%m-%d-%Y')}.json"

        with Vertical(id="export-form"):
            with Vertical(classes="export-form-input-container"):
                yield Label("[b]File name:[/]", classes="export-form-label")
                with Horizontal(classes="file-selector-container"):
                    type_options = list(self.ExportFileType.__members__.items())
                    selector_disabled = isinstance(self.report, InstitutionReport)

                    yield Input(value=suggest_file_name, placeholder="report.json", classes="export-form-input")
                    yield self.ExportTypeSelector(
                        options=type_options, value=self.ExportFileType.JSON, allow_blank=False, disabled=selector_disabled
                    )

            with Vertical(classes="export-form-input-container"):
                yield Label("[b]Export Directory:[/]", classes="export-form-label")
                yield FileSystemSelector(path=pathlib.Path.home(), only_dir=True)

            with Horizontal(classes="export-form-buttons"):
                yield Button("Export Report", variant="primary", disabled=True, id="export-report-button")
