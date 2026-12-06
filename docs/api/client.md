# Clients

Use these clients to search OpenAlex and generate reports. [`PubAnalyzer`][pub_analyzer.api.PubAnalyzer] provides blocking methods for scripts and notebooks; [`AsyncPubAnalyzer`][pub_analyzer.api.AsyncPubAnalyzer] provides asynchronous methods for `asyncio` code. Import either from `pub_analyzer`.

For a walkthrough, see the [Dev Guide](../dev/index.md).

::: pub_analyzer.api
    options:
        show_source: false
        members_order: source
        merge_init_into_class: true
        filters: ["!^_"]

## Progress

The following types describe the progress updates passed to `on_progress` callbacks. They can also be imported from `pub_analyzer`.

::: pub_analyzer.internal.report.progress
    options:
        show_source: false
        members_order: source
        filters: ["!^_"]
        members:
            - ReportStage
            - ReportProgress
            - ProgressCallback
