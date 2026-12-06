"""Clients to search OpenAlex and generate reports from code.

[`AsyncPubAnalyzer`][pub_analyzer.api.AsyncPubAnalyzer] is the client for `asyncio` code,
and [`PubAnalyzer`][pub_analyzer.api.PubAnalyzer] is the same client for blocking code,
including notebooks.

Example:
    ```python
    from datetime import date

    from pub_analyzer import DateRange, PubAnalyzer, render_pdf, save_report

    with PubAnalyzer() as pa:
        report = pa.author_report("A5015201707", published=DateRange(start=date(2020, 1, 1)))

    save_report(report, "report.json")
    render_pdf(report, "report.pdf")
    ```
"""

import asyncio
import datetime
import threading
import weakref
from collections.abc import Coroutine, Sequence
from dataclasses import dataclass
from types import TracebackType
from typing import Any, Self, TypeAlias, TypeVar

import httpx2

from pub_analyzer.internal import identifier
from pub_analyzer.internal.limiter import RateLimiter
from pub_analyzer.internal.openalex import urls
from pub_analyzer.internal.openalex.client import (
    DEFAULT_TIMEOUT,
    MAX_ATTEMPTS,
    MAX_CONCURRENT_REQUESTS,
    REQUEST_RATE_PER_SECOND,
    OpenAlexClient,
    create_client,
)
from pub_analyzer.internal.openalex.errors import openalex_errors
from pub_analyzer.internal.report import builder
from pub_analyzer.internal.report.progress import ProgressCallback, ignore_progress
from pub_analyzer.models.author import Author, AuthorResult, DehydratedAuthor
from pub_analyzer.models.institution import DehydratedInstitution, Institution, InstitutionResult
from pub_analyzer.models.report import AuthorReport, InstitutionReport

AuthorRef: TypeAlias = str | Author | AuthorResult | DehydratedAuthor
"""An author: its OpenAlex ID, like `"A5015201707"` or `"https://openalex.org/A5015201707"`, or any author Model."""

InstitutionRef: TypeAlias = str | Institution | InstitutionResult | DehydratedInstitution
"""An institution: its OpenAlex ID, like `"I916541031"` or `"https://openalex.org/I916541031"`, or any institution Model."""

_T = TypeVar("_T")


@dataclass(frozen=True)
class DateRange:
    """Range of dates, both ends included. Either end may be left open.

    Attributes:
        start: First day of the range, or `None` for no lower bound.
        end: Last day of the range, or `None` for no upper bound.

    Raises:
        ValueError: The range starts after it ends.

    Info:
        A `datetime` is accepted for either end, and only its date is kept.

    Example:
        ```python
        DateRange(start=date(2020, 1, 1), end=date(2024, 12, 31))  # 2020 to 2024
        DateRange(start=date(2020, 1, 1))  # From 2020 on
        ```
    """

    start: datetime.date | None = None
    end: datetime.date | None = None

    def __post_init__(self) -> None:
        """Keep only the date of each end, and check the range is in order."""
        # A datetime is a date too, but the two cannot be compared with each other.
        if isinstance(self.start, datetime.datetime):
            object.__setattr__(self, "start", self.start.date())
        if isinstance(self.end, datetime.datetime):
            object.__setattr__(self, "end", self.end.date())

        if self.start is not None and self.end is not None and self.start > self.end:
            raise ValueError(f"The date range starts on {self.start}, after it ends on {self.end}.")

    @property
    def _from_date(self) -> urls.FromDate | None:
        """Start, as the report builder takes it."""
        return urls.FromDate(self.start) if self.start is not None else None

    @property
    def _to_date(self) -> urls.ToDate | None:
        """End, as the report builder takes it."""
        return urls.ToDate(self.end) if self.end is not None else None


def _author_key(author: AuthorRef) -> str:
    """Get the OpenAlex key of an author given in any form."""
    return identifier.parse_author_key(author) if isinstance(author, str) else identifier.get_author_id(author)


def _institution_key(institution: InstitutionRef) -> str:
    """Get the OpenAlex key of an institution given in any form."""
    if isinstance(institution, str):
        return identifier.parse_institution_key(institution)

    return identifier.get_institution_id(institution)


class AsyncPubAnalyzer:
    """Client searching OpenAlex and generating reports, for `asyncio` code.

    Everything done through one client shares its connections and a single request budget:
    run as many reports at once as you like, and OpenAlex still never sees more than
    `requests_per_second` requests a second, nor more than `max_concurrency` at once.

    Use it as an async context manager, or call [`aclose`][pub_analyzer.api.AsyncPubAnalyzer.aclose]
    when done. A client belongs to the event loop it is first used in.

    Example:
        ```python
        import asyncio

        from pub_analyzer import AsyncPubAnalyzer


        async def main() -> None:
            async with AsyncPubAnalyzer() as pa:
                reports = await asyncio.gather(*(pa.author_report(key) for key in ["A5015201707", "A5088021854"]))


        asyncio.run(main())
        ```
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        requests_per_second: int = REQUEST_RATE_PER_SECOND,
        max_concurrency: int = MAX_CONCURRENT_REQUESTS,
        max_attempts: int = MAX_ATTEMPTS,
        timeout: float = 30.0,
        http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        """Create a client. Nothing is requested until a method is called.

        Args:
            api_key: OpenAlex API key, from https://openalex.org/settings/api. When `None`,
                the key is looked up on every call in the `PUB_ANALYZER_API_KEY` environment
                variable, then in the configuration file the app saves it to, so a key saved
                later is used without creating a new client.
            requests_per_second: Most requests sent to OpenAlex in a second.
            max_concurrency: Most requests in flight at once.
            max_attempts: Times a request is attempted before giving up, when OpenAlex cannot
                be reached or answers with a status worth retrying.
            timeout: Seconds a single request may take.
            http_client: HTTPX2 client to send the requests with, for proxies, custom
                transports or tests. It is left open on close: whoever created it closes it.

        Raises:
            ValueError: A limit is below 1, or the timeout is not positive.
        """
        limits = {"requests_per_second": requests_per_second, "max_concurrency": max_concurrency, "max_attempts": max_attempts}
        for name, value in limits.items():
            if value < 1:
                raise ValueError(f"{name} must be at least 1, not {value}.")
        if timeout <= 0:
            raise ValueError(f"timeout must be positive, not {timeout}.")

        self._api_key = api_key
        self._max_attempts = max_attempts
        self._timeout = httpx2.Timeout(timeout, connect=min(timeout, DEFAULT_TIMEOUT.connect or timeout))
        self._limiter = RateLimiter(rate=requests_per_second, per_second=1.0)
        self._concurrency = asyncio.Semaphore(max_concurrency)

        self._http_client = http_client
        self._owns_http_client = http_client is None
        self._closed = False

    async def __aenter__(self) -> Self:
        """Use the client for the duration of the block."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the client when leaving the block."""
        await self.aclose()

    async def aclose(self) -> None:
        """Close the connections this client opened. Calling it again does nothing."""
        if self._closed:
            return

        self._closed = True
        if self._owns_http_client and self._http_client is not None:
            await self._http_client.aclose()

    def _client(self) -> OpenAlexClient:
        """Get a client for one call, sharing the connections and request budget of all others.

        Raises:
            RuntimeError: This client is closed.
            ConfigError: No API key was given and the configuration file cannot be used.
        """
        if self._closed:
            raise RuntimeError("This client is closed.")

        # Created on first use, rather than with the client, so a client that is never used
        # costs nothing.
        if self._http_client is None:
            self._http_client = create_client(timeout=self._timeout)

        return OpenAlexClient(
            client=self._http_client,
            limiter=self._limiter,
            max_attempts=self._max_attempts,
            api_key=self._api_key,
            concurrency=self._concurrency,
        )

    async def search_authors(self, query: str) -> list[AuthorResult]:
        """Search authors by name.

        Args:
            query: Text to look for, like part of a name.

        Returns:
            Matching authors, best match first. Each result's `hint` names the author's institution.

        Raises:
            PubAnalyzerError: The search failed. See [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and the errors below it.
        """
        if not query.strip():
            return []

        client = self._client()
        with openalex_errors():
            return await client.search_authors(urls.build_author_search_url(query))

    async def search_institutions(self, query: str) -> list[InstitutionResult]:
        """Search institutions by name.

        Args:
            query: Text to look for, like part of a name.

        Returns:
            Matching institutions, best match first.

        Raises:
            PubAnalyzerError: The search failed. See [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and the errors below it.
        """
        if not query.strip():
            return []

        client = self._client()
        with openalex_errors():
            return await client.search_institutions(urls.build_institution_search_url(query))

    async def get_author(self, author: AuthorRef) -> Author:
        """Get every detail OpenAlex has on an author.

        Args:
            author: OpenAlex ID of the author, or an author Model, like a search result.

        Returns:
            The author.

        Raises:
            ValueError: The ID is not an author ID.
            NotFoundError: OpenAlex has no such author.
            PubAnalyzerError: The request failed. See [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and the errors below it.
        """
        key = _author_key(author)
        client = self._client()
        with openalex_errors():
            return await client.get_author(urls.build_author_url(key))

    async def get_institution(self, institution: InstitutionRef) -> Institution:
        """Get every detail OpenAlex has on an institution.

        Args:
            institution: OpenAlex ID of the institution, or an institution Model, like a search result.

        Returns:
            The institution.

        Raises:
            ValueError: The ID is not an institution ID.
            NotFoundError: OpenAlex has no such institution.
            PubAnalyzerError: The request failed. See [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and the errors below it.
        """
        key = _institution_key(institution)
        client = self._client()
        with openalex_errors():
            return await client.get_institution(urls.build_institution_url(key))

    async def author_report(
        self,
        author: AuthorRef,
        *,
        extra_profiles: Sequence[AuthorRef] = (),
        published: DateRange | None = None,
        cited: DateRange | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> AuthorReport:
        """Make the scientific production report of an author.

        Args:
            author: Author to report on: its OpenAlex ID, or an author Model. Anything but a
                whole `Author` is first looked up in OpenAlex.
            extra_profiles: Other profiles of the same person, whose works are added to the
                report. OpenAlex sometimes splits one person into several authors.
            published: Only include works published in this range.
            cited: Only count citations from works published in this range.
            on_progress: Called as the report advances, with a
                [`ReportProgress`][pub_analyzer.internal.report.progress.ReportProgress].
                It runs on the event loop, so it must not block.

        Returns:
            The report. Its author carries the yearly counts seen while building it, which
            follow the date ranges given.

        Raises:
            ValueError: An ID is not an author ID.
            NotFoundError: OpenAlex has no such author.
            PubAnalyzerError: A request failed. See [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and the errors below it.
        """
        key = _author_key(author)
        extra_keys = [_author_key(profile) for profile in extra_profiles]
        client = self._client()

        with openalex_errors():
            if not isinstance(author, Author):
                author = await client.get_author(urls.build_author_url(key))

            return await builder.make_author_report(
                author=author,
                extra_profiles=extra_keys,
                pub_from_date=published._from_date if published else None,
                pub_to_date=published._to_date if published else None,
                cited_from_date=cited._from_date if cited else None,
                cited_to_date=cited._to_date if cited else None,
                on_progress=on_progress or ignore_progress,
                client=client,
            )

    async def institution_report(
        self,
        institution: InstitutionRef,
        *,
        extra_profiles: Sequence[InstitutionRef] = (),
        published: DateRange | None = None,
        cited: DateRange | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> InstitutionReport:
        """Make the scientific production report of an institution.

        Args:
            institution: Institution to report on: its OpenAlex ID, or an institution Model.
                Anything but a whole `Institution` is first looked up in OpenAlex.
            extra_profiles: Other profiles of the same institution, whose works are added to
                the report.
            published: Only include works published in this range.
            cited: Only count citations from works published in this range.
            on_progress: Called as the report advances, with a
                [`ReportProgress`][pub_analyzer.internal.report.progress.ReportProgress].
                It runs on the event loop, so it must not block.

        Returns:
            The report. Its institution carries the yearly counts seen while building it,
            which follow the date ranges given.

        Raises:
            ValueError: An ID is not an institution ID.
            NotFoundError: OpenAlex has no such institution.
            PubAnalyzerError: A request failed. See [`PubAnalyzerError`][pub_analyzer.errors.PubAnalyzerError] and the errors below it.

        Warning:
            Institutions can have hundreds of thousands of works. Their reports take a long
            time, a lot of memory, and many API credits.
        """
        key = _institution_key(institution)
        extra_keys = [_institution_key(profile) for profile in extra_profiles]
        client = self._client()

        with openalex_errors():
            if not isinstance(institution, Institution):
                institution = await client.get_institution(urls.build_institution_url(key))

            return await builder.make_institution_report(
                institution=institution,
                extra_profiles=extra_keys,
                pub_from_date=published._from_date if published else None,
                pub_to_date=published._to_date if published else None,
                cited_from_date=cited._from_date if cited else None,
                cited_to_date=cited._to_date if cited else None,
                on_progress=on_progress or ignore_progress,
                client=client,
            )


def _run_loop(loop: asyncio.AbstractEventLoop) -> None:
    """Run an event loop in the current thread until it is stopped, then close it."""
    asyncio.set_event_loop(loop)
    try:
        loop.run_forever()
    finally:
        loop.close()


def _stop_loop(loop: asyncio.AbstractEventLoop) -> None:
    """Stop an event loop running in another thread, unless it is closed already."""
    try:
        loop.call_soon_threadsafe(loop.stop)
    except RuntimeError:
        pass  # Closed in the meantime: there is nothing left to stop.


class PubAnalyzer:
    """Client searching OpenAlex and generating reports, for blocking code.

    It works like [`AsyncPubAnalyzer`][pub_analyzer.api.AsyncPubAnalyzer], whose methods it
    mirrors, but each call blocks until it is done. It runs them on an event loop of its own,
    in a background thread, so it also works where an event loop is already running, like a
    Jupyter notebook.

    Use it as a context manager, or call [`close`][pub_analyzer.api.PubAnalyzer.close] when done.

    Info:
        Progress callbacks are called from the background thread. Pressing Ctrl-C while a call
        blocks cancels it.

    Example:
        ```python
        from pub_analyzer import PubAnalyzer

        with PubAnalyzer() as pa:
            author = pa.search_authors("Alejandro Gaspar")[0]
            report = pa.author_report(author)
        ```
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        requests_per_second: int = REQUEST_RATE_PER_SECOND,
        max_concurrency: int = MAX_CONCURRENT_REQUESTS,
        max_attempts: int = MAX_ATTEMPTS,
        timeout: float = 30.0,
        http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        """Create a client. Nothing is requested until a method is called.

        Args:
            api_key: OpenAlex API key, from https://openalex.org/settings/api. When `None`,
                the key is looked up on every call in the `PUB_ANALYZER_API_KEY` environment
                variable, then in the configuration file the app saves it to.
            requests_per_second: Most requests sent to OpenAlex in a second.
            max_concurrency: Most requests in flight at once.
            max_attempts: Times a request is attempted before giving up, when OpenAlex cannot
                be reached or answers with a status worth retrying.
            timeout: Seconds a single request may take.
            http_client: HTTPX2 client to send the requests with, for proxies, custom
                transports or tests. It is left open on close: whoever created it closes it.

        Raises:
            ValueError: A limit is below 1, or the timeout is not positive.
        """
        self._client = AsyncPubAnalyzer(
            api_key,
            requests_per_second=requests_per_second,
            max_concurrency=max_concurrency,
            max_attempts=max_attempts,
            timeout=timeout,
            http_client=http_client,
        )
        self._closed = False

        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=_run_loop, args=(self._loop,), name="pub-analyzer", daemon=True)
        self._thread.start()

        # Stops the thread of a client that is garbage collected without being closed.
        self._finalizer = weakref.finalize(self, _stop_loop, self._loop)

    def __enter__(self) -> Self:
        """Use the client for the duration of the block."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Close the client when leaving the block."""
        self.close()

    def _call(self, coroutine: Coroutine[Any, Any, _T]) -> _T:
        """Run a coroutine on the client's loop and wait for its result.

        Raises:
            RuntimeError: The client is closed, or the call comes from the client's own thread,
                like from a progress callback, where waiting would never end.
        """
        if self._closed or threading.current_thread() is self._thread:
            coroutine.close()
            reason = "is closed" if self._closed else "cannot be called from its own thread, like from a progress callback"
            raise RuntimeError(f"This client {reason}.")

        future = asyncio.run_coroutine_threadsafe(coroutine, self._loop)
        try:
            return future.result()
        except BaseException:
            # Interrupted while waiting, as by Ctrl-C: stop the call rather than leave it running.
            future.cancel()
            raise

    async def _shutdown(self) -> None:
        """Cancel whatever still runs on the loop, then close the connections."""
        current = asyncio.current_task()
        pending = [task for task in asyncio.all_tasks() if task is not current]
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)

        await self._client.aclose()
        await self._loop.shutdown_asyncgens()

    def close(self) -> None:
        """Close the connections and stop the background thread. Calling it again does nothing."""
        if self._closed:
            return

        self._closed = True
        try:
            asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop).result()
        finally:
            self._finalizer.detach()
            # The thread closes the loop once it stops.
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join()

    def search_authors(self, query: str) -> list[AuthorResult]:
        """Search authors by name. See [`AsyncPubAnalyzer.search_authors`][pub_analyzer.api.AsyncPubAnalyzer.search_authors]."""
        return self._call(self._client.search_authors(query))

    def search_institutions(self, query: str) -> list[InstitutionResult]:
        """Search institutions by name. See [`AsyncPubAnalyzer.search_institutions`][pub_analyzer.api.AsyncPubAnalyzer.search_institutions]."""  # noqa: E501
        return self._call(self._client.search_institutions(query))

    def get_author(self, author: AuthorRef) -> Author:
        """Get every detail OpenAlex has on an author. See [`AsyncPubAnalyzer.get_author`][pub_analyzer.api.AsyncPubAnalyzer.get_author]."""
        return self._call(self._client.get_author(author))

    def get_institution(self, institution: InstitutionRef) -> Institution:
        """Get every detail OpenAlex has on an institution. See [`AsyncPubAnalyzer.get_institution`][pub_analyzer.api.AsyncPubAnalyzer.get_institution]."""  # noqa: E501
        return self._call(self._client.get_institution(institution))

    def author_report(
        self,
        author: AuthorRef,
        *,
        extra_profiles: Sequence[AuthorRef] = (),
        published: DateRange | None = None,
        cited: DateRange | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> AuthorReport:
        """Make the scientific production report of an author.

        See [`AsyncPubAnalyzer.author_report`][pub_analyzer.api.AsyncPubAnalyzer.author_report].
        The progress callback is called from the client's background thread.
        """
        return self._call(
            self._client.author_report(author, extra_profiles=extra_profiles, published=published, cited=cited, on_progress=on_progress)
        )

    def institution_report(
        self,
        institution: InstitutionRef,
        *,
        extra_profiles: Sequence[InstitutionRef] = (),
        published: DateRange | None = None,
        cited: DateRange | None = None,
        on_progress: ProgressCallback | None = None,
    ) -> InstitutionReport:
        """Make the scientific production report of an institution.

        See [`AsyncPubAnalyzer.institution_report`][pub_analyzer.api.AsyncPubAnalyzer.institution_report].
        The progress callback is called from the client's background thread.
        """
        return self._call(
            self._client.institution_report(
                institution, extra_profiles=extra_profiles, published=published, cited=cited, on_progress=on_progress
            )
        )
