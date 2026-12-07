"""Generate the screenshots of the User Guide from the real app.

The app runs headless against the live OpenAlex API, and each screenshot is saved as an SVG
file in `docs/assets/img/user/`. They show Paolo Amore (A5012515686), with a report of his
works published from 2010-01-01 to 2026-12-31, and Universidad de Colima for the institution
pages.

Usage, from the root of the repository:

    uv run --group docs python scripts/docs_screenshots.py                 # every screenshot
    uv run --group docs python scripts/docs_screenshots.py layout api-key  # only these
    uv run --group docs python scripts/docs_screenshots.py --list          # their names

`make docs-screenshots` takes them all.

It needs an OpenAlex API key, configured as for the app. The report is built in the app while
`report-progress` is taken, then kept in `.docs-screenshots-cache/` for the screenshots that
show it. Pass `--rebuild` to build it again, for example to pick up new citations.

`pdf-pages` typesets the PDF of that report with Typst, as the app exports it, and saves the
first page of each section and the page of the work that `work-details` shows.

The app sees a made-up home directory, so the screenshots show no file, folder or setting of
yours. The API key dialog shows a made-up key, and `notification-error` sends a made-up key
to OpenAlex to show how the app reports a rejected one.

The screenshots are set in JetBrains Mono, the default font of the Ghostty terminal. Each one
embeds the characters it shows, so every browser draws it alike. The font is downloaded into
`.docs-screenshots-cache/` the first time.
"""

import argparse
import asyncio
import base64
import hashlib
import html
import inspect
import io
import json
import os
import re
import shutil
import urllib.request
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from time import monotonic
from typing import Any, ClassVar, TypeVar
from unittest.mock import patch

import typst
from fontTools import subset
from fontTools.ttLib import TTFont
from textual.dom import DOMNode
from textual.notifications import SeverityLevel
from textual.pilot import Pilot
from textual.screen import Screen
from textual.widgets import Button, Checkbox, Collapsible, Label, ProgressBar, TabbedContent, TabPane

from pub_analyzer import AuthorReport, load_report, save_report
from pub_analyzer.internal.config import load_settings
from pub_analyzer.internal.openalex.client import API_KEY_ENV_VAR
from pub_analyzer.internal.render import TEMPLATES_PATH
from pub_analyzer.main import PubAnalyzerApp
from pub_analyzer.widgets.author.core import AuthorSummaryWidget
from pub_analyzer.widgets.body import MainContent
from pub_analyzer.widgets.common import FileSystemSelector, Input
from pub_analyzer.widgets.common.filesystem import FilteredDirectoryTree, PathSelectedBox, PathSelectorModal
from pub_analyzer.widgets.common.filters import DateRangeFilter
from pub_analyzer.widgets.common.input import DateInput
from pub_analyzer.widgets.institution.core import InstitutionSummaryWidget
from pub_analyzer.widgets.report.core import AuthorReportWidget, LoadReportWidget, ReportProgressWidget
from pub_analyzer.widgets.report.editor import EditWidget, TextEditor
from pub_analyzer.widgets.report.export import ExportReportPane
from pub_analyzer.widgets.report.work import DownloadPane, WorkModal
from pub_analyzer.widgets.search import FinderWidget
from pub_analyzer.widgets.search.core import SearchBar
from pub_analyzer.widgets.search.results import AuthorResultWidget, InstitutionResultWidget, ResultWidget
from pub_analyzer.widgets.settings import ApiKeyModal
from pub_analyzer.widgets.sidebar import SideBar

AUTHOR_ID = "A5012515686"
AUTHOR_NAME = "Paolo Amore"
INSTITUTION_ID = "I916541031"
INSTITUTION_NAME = "Universidad de Colima"
PUBLISHED_FROM = "2010-01-01"
PUBLISHED_TO = "2026-12-31"

SIZE = (130, 40)
"""Columns and lines of the terminal the app runs in, unless --size says otherwise."""

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "docs" / "assets" / "img" / "user"
CACHE_DIR = ROOT / ".docs-screenshots-cache"
REPORT_CACHE = CACHE_DIR / "author-report.json"

DEFAULT_HOME = Path("/tmp/pub-analyzer-docs/researcher")
"""Made-up home directory the app sees, recreated on every run. Its path is short, as the file pickers show it."""

HOME_FOLDERS = ("Desktop", "Documents", "Downloads", "Reports")
HOME_MARKER = ".pub-analyzer-docs"
"""File marking a home directory made by this script, so that it is safe to delete."""

FAKE_API_KEY = "docs-example-key-not-a-real-one"
"""Key typed in the API key dialog, and sent to OpenAlex to show how a rejected key is reported."""

PDF_SECTIONS = {"author": "Author.", "works": "Works.", "sources": "Sources."}
"""First pages of the PDF report saved as `pdf-<name>.svg`, by the title of their section."""

PDF_PAGES_QUERY = """\
#include "author_report.typ"
#context [#metadata((
  sections: query(heading.where(level: 1)).map(it => (it.body.at("text", default: ""), it.location().page())),
  work: query(label("work_" + sys.inputs.work)).first().location().page(),
))<docs-pages>]
"""
"""Typst document holding the PDF report, which tells where its sections and a work start."""

REPORT_TIMEOUT = 3600.0
"""Seconds the report may take to build."""

FONT_FAMILY = "JetBrains Mono"
FONT_URL = "https://raw.githubusercontent.com/JetBrains/JetBrainsMono/v2.304/fonts/ttf/{file}"
FONT_DIR = CACHE_DIR / "fonts"
FONT_FILES = {
    (False, False): ("JetBrainsMono-Regular.ttf", "a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f"),
    (True, False): ("JetBrainsMono-Bold.ttf", "5590990c82e097397517f275f430af4546e1c45cff408bde4255dad142479dcb"),
    (False, True): ("JetBrainsMono-Italic.ttf", "9d0a1f7a708e6af183f1193b7e81d40da294f5c67682c085d8401c60aac8ded4"),
    (True, True): ("JetBrainsMono-BoldItalic.ttf", "4039d5ce0ed225bf9c8b2c8c6436290ae2f356b7e90d70fa666227238324aa3b"),
}
"""File and SHA-256 of each face of the font, by whether it is bold and whether it is italic."""

SVG_STYLE = re.compile(r"\.(terminal-\d+-r\d+) \{([^}]*)\}")
SVG_TEXT = re.compile(r'<text class="(terminal-\d+-r\d+)"[^>]*>([^<]*)</text>')
SVG_FONT_FACES = re.compile(r"(?<=<style>)\s*(?:@font-face \{[^}]*\}\s*)+")
SVG_FONT_FAMILY = "font-family: Fira Code, monospace;"
"""Parts of the SVG Rich makes of the screen: text styles, text, and the font it asks for."""


class DocsApp(PubAnalyzerApp):
    """The app, keeping the errors it shows so that a screenshot of a failure isn't saved by mistake."""

    # Textual reads relative paths from the directory of the class's module, which is this script's.
    CSS_PATH: ClassVar[list[str | Path]] = [Path(inspect.getfile(PubAnalyzerApp)).parent / path for path in PubAnalyzerApp.CSS_PATH]

    def __init__(self, *, expect_errors: bool = False) -> None:
        super().__init__()
        self.expect_errors = expect_errors
        self.errors: list[str] = []

    def notify(
        self,
        message: str,
        *,
        title: str = "",
        severity: SeverityLevel = "information",
        timeout: float | None = None,
        markup: bool = True,
    ) -> None:
        """Show the notification, keeping it if it reports an error."""
        if severity == "error":
            self.errors.append(f"{title} {message}")
        super().notify(message, title=title, severity=severity, timeout=timeout, markup=markup)

    def check_errors(self) -> None:
        """Stop if the app reported an error it wasn't expected to."""
        if self.errors and not self.expect_errors:
            raise RuntimeError("The app reported an error:\n" + "\n".join(self.errors))


AppPilot = Pilot[DOMNode]
ScreenT = TypeVar("ScreenT", bound=Screen[Any])


@dataclass
class Context:
    """What a screenshot needs, and where it is saved."""

    name: str
    home: Path
    report: AuthorReport | None
    size: tuple[int, int] = SIZE

    @property
    def author_report(self) -> AuthorReport:
        """The report of the example author, which must be built or loaded already."""
        if self.report is None:
            raise RuntimeError(f"{self.name} needs the report, which wasn't built.")
        return self.report

    @property
    def report_file(self) -> Path:
        """The report saved in the made-up home directory, as exported by the app on this day."""
        path = self.home / "Reports" / f"paolo-{datetime.now().strftime('%m-%d-%Y')}.json"
        if not path.exists():
            save_report(self.author_report, path)
        return path

    async def save(self, pilot: AppPilot) -> None:
        """Save the screen as `<name>.svg`, once it settles."""
        # Focus left on a sidebar button, from the start or after a page change, makes it look chosen.
        focused = pilot.app.focused
        if focused is not None and any(isinstance(node, SideBar) for node in focused.ancestors_with_self):
            pilot.app.screen.set_focus(None)

        await pilot.wait_for_scheduled_animations()
        await pilot.pause(0.3)
        app_of(pilot).check_errors()

        path = OUTPUT_DIR / f"{self.name}.svg"
        path.write_text(sized(with_font(pilot.app.export_screenshot())), encoding="utf-8")
        print(f"Saved {path.relative_to(ROOT)}")


def sized(svg: str) -> str:
    """Give a screenshot the size of its view box.

    Textual leaves it out, and a figure in the docs, as wide as its content, then shows nothing.
    """
    view_box = re.search(r'<svg [^>]*viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
    if view_box is None:
        raise RuntimeError("The screenshot has no view box to take its size from.")

    width, height = view_box.groups()
    return svg.replace("<svg ", f'<svg width="{width}" height="{height}" ', 1)


def with_font(svg: str) -> str:
    """Set a screenshot in the font, embedding the characters each of its faces shows.

    Rich asks for Fira Code from the web, which browsers don't load for an image, so readers
    would see their own monospace font instead.
    """
    styles = dict(SVG_STYLE.findall(svg))
    shown: dict[tuple[bool, bool], set[str]] = {face: set() for face in FONT_FILES}
    for style, text in SVG_TEXT.findall(svg):
        rules = styles.get(style, "")
        shown["font-weight: bold" in rules, "font-style: italic" in rules].update(html.unescape(text))

    faces = "".join(font_face(*face, "".join(sorted(text))) for face, text in shown.items() if text)
    svg, replaced = SVG_FONT_FACES.subn(lambda _: f"\n{faces}\n    ", svg, count=1)
    if not replaced or SVG_FONT_FAMILY not in svg:
        raise RuntimeError("Rich no longer sets the font as expected. Update with_font.")

    return svg.replace(SVG_FONT_FAMILY, f'font-family: "{FONT_FAMILY}", monospace;')


def font_face(bold: bool, italic: bool, text: str) -> str:
    """The CSS rule of a face of the font, holding only the characters of the text."""
    font = TTFont(font_file(bold, italic))
    subsetter = subset.Subsetter()
    subsetter.populate(text=text)
    subsetter.subset(font)

    data = io.BytesIO()
    font.flavor = "woff"
    font.save(data)
    source = base64.b64encode(data.getvalue()).decode("ascii")

    return f"""\
    @font-face {{
        font-family: "{FONT_FAMILY}";
        src: url("data:font/woff;base64,{source}") format("woff");
        font-style: {"italic" if italic else "normal"};
        font-weight: {700 if bold else 400};
    }}
"""


def font_file(bold: bool, italic: bool) -> Path:
    """The file of a face of the font, downloaded the first time it is needed."""
    name, sha256 = FONT_FILES[bold, italic]
    path = FONT_DIR / name
    if not path.exists():
        url = FONT_URL.format(file=name)
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise RuntimeError(f"{url} isn't the font file expected.")

        FONT_DIR.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    return path


TakeShot = Callable[[AppPilot, Context], Awaitable[None]]


@dataclass(frozen=True)
class Shot:
    """A screenshot of the app, and how to take it."""

    take: TakeShot
    needs_report: bool = False
    expect_errors: bool = False


SHOTS: dict[str, Shot] = {}
"""Screenshots of the app, by name, in the order they are taken."""

PDF_SHOT = "pdf-pages"
"""Name of the pages of the PDF report, which are rendered by Typst instead of the app."""


def shot(name: str, *, needs_report: bool = False, expect_errors: bool = False) -> Callable[[TakeShot], TakeShot]:
    """Register a function that takes a screenshot of the app."""

    def register(take: TakeShot) -> TakeShot:
        SHOTS[name] = Shot(take=take, needs_report=needs_report, expect_errors=expect_errors)
        return take

    return register


# Helpers.


def app_of(pilot: AppPilot) -> DocsApp:
    """The app the pilot drives."""
    app = pilot.app
    assert isinstance(app, DocsApp)
    return app


async def wait_until(pilot: AppPilot, condition: Callable[[], bool], what: str, timeout: float = 60.0) -> None:
    """Wait for something the app does in the background, stopping early if it reports an error."""
    deadline = monotonic() + timeout
    while not condition():
        app_of(pilot).check_errors()
        if monotonic() > deadline:
            raise TimeoutError(f"Timed out waiting for {what}.")
        await pilot.pause(0.05)
    await pilot.pause()


async def wait_for_screen(pilot: AppPilot, screen_type: type[ScreenT]) -> ScreenT:
    """Wait for a screen of the given type to open, and return it."""
    await wait_until(pilot, lambda: isinstance(pilot.app.screen, screen_type), f"the {screen_type.__name__} screen")
    screen = pilot.app.screen
    assert isinstance(screen, screen_type)
    return screen


def select_tab(tabbed: TabbedContent, label: str) -> None:
    """Show the pane of a tabbed content that has the given tab label, leaving nested ones alone."""
    for pane in tabbed.query(TabPane):
        owner = pane.parent.parent if pane.parent else None
        if owner is tabbed and pane.id and tabbed.get_tab(pane.id).label_text == label:
            tabbed.active = pane.id
            return
    raise LookupError(f"No tab labeled {label!r}.")


async def search(pilot: AppPilot, query: str, entity: FinderWidget.Entity = FinderWidget.Entity.AUTHOR) -> FinderWidget:
    """Type a search in the Search page, and wait for its results."""
    finder = pilot.app.query_one(FinderWidget)
    if entity is not FinderWidget.Entity.AUTHOR:
        finder.query_one(FinderWidget.EntityTypeSelector).value = entity
        await pilot.pause()

    search_bar = finder.query_one(SearchBar)
    search_bar.focus()
    search_bar.value = query

    await wait_until(pilot, lambda: bool(finder.query(ResultWidget)), f"the results of {query!r}")
    await pilot.app.workers.wait_for_complete()
    await pilot.pause()
    return finder


async def open_author_profile(pilot: AppPilot) -> AuthorSummaryWidget:
    """Search for the example author and open their profile."""
    finder = await search(pilot, AUTHOR_NAME)
    result = next(result for result in finder.query(AuthorResultWidget) if str(result.author_result.id).endswith(AUTHOR_ID))
    result.query_one(Button).press()

    await wait_until(pilot, lambda: bool(pilot.app.query("_AuthorSummaryWidget")), "the author's profile")
    return pilot.app.query_one(AuthorSummaryWidget)


async def open_institution_profile(pilot: AppPilot) -> InstitutionSummaryWidget:
    """Search for the example institution and open its profile."""
    finder = await search(pilot, INSTITUTION_NAME, FinderWidget.Entity.INSTITUTION)
    result = next(result for result in finder.query(InstitutionResultWidget) if str(result.institution_result.id).endswith(INSTITUTION_ID))
    result.query_one(Button).press()

    await wait_until(pilot, lambda: bool(pilot.app.query("_InstitutionSummaryWidget")), "the institution's profile")
    return pilot.app.query_one(InstitutionSummaryWidget)


async def filter_publication_dates(pilot: AppPilot, summary: AuthorSummaryWidget) -> None:
    """Open the report filters and limit the report to the works published in the example range."""
    summary.query_one(Collapsible).collapsed = False
    date_filter = summary.query_one("#author-date-range-filter", DateRangeFilter)
    date_filter.query_one(Checkbox).value = True
    await pilot.pause()

    date_filter.query_one("#from-date", DateInput).value = PUBLISHED_FROM
    to_date = date_filter.query_one("#to-date", DateInput)
    to_date.focus()
    to_date.value = PUBLISHED_TO
    await pilot.pause()

    summary.scroll_end(animate=False)
    await pilot.pause()


async def show_report(pilot: AppPilot, report: AuthorReport) -> AuthorReportWidget:
    """Show the report in place of the Search page, as Load report does."""
    report_widget = AuthorReportWidget(report=report)
    main_content = pilot.app.query_one(MainContent)
    await main_content.update_content(MainContent.UpdateMainContent(new_widget=report_widget, title=report.author.display_name))
    await pilot.pause()
    return report_widget


def most_cited_work(report: AuthorReport, condition: Callable[[int], bool] = lambda idx: True) -> int:
    """Position of the most cited work in the report among those meeting the condition."""
    candidates = [idx for idx in range(len(report.works)) if condition(idx)]
    return max(candidates, key=lambda idx: len(report.works[idx].cited_by))


async def open_work(pilot: AppPilot, report: AuthorReport, idx: int) -> WorkModal:
    """Open the details of a work, as clicking its number in the works table does."""
    pilot.app.push_screen(WorkModal(work_report=report.works[idx], author=report.author))
    return await wait_for_screen(pilot, WorkModal)


async def open_picker(pilot: AppPilot, selector: FileSystemSelector) -> tuple[PathSelectorModal, FilteredDirectoryTree]:
    """Open a file picker, as clicking its box does, and wait for it to list the home directory."""
    selector.query_one(PathSelectedBox).post_message(PathSelectedBox.Selected())
    picker = await wait_for_screen(pilot, PathSelectorModal)
    tree = picker.query_one(FilteredDirectoryTree)
    await wait_until(pilot, lambda: bool(tree.root.children), "the home directory to be listed")
    tree.focus()
    return picker, tree


async def highlight(pilot: AppPilot, tree: FilteredDirectoryTree, path: Path) -> None:
    """Move the cursor of a file picker to a path, expanding the folders on the way."""
    node = tree.root
    for part in path.relative_to(Path(tree.path)).parts:
        if not node.is_expanded:
            node.expand()
        await wait_until(pilot, lambda node=node: bool(node.children), f"{part} to be listed")
        node = next(child for child in node.children if child.data and child.data.path.name == part)
    tree.move_cursor(node)
    await pilot.pause()


async def close_picker(pilot: AppPilot, picker: PathSelectorModal) -> None:
    """Confirm the path chosen in a file picker."""
    picker.query_one("#done-button", Button).press()
    await wait_until(pilot, lambda: pilot.app.screen is not picker, "the file picker to close")


async def choose_directory(pilot: AppPilot, selector: FileSystemSelector, path: Path) -> None:
    """Choose a directory in a directory picker."""
    picker, tree = await open_picker(pilot, selector)
    await highlight(pilot, tree, path)
    await close_picker(pilot, picker)


async def pick_report_file(pilot: AppPilot, path: Path) -> PathSelectorModal:
    """Open the Load report page and choose a report in its file picker, leaving the picker open."""
    pilot.app.query_one("#load-sidebar-button", Button).press()
    await wait_until(pilot, lambda: bool(pilot.app.query(LoadReportWidget)), "the Load report page")

    picker, tree = await open_picker(pilot, pilot.app.query_one(LoadReportWidget).query_one(FileSystemSelector))
    await highlight(pilot, tree, path)
    assert tree.cursor_node is not None
    tree.select_node(tree.cursor_node)
    await wait_until(pilot, lambda: not picker.query_one("#done-button", Button).disabled, "the report file to be chosen")
    return picker


@contextmanager
def api_key(key: str | None) -> Iterator[None]:
    """Use another API key, or none at all, for a while."""
    with patch.dict(os.environ):
        if key is None:
            os.environ.pop(API_KEY_ENV_VAR, None)
        else:
            os.environ[API_KEY_ENV_VAR] = key
        yield


# Screenshots of the app, in the order of the guide.


@shot("api-key")
async def take_api_key(pilot: AppPilot, ctx: Context) -> None:
    """The API key dialog, with a key pasted and hidden."""
    # Without the variable, the dialog shows no warning about it.
    with api_key(None):
        pilot.app.query_one("#api-key-sidebar-button", Button).press()
        dialog = await wait_for_screen(pilot, ApiKeyModal)
        key_input = dialog.query_one(Input)
        key_input.focus()
        key_input.value = FAKE_API_KEY
        await ctx.save(pilot)


@shot("search-authors")
async def take_search_authors(pilot: AppPilot, ctx: Context) -> None:
    """The results of searching for the example author."""
    await search(pilot, AUTHOR_NAME)
    await ctx.save(pilot)


@shot("search-institutions")
async def take_search_institutions(pilot: AppPilot, ctx: Context) -> None:
    """The results of searching for the example institution."""
    await search(pilot, INSTITUTION_NAME, FinderWidget.Entity.INSTITUTION)
    await ctx.save(pilot)


@shot("author-profile")
async def take_author_profile(pilot: AppPilot, ctx: Context) -> None:
    """The profile of the example author, from the top."""
    await open_author_profile(pilot)
    await ctx.save(pilot)


@shot("institution-profile")
async def take_institution_profile(pilot: AppPilot, ctx: Context) -> None:
    """The profile of the example institution, from the top."""
    await open_institution_profile(pilot)
    await ctx.save(pilot)


@shot("report-filters")
async def take_report_filters(pilot: AppPilot, ctx: Context) -> None:
    """The report filters, limiting the report to the example publication dates."""
    summary = await open_author_profile(pilot)
    await filter_publication_dates(pilot, summary)
    await ctx.save(pilot)


@shot("report-progress")
async def take_report_progress(pilot: AppPilot, ctx: Context) -> None:
    """The report being built, part way through its citations. The report is then kept for the other screenshots."""
    summary = await open_author_profile(pilot)
    await filter_publication_dates(pilot, summary)
    summary.query_one("#make-report-button", Button).press()
    print(f"Building the report of {AUTHOR_NAME}. It can take a few minutes.")

    await wait_until(pilot, lambda: bool(pilot.app.query(ReportProgressWidget)), "the report to start")
    progress = pilot.app.query_one(ReportProgressWidget)

    def citations_under_way() -> bool:
        description = str(progress.query_one(Label).render())
        bar = progress.query_one(ProgressBar)
        return description.startswith("Retrieving citations") and bar.total is not None and bar.progress >= bar.total * 0.4

    await wait_until(pilot, citations_under_way, "the citations to be retrieved", timeout=REPORT_TIMEOUT)
    await ctx.save(pilot)

    await wait_until(pilot, lambda: bool(pilot.app.query(AuthorReportWidget)), "the report to be built", timeout=REPORT_TIMEOUT)
    ctx.report = pilot.app.query_one(AuthorReportWidget).report
    CACHE_DIR.mkdir(exist_ok=True)
    save_report(ctx.report, REPORT_CACHE)
    print(f"Kept the report in {REPORT_CACHE.relative_to(ROOT)}")


@shot("layout", needs_report=True)
async def take_layout(pilot: AppPilot, ctx: Context) -> None:
    """The whole app, showing the report on its first tab."""
    await show_report(pilot, ctx.author_report)
    await ctx.save(pilot)


@shot("report-author-tab", needs_report=True)
async def take_report_author_tab(pilot: AppPilot, ctx: Context) -> None:
    """The Author tab of the report, showing the author's institutions."""
    report_widget = await show_report(pilot, ctx.author_report)
    select_tab(report_widget.query_one("#author-tables-container", TabbedContent), "Institutions")
    await ctx.save(pilot)


@shot("report-works-tab", needs_report=True)
async def take_report_works_tab(pilot: AppPilot, ctx: Context) -> None:
    """The Works tab of the report, with the focus in the report so the footer shows its shortcut."""
    report_widget = await show_report(pilot, ctx.author_report)
    tabbed = report_widget.query_one("#main-container", TabbedContent)
    select_tab(tabbed, "Works")
    tabbed.query_one("ContentTabs").focus()
    await ctx.save(pilot)


@shot("report-sources-tab", needs_report=True)
async def take_report_sources_tab(pilot: AppPilot, ctx: Context) -> None:
    """The Sources tab of the report."""
    report_widget = await show_report(pilot, ctx.author_report)
    select_tab(report_widget.query_one("#main-container", TabbedContent), "Sources")
    await ctx.save(pilot)


@shot("work-details", needs_report=True)
async def take_work_details(pilot: AppPilot, ctx: Context) -> None:
    """The details of the most cited work, listing the works that cite it."""
    report = ctx.author_report
    await show_report(pilot, report)
    details = await open_work(pilot, report, most_cited_work(report))
    select_tab(details.query_one("#tables-container", TabbedContent), "Cited By Works")
    await ctx.save(pilot)


@shot("work-abstract-editor", needs_report=True)
async def take_work_abstract_editor(pilot: AppPilot, ctx: Context) -> None:
    """The editor open on the abstract of the most cited work that has one."""
    report = ctx.author_report
    await show_report(pilot, report)
    idx = most_cited_work(report, lambda idx: bool(report.works[idx].work.abstract))
    details = await open_work(pilot, report, idx)
    details.query_one(EditWidget).query_one(Button).press()
    await wait_for_screen(pilot, TextEditor)
    await ctx.save(pilot)


@shot("work-download", needs_report=True)
async def take_work_download(pilot: AppPilot, ctx: Context) -> None:
    """The Download tab of the most cited work with a free PDF, ready to download it to Downloads."""
    report = ctx.author_report
    await show_report(pilot, report)

    def has_pdf(idx: int) -> bool:
        location = report.works[idx].work.best_oa_location
        return bool(location and location.pdf_url)

    details = await open_work(pilot, report, most_cited_work(report, has_pdf))
    select_tab(details.query_one("#tables-container", TabbedContent), "Download")
    await pilot.pause()
    await choose_directory(pilot, details.query_one(DownloadPane).query_one(FileSystemSelector), ctx.home / "Downloads")
    await ctx.save(pilot)


@shot("export-pane", needs_report=True)
async def take_export_pane(pilot: AppPilot, ctx: Context) -> None:
    """The Export tab, ready to export the PDF to Reports."""
    report_widget = await show_report(pilot, ctx.author_report)
    select_tab(report_widget.query_one("#main-container", TabbedContent), "Export")
    pane = report_widget.query_one(ExportReportPane)
    pane.query_one(ExportReportPane.ExportTypeSelector).value = ExportReportPane.ExportFileType.PDF
    await pilot.pause()
    await choose_directory(pilot, pane.query_one(FileSystemSelector), ctx.home / "Reports")
    await ctx.save(pilot)


@shot("export-directory-picker", needs_report=True)
async def take_export_directory_picker(pilot: AppPilot, ctx: Context) -> None:
    """The directory picker of the Export tab, on Reports."""
    report_widget = await show_report(pilot, ctx.author_report)
    select_tab(report_widget.query_one("#main-container", TabbedContent), "Export")
    _, tree = await open_picker(pilot, report_widget.query_one(ExportReportPane).query_one(FileSystemSelector))
    await highlight(pilot, tree, ctx.home / "Reports")
    await ctx.save(pilot)


@shot("load-report", needs_report=True)
async def take_load_report(pilot: AppPilot, ctx: Context) -> None:
    """The Load report page, with the exported report chosen."""
    picker = await pick_report_file(pilot, ctx.report_file)
    await close_picker(pilot, picker)
    await ctx.save(pilot)


@shot("load-file-picker", needs_report=True)
async def take_load_file_picker(pilot: AppPilot, ctx: Context) -> None:
    """The file picker of the Load report page, with the exported report chosen."""
    await pick_report_file(pilot, ctx.report_file)
    await ctx.save(pilot)


@shot("notification-error", expect_errors=True)
async def take_notification_error(pilot: AppPilot, ctx: Context) -> None:
    """The notification shown when OpenAlex rejects the API key, here a made-up one."""
    summary = await open_author_profile(pilot)
    with api_key(FAKE_API_KEY):
        summary.query_one("#make-report-button", Button).press()
        await wait_until(pilot, lambda: bool(app_of(pilot).errors), "OpenAlex to reject the key")
    await ctx.save(pilot)


# Running them.


def render_pdf_pages(report: AuthorReport) -> None:
    """Save pages of the PDF report, typeset like the app exports them.

    The first page of each section in `PDF_SECTIONS` is saved as `pdf-<name>.svg`, and the first
    page of the most cited work, the one `work-details` shows, as `pdf-work.svg`.
    """
    inputs = {"report": report.model_dump_json(by_alias=True), "version": version("pub-analyzer")}
    work = most_cited_work(report)

    found = json.loads(
        typst.query(
            PDF_PAGES_QUERY.encode(),
            "<docs-pages>",
            field="value",
            one=True,
            root=TEMPLATES_PATH,
            sys_inputs={**inputs, "work": str(work)},
        )
    )
    sections = dict(found["sections"])
    if missing := [title for title in PDF_SECTIONS.values() if title not in sections]:
        raise RuntimeError(f"The PDF report has no section titled {', '.join(missing)}. Update PDF_SECTIONS.")
    pages = {name: sections[title] for name, title in PDF_SECTIONS.items()} | {"work": found["work"]}

    svg = typst.compile(TEMPLATES_PATH / "author_report.typ", format="svg", sys_inputs=inputs)
    svg_pages = svg if isinstance(svg, list) else [svg]

    for name, number in sorted(pages.items(), key=lambda page: page[1]):
        path = OUTPUT_DIR / f"pdf-{name}.svg"
        path.write_bytes(svg_pages[number - 1])
        print(f"Saved {path.relative_to(ROOT)}, page {number} of {len(svg_pages)}")


def make_home(path: Path) -> Path:
    """Create the made-up home directory, replacing the one of a previous run.

    Returns:
        Its resolved path, as the file pickers show it.
    """
    if path.exists():
        if not (path / HOME_MARKER).exists():
            raise SystemExit(f"{path} exists and wasn't made by this script. Pass another --home.")
        shutil.rmtree(path)

    for folder in HOME_FOLDERS:
        (path / folder).mkdir(parents=True)
    (path / HOME_MARKER).touch()
    return path.resolve()


@contextmanager
def made_up_home(home: Path, key: str) -> Iterator[None]:
    """Make the app see the made-up home directory and its configuration, with the given API key."""
    with patch.dict(os.environ), patch.object(Path, "home", classmethod(lambda cls: home)):
        os.environ.pop("XDG_CONFIG_HOME", None)
        os.environ["APPDATA"] = str(home / "AppData" / "Roaming")
        os.environ[API_KEY_ENV_VAR] = key
        yield


async def take_shot(shot: Shot, ctx: Context) -> None:
    """Take a screenshot in a new run of the app."""
    app = DocsApp(expect_errors=shot.expect_errors)
    async with app.run_test(size=ctx.size, notifications=shot.expect_errors) as pilot:
        await pilot.pause()
        await shot.take(pilot, ctx)


async def take_shots(names: list[str], home: Path, rebuild: bool, size: tuple[int, int]) -> None:
    """Take the screenshots, building the report first if one needs it and it isn't kept."""
    report = None if rebuild or not REPORT_CACHE.exists() else load_report(REPORT_CACHE, AuthorReport)

    needs_report = PDF_SHOT in names or any(SHOTS[name].needs_report for name in names if name in SHOTS)
    if needs_report and report is None and "report-progress" not in names:
        names = ["report-progress", *names]

    for name in [name for name in SHOTS if name in names]:
        ctx = Context(name=name, home=home, report=report, size=size)
        await take_shot(SHOTS[name], ctx)
        report = ctx.report

    if PDF_SHOT in names:
        assert report is not None
        render_pdf_pages(report)


def terminal_size(value: str) -> tuple[int, int]:
    """Read a terminal size written as `COLUMNSxLINES`, like `120x36`."""
    columns, _, lines = value.partition("x")
    try:
        return int(columns), int(lines)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not COLUMNSxLINES, like 120x36") from None


def main() -> None:
    """Take the screenshots named on the command line, or all of them."""
    names = [*SHOTS, PDF_SHOT]

    parser = argparse.ArgumentParser(description="Generate the screenshots of the User Guide from the real app.")
    parser.add_argument("shots", nargs="*", metavar="SHOT", help="screenshots to take, all when none is named; see --list")
    parser.add_argument("--list", action="store_true", help="list the screenshots and exit")
    parser.add_argument("--rebuild", action="store_true", help="build the report again instead of using the one kept")
    parser.add_argument("--size", type=terminal_size, default=SIZE, help=f"terminal size as COLUMNSxLINES (default: {SIZE[0]}x{SIZE[1]})")
    parser.add_argument("--home", type=Path, default=DEFAULT_HOME, help=f"made-up home directory (default: {DEFAULT_HOME})")
    args = parser.parse_args()

    if args.list:
        print("\n".join(names))
        return

    if unknown := [name for name in args.shots if name not in names]:
        parser.error(f"unknown screenshots: {', '.join(unknown)}. See --list.")

    key = load_settings().api_key
    if key is None:
        raise SystemExit("Configure an OpenAlex API key as for the app, or set the PUB_ANALYZER_API_KEY environment variable.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    home = make_home(args.home)
    with made_up_home(home, key):
        asyncio.run(take_shots(args.shots or names, home, args.rebuild, args.size))


if __name__ == "__main__":
    main()
