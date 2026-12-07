# User Guide

Pub Analyzer gathers the works of an author or institution from OpenAlex, along with every work that cites them. You can limit a report to a period of time, look into each citation, and save the report to come back to it later. This guide walks you through each screen, so you can follow along in your own terminal.

If you haven't installed the app yet, start with [Getting started](../getting_started.md). Before your first search, you'll need [an OpenAlex API key](#your-api-key). Already have a report saved as JSON? You can [open it offline](load.md).

## How it works

Here's how you make a report and keep it:

1. [**Search**](search.md) for an author or an institution.
2. Open their **profile**, optionally limit the report to a period of time, and press **Make Report**. See [Making a report](reports.md).
3. [**Read the report**](reading.md): citations, works, sources and the [details of each work](works.md).
4. [**Export it**](export.md) as JSON, so you can open it again later. Author reports can also be exported as a PDF, ready to share.

!!! info "About the examples"
    The screens in this guide follow one example: the report of [Paolo Amore](https://openalex.org/A5012515686){target=_blank}, a researcher at Universidad de Colima, covering his works published from `2010-01-01` to `2026-12-31`. Search for him in the app to follow along. Your numbers may differ from the screenshots as OpenAlex updates its data.

## The screen

<figure markdown="span">
  ![Pub Analyzer showing an author report](../assets/img/user/layout.svg)
</figure>

The app has three areas:

- **Sidebar**, on the left. **Search** and **Load report** switch the main area between finding an author or institution and opening a saved report. The **API key** button opens the [API key dialog](#your-api-key). Below it is the version of Pub Analyzer you are running. Include it when you [report a bug](../help.md).
- **Main area**, the page you are working on. Its title tells you where you are: *Search*, *Load report*, or the name of the author or institution you opened.
- **Footer**, at the bottom. It lists the keyboard shortcuts you can use at that moment.

!!! warning "Export before you leave a report"
    Pressing **Search** or **Load report** in the sidebar replaces the page you are on. An open report is closed, and a report being built is cancelled. [Export it](export.md) first if you want to keep it.

## Getting around

Pub Analyzer runs in the terminal, but you can use the mouse as in any other app: click buttons, tabs, checkboxes and links. Colored, underlined text, such as **ORCID** or **DOI**, is a link that opens in your browser.

You can also use the keyboard:

| Key                           | What it does                                                                 |
| ----------------------------- | ---------------------------------------------------------------------------- |
| ++tab++ / ++shift+tab++       | Move to the next or previous button, input or tab.                           |
| ++enter++                     | Press the button you are on.                                                 |
| ++esc++                       | Close a dialog, or leave the input you are typing in.                        |
| ++ctrl+y++                    | In a report, show or hide the [works without citations](reading.md#works-table). |
| ++ctrl+q++                    | Quit Pub Analyzer.                                                           |

When something finishes or goes wrong, a notification appears in the corner of the screen. Click it to dismiss it. If a notification reports an error, see [Troubleshooting](troubleshooting.md).

## Your API key

Pub Analyzer needs an OpenAlex API key to search and build reports. Click **API key** at the bottom of the sidebar to open this dialog:

<figure markdown="span">
  ![The API key dialog](../assets/img/user/api-key.svg)
</figure>

Paste your key and press **Save**. **Show** reveals the key so you can check it. To remove a saved key, empty the field and press **Save**.

If the dialog warns that `PUB_ANALYZER_API_KEY` is set in your environment, that key is the one in use, and the key you save here is ignored until you unset the variable.

To get a key, and to see where it is saved, read [OpenAlex API key](../getting_started.md#openalex-api-key) in Getting started.
