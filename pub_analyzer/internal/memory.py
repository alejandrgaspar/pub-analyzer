"""Helpers to keep memory work cheap while handling big reports."""

import gc
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def paused_gc() -> Iterator[None]:
    """Pause the garbage collector while creating many objects at once, like when loading a report.

    The collector runs after every few thousand new objects, and its runs regularly go over all
    the objects alive, so loading the millions of objects of a big report spent most of its time
    in them.

    Info:
        Objects not in reference cycles are freed without the collector, so pausing it only
        delays freeing cycles until it resumes. It stays off if it was off already.
    """
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if was_enabled:
            gc.enable()
