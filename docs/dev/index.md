# Dev Guide

Pub Analyzer is also a Python library. Use it to generate reports from scripts, scheduled jobs or Jupyter notebooks, process a whole department's publications, or bring report data into your own analysis. :snake:

This guide introduces the library with practical examples. For detailed descriptions of its classes and functions, see the [API reference](../api/client.md).

## Installation

The library and app are included in the same package. Install it in your environment or add it to your project with your preferred tool:

=== "pip"

    ```
    python -m pip install pub-analyzer
    ```

=== "uv"

    ```
    uv add pub-analyzer
    ```

    Run your scripts in the project's environment with `uv run python script.py`.

=== "Poetry"

    ```
    poetry add pub-analyzer
    ```

    Run your scripts in the project's environment with `poetry run python script.py`.

Importing the library does not load the terminal interface, keeping imports fast in scripts and notebooks.

## OpenAlex API key

Pub Analyzer builds reports using the [OpenAlex](https://openalex.org){target=_blank} API. Get a free API key at [openalex.org/settings/api](https://openalex.org/settings/api){target=_blank}.

The library uses the first available key from these sources, in order:

1. The client's `api_key` argument: `PubAnalyzer(api_key="your-key")`.
2. The `PUB_ANALYZER_API_KEY` environment variable.
3. The app's configuration file. See its [location and format](../getting_started.md#openalex-api-key).

If you've already configured a key in the app, the library can use it without additional setup. When you omit `api_key`, the library checks for a key on every call. A key saved while the client is open takes effect on the next call.

!!! Danger "Keep your key out of your code"
    Store your key in the environment variable or configuration file, especially if you share your scripts or notebooks. Pub Analyzer excludes the key from its error messages.

## Your first report

To generate an author report, pass the author's OpenAlex ID to the client. You can find the ID in their OpenAlex URL, such as `https://openalex.org/A5012515686`, or [search for the author](reports.md#finding-authors-and-institutions).

=== "Blocking"

    ```python
    from pub_analyzer import PubAnalyzer, save_report

    with PubAnalyzer() as pa:
        report = pa.author_report("A5012515686")

    print(report.author.display_name)
    save_report(report, "report.json")
    ```

=== "asyncio"

    ```python
    import asyncio

    from pub_analyzer import AsyncPubAnalyzer, save_report


    async def main() -> None:
        async with AsyncPubAnalyzer() as pa:
            report = await pa.author_report("A5012515686")

        print(report.author.display_name)
        save_report(report, "report.json")


    asyncio.run(main())
    ```

The saved JSON file uses the app's export format. Open it in the app with **Load report**.

## PubAnalyzer or AsyncPubAnalyzer?

Both clients provide the same methods, arguments and results.

| Client                                               | Use it                                                                                        |
| ---------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| [`PubAnalyzer`][pub_analyzer.api.PubAnalyzer]           | In scripts and notebooks. Each call blocks until it finishes.                                   |
| [`AsyncPubAnalyzer`][pub_analyzer.api.AsyncPubAnalyzer] | In code that already uses `asyncio`, or to [make many reports at once](reports.md#many-reports-at-once). |

Use a context manager as shown above to close the client automatically. Otherwise, call `close()` or `await aclose()` when you're done to release its connections to OpenAlex.

### Jupyter notebooks

Both clients work in notebooks that use the IPython kernel (`ipykernel`), the default for Python in JupyterLab, VS Code and Google Colab.

`PubAnalyzer` works just as it does in a script. It runs its own event loop in a background thread, so you can use the blocking examples unchanged.

With `AsyncPubAnalyzer`, use `await` directly in a cell. The notebook kernel already runs an `asyncio` event loop, so calling `asyncio.run()` raises `RuntimeError: asyncio.run() cannot be called from a running event loop`.

To adapt this guide's asyncio examples, remove the `async def main()` wrapper and the `asyncio.run(main())` call, then move the function's body to the top level of the cell:

```python
from pub_analyzer import AsyncPubAnalyzer

pa = AsyncPubAnalyzer()
report = await pa.author_report("A5012515686")
```

The kernel keeps the same event loop running between cells, so you can reuse `pa` in later cells during the same session. When you're finished, close it in another cell:

```python
await pa.aclose()
```

## What is public

The public API consists of everything you can import from `pub_analyzer`, along with the models in `pub_analyzer.models`.

Other modules, including `pub_analyzer.internal`, contain implementation details that may change in any release. If you've used `make_author_report` from `pub_analyzer.internal.report`, see the [client migration guide](../api/internal/report.md).

## Next steps

- [Making reports](reports.md): search for authors and institutions, filter by date, track progress and generate reports concurrently.
- [Saving, loading and rendering](files.md): work with JSON and PDF files, and use report data in other tools.
- [Handling errors](errors.md): understand failures and choose how to handle them.
