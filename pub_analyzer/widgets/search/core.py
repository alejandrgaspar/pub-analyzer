"""Searchbar widget."""

from enum import Enum

from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Static

from pub_analyzer.errors import PubAnalyzerError
from pub_analyzer.widgets.common import Input, Select
from pub_analyzer.widgets.common.client import get_client

from .results import AuthorResultWidget, InstitutionResultWidget, ResultWidget


class SearchBar(Input):
    """SearchBar."""


class FinderWidget(Static):
    """Search in Open Alex API as-you-type Widget."""

    class Entity(Enum):
        """Kinds of entity that can be searched."""

        AUTHOR = "author"
        INSTITUTION = "institution"

    class EntityTypeSelector(Select[Entity]):
        """Entity_type Selector."""

    def __init__(self, entity: Entity = Entity.AUTHOR) -> None:
        self.entity = entity
        super().__init__()

    def compose(self) -> ComposeResult:
        """Generate an input field and displays the results."""
        entity_options = [(name.title(), entity) for name, entity in self.Entity.__members__.items()]

        with Horizontal(classes="searchbar-container"):
            yield SearchBar(placeholder="Search author")
            yield self.EntityTypeSelector(options=entity_options, value=self.Entity.AUTHOR, allow_blank=False)
        yield VerticalScroll(id="results-container")

    async def lookup(self, input: str) -> None:
        """Search in OpenAlex API."""
        client = get_client(self)
        results: list[ResultWidget]
        try:
            if self.entity is self.Entity.INSTITUTION:
                results = [InstitutionResultWidget(result) for result in await client.search_institutions(input)]
            else:
                results = [AuthorResultWidget(result) for result in await client.search_authors(input)]
        except PubAnalyzerError as exc:
            self.app.notify(title="Search failed!", message=str(exc), severity="error", timeout=20.0)
            return

        if input == self.query_one(Input).value:
            # Clear the results
            await self.query("#results-container > *").remove()
            await self.query_one("#results-container").mount_all(results)

    @on(Input.Changed)
    async def on_type(self, event: Input.Changed) -> None:
        """Coroutine to handle search input."""
        if event.value:
            # Look up the author in the background
            self.run_worker(self.lookup(event.value), exclusive=True)
        else:
            # Clear the results
            await self.query("#results-container > *").remove()

    @on(Select.Changed)
    async def on_select_entity(self, event: Select.Changed) -> None:
        """Change entity endpoint."""
        search_bar = self.query_one(SearchBar)
        match event.value:
            case self.Entity.INSTITUTION:
                self.entity = self.Entity.INSTITUTION
                search_bar.placeholder = "Search institution"
            case _:
                self.entity = self.Entity.AUTHOR
                search_bar.placeholder = "Search author"

        search_bar.value = ""
