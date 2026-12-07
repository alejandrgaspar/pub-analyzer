"""Input widgets."""

import re
from collections.abc import Iterable
from datetime import datetime
from typing import Any

from rich.highlighter import Highlighter
from textual import on
from textual.events import Key
from textual.suggester import Suggester
from textual.validation import ValidationResult, Validator
from textual.widgets import Input as TextualInput


class Input(TextualInput):
    """Input with extra bindings."""

    DEFAULT_CSS = """
    /* COLORS */
    $primary-color: #b91c1c;
    $primary-color-accent: #991b1b;
    $primary-color-highlight: #dc2626;

    Input {
        background: $boost;
        color: $text;
        border: tall $background;
    }

    Input:focus {
        border: tall $primary-color-accent;
    }
    Input.-invalid {
        border: tall orange 40%;
    }
    Input.-invalid:focus {
        border: tall orange 60%;
    }
    """

    def __init__(self, *args: Any, select_on_focus: bool = False, **kwargs: Any) -> None:
        # Unlike Textual's default, focusing keeps the cursor instead of selecting all the text.
        super().__init__(*args, select_on_focus=select_on_focus, **kwargs)

    @on(Key)
    def exit_focus(self, event: Key) -> None:
        """Unfocus from the input with esc KEY."""
        if event.key == "escape":
            self.screen.set_focus(None)


class DateSuggester(Suggester):
    """Suggest date format."""

    async def get_suggestion(self, value: str) -> str | None:
        """Gets a completion as of the current input date."""
        if match := re.match(r"^(?P<year>\d{1,4})(-|$)(?P<month>\d{1,2})?(-|$)(?P<day>\d{1,2})?$", value):
            date_comp = match.groupdict()

            year = date_comp["year"] or "yyyy"
            month = date_comp["month"] or "mm"
            day = date_comp["day"] or "dd"

            return f"{year}-{month}-{day}"
        return None


class DateValidator(Validator):
    """Accept real calendar dates formatted as `yyyy-mm-dd`."""

    FORMAT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
    """Shape of the dates accepted, which `strptime` alone doesn't enforce: it also takes `2024-2-5`."""

    def validate(self, value: str) -> ValidationResult:
        """Check that the value is shaped like `yyyy-mm-dd` and names a day that exists, like `2024-02-29`."""
        if self.FORMAT.fullmatch(value):
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                pass
            else:
                return self.success()

        return self.failure("Input must be a date formatted as `yyyy-mm-dd`")


class DateInput(Input):
    """Input with Date validation."""

    def __init__(
        self,
        value: str | None = None,
        placeholder: str = "",
        highlighter: Highlighter | None = None,
        password: bool = False,
        *,
        validators: Validator | Iterable[Validator] | None = None,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
    ) -> None:
        suggester = DateSuggester()

        super().__init__(
            value,
            placeholder,
            highlighter,
            password,
            suggester=suggester,
            validators=validators,
            name=name,
            id=id,
            classes=classes,
            disabled=disabled,
        )

        self.validators.append(DateValidator())
