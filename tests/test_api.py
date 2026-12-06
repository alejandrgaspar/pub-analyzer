"""Test the public clients from pub_analyzer/api.py."""

import asyncio
import datetime
import gc
import subprocess
import sys
import threading
from typing import Any

import httpx2 as httpx
import pytest

from pub_analyzer import (
    AsyncPubAnalyzer,
    AuthenticationError,
    ConfigError,
    DateRange,
    NetworkError,
    NotFoundError,
    OpenAlexError,
    PubAnalyzer,
    PubAnalyzerError,
    RateLimitError,
    ReportProgress,
)
from pub_analyzer.internal.config import config_path
from pub_analyzer.internal.openalex.client import API_KEY_ENV_VAR
from pub_analyzer.internal.report import make_author_report
from pub_analyzer.models.author import Author
from tests import http_mock
from tests.data.author import AUTHOR, AUTHOR_OPEN_ALEX_ID, AUTHOR_RESULT, AUTHOR_RESULT_OBJECT
from tests.data.institution import INSTITUTION, INSTITUTION_OPEN_ALEX_ID, INSTITUTION_RESULT
from tests.data.work import WORK

AUTHOR_URL = f"https://api.openalex.org/authors/{AUTHOR_OPEN_ALEX_ID}"
INSTITUTION_URL = f"https://api.openalex.org/institutions/{INSTITUTION_OPEN_ALEX_ID}"
WORKS_URL = "https://api.openalex.org/works"


def works_page(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a single, final page of works."""
    return {"meta": {"count": len(results), "per_page": 200, "next_cursor": None}, "results": results}


def mock_empty_works(openalex: http_mock.MockRouter) -> http_mock.Route:
    """Answer every works request with no works."""
    return openalex.get(url__startswith=WORKS_URL).mock(return_value=httpx.Response(200, json=works_page([])))


# --- Date ranges ----------------------------------------------------------------------


def test_date_range_keeps_only_the_date_of_a_datetime() -> None:
    """A datetime and the date it falls on make the same range."""
    from_datetimes = DateRange(start=datetime.datetime(2020, 1, 1, 15), end=datetime.datetime(2020, 12, 31, 8))

    assert from_datetimes == DateRange(start=datetime.date(2020, 1, 1), end=datetime.date(2020, 12, 31))
    assert type(from_datetimes.start) is datetime.date


def test_date_range_may_be_open_ended() -> None:
    """Either end can be left out."""
    assert DateRange(start=datetime.date(2020, 1, 1)).end is None
    assert DateRange(end=datetime.date(2020, 1, 1)).start is None


def test_date_range_must_be_in_order() -> None:
    """A range ending before it starts is refused, but a single day is fine."""
    with pytest.raises(ValueError, match="after it ends"):
        DateRange(start=datetime.date(2021, 1, 1), end=datetime.date(2020, 1, 1))

    DateRange(start=datetime.date(2020, 1, 1), end=datetime.date(2020, 1, 1))


# --- Construction ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "options",
    [
        pytest.param({"requests_per_second": 0}, id="requests_per_second"),
        pytest.param({"max_concurrency": 0}, id="max_concurrency"),
        pytest.param({"max_attempts": 0}, id="max_attempts"),
        pytest.param({"timeout": 0}, id="timeout"),
    ],
)
def test_invalid_limits_are_refused(options: dict[str, Any]) -> None:
    """Limits that could never let a request through are refused up front."""
    with pytest.raises(ValueError):
        AsyncPubAnalyzer(**options)

    with pytest.raises(ValueError):
        PubAnalyzer(**options)


def test_importing_the_package_leaves_the_interface_and_renderer_unloaded() -> None:
    """Scripts and notebooks importing the package pay for neither Textual nor Typst."""
    code = "import sys, pub_analyzer; print(sorted(name for name in ('textual', 'typst') if name in sys.modules))"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)

    assert result.stdout.strip() == "[]"


# --- Lookups --------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "author",
    [
        pytest.param(AUTHOR_OPEN_ALEX_ID, id="key"),
        pytest.param(f"https://openalex.org/{AUTHOR_OPEN_ALEX_ID}", id="url"),
        pytest.param(f" {AUTHOR_OPEN_ALEX_ID.lower()} ", id="lower-case-with-spaces"),
        pytest.param(AUTHOR_RESULT_OBJECT, id="search-result"),
    ],
)
async def test_get_author_accepts_any_form_of_id(author: Any) -> None:
    """An author can be named by its key, its URL, or a Model of it."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))

        async with AsyncPubAnalyzer() as pa:
            found = await pa.get_author(author)

    assert isinstance(found, Author)
    assert found.display_name == AUTHOR["display_name"]


@pytest.mark.asyncio
async def test_get_institution() -> None:
    """An institution is looked up by its ID."""
    with http_mock.mock() as openalex:
        openalex.get(INSTITUTION_URL).mock(return_value=httpx.Response(200, json=INSTITUTION))

        async with AsyncPubAnalyzer() as pa:
            found = await pa.get_institution(f"https://openalex.org/{INSTITUTION_OPEN_ALEX_ID}")

    assert found.display_name == INSTITUTION["display_name"]


@pytest.mark.asyncio
async def test_ids_of_the_wrong_entity_are_refused_before_any_request() -> None:
    """A mistaken ID fails right away, rather than as a confusing answer from OpenAlex."""
    # No route is mocked, so any request fails the test.
    with http_mock.mock():
        async with AsyncPubAnalyzer() as pa:
            with pytest.raises(ValueError, match="not an OpenAlex author ID"):
                await pa.get_author(INSTITUTION_OPEN_ALEX_ID)

            with pytest.raises(ValueError, match="not an OpenAlex institution ID"):
                await pa.institution_report(AUTHOR_OPEN_ALEX_ID)

            with pytest.raises(ValueError, match="not an OpenAlex author ID"):
                await pa.author_report(AUTHOR_OPEN_ALEX_ID, extra_profiles=["https://openalex.org/"])


@pytest.mark.asyncio
async def test_search_authors_sends_the_query_as_typed() -> None:
    """Reserved characters stay part of the query, and results come with their institution."""
    with http_mock.mock() as openalex:
        route = openalex.get(url__startswith="https://api.openalex.org/autocomplete/authors").mock(
            return_value=httpx.Response(200, json={"results": [AUTHOR_RESULT]})
        )

        async with AsyncPubAnalyzer() as pa:
            results = await pa.search_authors("Molina & co #1")

    assert [result.display_name for result in results] == [AUTHOR_RESULT["display_name"]]
    params = route.calls[0].request.url.params
    assert params["q"] == "Molina & co #1"
    assert params["author_hint"] == "institution"


@pytest.mark.asyncio
async def test_search_institutions() -> None:
    """Institutions are searched on their own endpoint."""
    with http_mock.mock() as openalex:
        route = openalex.get(url__startswith="https://api.openalex.org/autocomplete/institutions").mock(
            return_value=httpx.Response(200, json={"results": [INSTITUTION_RESULT]})
        )

        async with AsyncPubAnalyzer() as pa:
            results = await pa.search_institutions("Colima")

    assert [result.display_name for result in results] == [INSTITUTION_RESULT["display_name"]]
    assert route.calls[0].request.url.params["q"] == "Colima"


@pytest.mark.asyncio
async def test_blank_searches_find_nothing_without_asking() -> None:
    """There is nothing to search for in a blank query."""
    with http_mock.mock():
        async with AsyncPubAnalyzer() as pa:
            assert await pa.search_authors("  ") == []
            assert await pa.search_institutions("") == []


# --- Reports --------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_author_report_from_an_id_looks_the_author_up_first() -> None:
    """Given an ID, the report fetches the author, then the works of every profile in the range."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))
        works = mock_empty_works(openalex)

        async with AsyncPubAnalyzer() as pa:
            report = await pa.author_report(
                AUTHOR_OPEN_ALEX_ID,
                extra_profiles=["https://openalex.org/A2", AUTHOR_RESULT_OBJECT.model_copy(update={"id": "https://openalex.org/A3"})],
                published=DateRange(start=datetime.date(2020, 1, 1), end=datetime.date(2021, 12, 31)),
            )

    assert report.author.display_name == AUTHOR["display_name"]
    assert works.calls[0].request.url.params["filter"] == (
        f"author.id:{AUTHOR_OPEN_ALEX_ID}|A2|A3,from_publication_date:2020-01-01,to_publication_date:2021-12-31"
    )


@pytest.mark.asyncio
async def test_author_report_from_a_whole_author_skips_the_lookup() -> None:
    """An `Author` already has everything the report needs."""
    # Only works are mocked, so looking the author up would fail the test.
    with http_mock.mock() as openalex:
        mock_empty_works(openalex)

        async with AsyncPubAnalyzer() as pa:
            report = await pa.author_report(Author(**AUTHOR))

    assert report.works == []


@pytest.mark.asyncio
async def test_cited_range_filters_the_citing_works() -> None:
    """The cited range applies to the works citing each work, and only to them."""
    cited_work = dict(WORK) | {"cited_by_count": 1, "locations": []}

    def works_handler(request: httpx.Request) -> httpx.Response:
        """Serve the author's work, then no citations for it."""
        results = [cited_work] if request.url.params["filter"].startswith("author.id:") else []
        return httpx.Response(200, json=works_page(results))

    with http_mock.mock() as openalex:
        works = openalex.get(url__startswith=WORKS_URL).mock(side_effect=works_handler)

        async with AsyncPubAnalyzer() as pa:
            await pa.author_report(Author(**AUTHOR), cited=DateRange(start=datetime.date(2022, 1, 1)))

    listing, citations = (call.request.url.params["filter"] for call in works.calls)
    assert listing == f"author.id:{AUTHOR_OPEN_ALEX_ID}"
    assert citations.startswith("cites:")
    assert citations.endswith(",from_publication_date:2022-01-01")


@pytest.mark.asyncio
async def test_institution_report_from_an_id() -> None:
    """Institution reports look the institution up, then list the works of its profiles."""
    with http_mock.mock() as openalex:
        openalex.get(INSTITUTION_URL).mock(return_value=httpx.Response(200, json=INSTITUTION))
        works = mock_empty_works(openalex)

        async with AsyncPubAnalyzer() as pa:
            report = await pa.institution_report(INSTITUTION_OPEN_ALEX_ID, extra_profiles=["I2"])

    assert report.institution.display_name == INSTITUTION["display_name"]
    assert works.calls[0].request.url.params["filter"] == f"institutions.id:{INSTITUTION_OPEN_ALEX_ID}|I2"


@pytest.mark.asyncio
async def test_report_progress_reaches_the_callback() -> None:
    """Progress is reported as the report advances."""
    updates: list[ReportProgress] = []

    with http_mock.mock() as openalex:
        mock_empty_works(openalex)

        async with AsyncPubAnalyzer() as pa:
            await pa.author_report(Author(**AUTHOR), on_progress=updates.append)

    assert updates


# --- Shared session -------------------------------------------------------------------


@pytest.mark.asyncio
async def test_concurrent_calls_share_one_request_budget() -> None:
    """However many calls run at once, no more than `max_concurrency` requests are in flight."""
    in_flight = 0
    most_in_flight = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal in_flight, most_in_flight
        in_flight += 1
        most_in_flight = max(most_in_flight, in_flight)
        await asyncio.sleep(0.01)
        in_flight -= 1
        return httpx.Response(200, json=AUTHOR)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        async with AsyncPubAnalyzer(max_concurrency=2, http_client=http_client) as pa:
            await asyncio.gather(*(pa.get_author(AUTHOR_OPEN_ALEX_ID) for _ in range(8)))

        # The client was given, so whoever gave it closes it.
        assert not http_client.is_closed

    assert most_in_flight == 2


@pytest.mark.asyncio
async def test_a_closed_client_refuses_calls() -> None:
    """Closing is final, and closing again does nothing."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))

        pa = AsyncPubAnalyzer()
        await pa.get_author(AUTHOR_OPEN_ALEX_ID)
        await pa.aclose()
        await pa.aclose()

    with pytest.raises(RuntimeError, match="closed"):
        await pa.get_author(AUTHOR_OPEN_ALEX_ID)


# --- API key --------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_an_explicit_api_key_is_sent() -> None:
    """A key given to the client travels with every request."""
    with http_mock.mock() as openalex:
        route = openalex.get(url__startswith=AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))

        async with AsyncPubAnalyzer(api_key="explicit-key") as pa:
            await pa.get_author(AUTHOR_OPEN_ALEX_ID)

    assert route.calls[0].request.url.params["api_key"] == "explicit-key"


@pytest.mark.asyncio
async def test_the_configured_api_key_is_read_on_every_call() -> None:
    """A key saved while a client is open is used from the next call on, as when saved from the app."""
    with http_mock.mock() as openalex:
        route = openalex.get(url__startswith=AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))

        async with AsyncPubAnalyzer() as pa:
            await pa.get_author(AUTHOR_OPEN_ALEX_ID)

            config_path().parent.mkdir(parents=True)
            config_path().write_text('api_key = "saved-later"\n')
            await pa.get_author(AUTHOR_OPEN_ALEX_ID)

    assert [call.request.url.params.get("api_key") for call in route.calls] == [None, "saved-later"]


@pytest.mark.asyncio
async def test_a_broken_configuration_file_raises_config_error() -> None:
    """The configuration problem is reported, before anything is requested."""
    config_path().parent.mkdir(parents=True)
    config_path().write_text("api_key = \n")

    with http_mock.mock():
        async with AsyncPubAnalyzer() as pa:
            with pytest.raises(ConfigError) as caught:
                await pa.get_author(AUTHOR_OPEN_ALEX_ID)

    assert isinstance(caught.value, PubAnalyzerError)


# --- Errors ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ["status_code", "error_type"],
    [
        pytest.param(httpx.codes.UNAUTHORIZED, AuthenticationError, id="401"),
        pytest.param(httpx.codes.FORBIDDEN, AuthenticationError, id="403"),
        pytest.param(httpx.codes.CONFLICT, AuthenticationError, id="409"),
        pytest.param(httpx.codes.NOT_FOUND, NotFoundError, id="404"),
        pytest.param(httpx.codes.TOO_MANY_REQUESTS, RateLimitError, id="429"),
        pytest.param(httpx.codes.INTERNAL_SERVER_ERROR, OpenAlexError, id="500"),
    ],
)
async def test_error_statuses_raise_the_matching_error(
    status_code: int, error_type: type[OpenAlexError], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each kind of failure has its own error, carrying the status and the URL, never the API key."""
    monkeypatch.setenv(API_KEY_ENV_VAR, "secret-key")

    with http_mock.mock() as openalex:
        openalex.get(url__startswith=AUTHOR_URL).mock(return_value=httpx.Response(status_code))

        async with AsyncPubAnalyzer(max_attempts=1) as pa:
            with pytest.raises(error_type) as caught:
                await pa.get_author(AUTHOR_OPEN_ALEX_ID)

    error = caught.value
    assert type(error) is error_type
    assert error.status_code == status_code
    assert error.url.startswith(AUTHOR_URL)
    assert "api_key=REDACTED" in error.url
    assert "secret-key" not in str(error)
    assert isinstance(error.__cause__, httpx.HTTPStatusError)


@pytest.mark.asyncio
async def test_authentication_errors_explain_how_to_pass_a_key() -> None:
    """Developers are told every way to give the client a key."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(httpx.codes.UNAUTHORIZED))

        async with AsyncPubAnalyzer() as pa:
            with pytest.raises(AuthenticationError) as caught:
                await pa.get_author(AUTHOR_OPEN_ALEX_ID)

    message = str(caught.value)
    assert "`api_key`" in message
    assert API_KEY_ENV_VAR in message
    assert str(config_path()) in message


@pytest.mark.asyncio
async def test_unreachable_openalex_raises_network_error() -> None:
    """A connection failure that outlasts the retries is a network error."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).side_effect = [httpx.ConnectError("no route to host")]

        async with AsyncPubAnalyzer(max_attempts=1) as pa:
            with pytest.raises(NetworkError, match="no route to host") as caught:
                await pa.get_author(AUTHOR_OPEN_ALEX_ID)

    assert isinstance(caught.value.__cause__, httpx.ConnectError)


@pytest.mark.asyncio
async def test_report_failures_raise_the_same_errors() -> None:
    """A failure in the middle of a report surfaces as the error explaining it."""
    with http_mock.mock() as openalex:
        openalex.get(url__startswith=WORKS_URL).mock(return_value=httpx.Response(httpx.codes.FORBIDDEN))

        async with AsyncPubAnalyzer() as pa:
            with pytest.raises(AuthenticationError):
                await pa.author_report(Author(**AUTHOR))


# --- Blocking client ------------------------------------------------------------------


def test_blocking_client_makes_reports() -> None:
    """The blocking client returns the report, calling back from its own thread."""
    callback_threads: set[threading.Thread] = set()

    def on_progress(progress: ReportProgress) -> None:
        callback_threads.add(threading.current_thread())

    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))
        mock_empty_works(openalex)

        with PubAnalyzer() as pa:
            report = pa.author_report(AUTHOR_OPEN_ALEX_ID, on_progress=on_progress)

    assert report.author.display_name == AUTHOR["display_name"]
    assert callback_threads
    assert threading.current_thread() not in callback_threads


@pytest.mark.asyncio
async def test_blocking_client_works_inside_a_running_event_loop() -> None:
    """Like in a Jupyter notebook, where an event loop always runs."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(200, json=AUTHOR))
        openalex.get(url__startswith="https://api.openalex.org/autocomplete/authors").mock(
            return_value=httpx.Response(200, json={"results": [AUTHOR_RESULT]})
        )

        with PubAnalyzer() as pa:
            (result,) = pa.search_authors("Molina")
            assert pa.get_author(result).display_name == AUTHOR["display_name"]


def test_blocking_client_mirrors_the_institution_methods() -> None:
    """Institutions are searched, looked up and reported on like authors."""
    with http_mock.mock() as openalex:
        openalex.get(url__startswith="https://api.openalex.org/autocomplete/institutions").mock(
            return_value=httpx.Response(200, json={"results": [INSTITUTION_RESULT]})
        )
        openalex.get(INSTITUTION_URL).mock(return_value=httpx.Response(200, json=INSTITUTION))
        mock_empty_works(openalex)

        with PubAnalyzer() as pa:
            (result,) = pa.search_institutions("Colima")
            institution = pa.get_institution(result)
            report = pa.institution_report(institution)

    assert report.institution.display_name == INSTITUTION["display_name"]


def test_blocking_client_raises_the_same_errors() -> None:
    """Errors cross the thread unchanged."""
    with http_mock.mock() as openalex:
        openalex.get(AUTHOR_URL).mock(return_value=httpx.Response(httpx.codes.NOT_FOUND))

        with PubAnalyzer() as pa, pytest.raises(NotFoundError):
            pa.get_author(AUTHOR_OPEN_ALEX_ID)


def test_blocking_client_refuses_calls_from_its_own_progress_callback() -> None:
    """Waiting on the client's own thread would never end, so it fails instead."""
    with http_mock.mock(assert_all_called=False) as openalex:
        mock_empty_works(openalex)

        with PubAnalyzer() as pa:

            def on_progress(progress: ReportProgress) -> None:
                pa.search_authors("Molina")

            with pytest.raises(RuntimeError, match="its own thread"):
                pa.author_report(Author(**AUTHOR), on_progress=on_progress)


def test_closing_the_blocking_client_stops_its_thread() -> None:
    """Closing stops the thread, closing again does nothing, and calls are refused after."""
    pa = PubAnalyzer()
    thread = pa._thread

    pa.close()
    pa.close()

    assert not thread.is_alive()
    with pytest.raises(RuntimeError, match="closed"):
        pa.search_authors("Molina")


def test_a_forgotten_blocking_client_stops_its_thread() -> None:
    """A client garbage collected without being closed does not leave its thread running."""
    pa = PubAnalyzer()
    thread = pa._thread

    del pa
    gc.collect()
    thread.join(timeout=5)

    assert not thread.is_alive()


# --- Deprecated functions -------------------------------------------------------------


@pytest.mark.asyncio
async def test_deprecated_report_functions_still_work() -> None:
    """Code written against the documented internal functions keeps working, with a warning."""
    with http_mock.mock() as openalex:
        mock_empty_works(openalex)

        with pytest.warns(DeprecationWarning, match=r"AsyncPubAnalyzer\.author_report"):
            pending = make_author_report(author=Author(**AUTHOR))

        report = await pending

    assert report.works == []
