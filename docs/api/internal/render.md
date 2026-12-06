# Render

!!! Info "Use `render_pdf`"
    To generate a PDF from your code, import [`render_pdf`][pub_analyzer.files.render_pdf] from `pub_analyzer`. It returns PDF bytes and can optionally save them to a file. See [Saving, loading and rendering](../../dev/files.md#pdf).

    The internal function documented below may change in any release.

Pub Analyzer uses [Typst](https://typst.app/){target=_blank}, a markup-based typesetting system, to create PDF summaries of author reports.

!!! Warning
    Institution reports are not yet supported. Their volume of data makes a useful PDF summary difficult to design; ideas and suggestions are welcome.

::: pub_analyzer.internal.render
    options:
        show_source: false
