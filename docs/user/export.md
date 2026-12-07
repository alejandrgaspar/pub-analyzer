# Exporting reports

A report lives in the app only while it's open. Export it from the **Export** tab to keep it, share it or use it elsewhere.

<figure markdown="span">
  ![The Export tab of a report](../assets/img/user/export-pane.svg)
</figure>

## JSON or PDF?

| Format   | Use it to                                                                                              |
| -------- | ------------------------------------------------------------------------------------------------------ |
| **JSON** | Keep the complete report. [Load it](load.md) in the app later, or analyze it with your own tools or the [Python library](../dev/files.md#using-the-data-elsewhere). |
| **PDF**  | Share a document ready to read, print or attach to an application or evaluation.                      |

Export the JSON too, even if you only need the PDF. You can [load it](load.md) later, even offline, to look at the data again, fix an abstract or make a new PDF, without building the report again.

!!! warning "PDF is for author reports only"
    Institution reports can only be exported as JSON. Their selector is locked on **JSON**.

## Exporting

1. Choose **JSON** or **PDF** first: changing the format puts the suggested name back in **File name**, with the right extension. Then change the name if you like, keeping the extension.
2. Click the box below **Export Directory** and choose where to save the file. See [Choosing a directory](#choosing-a-directory).
3. Press **Export Report**. If a file with that name is already there, it's replaced, so check the name and directory first.

A notification shows where the file was saved.

While the report is being exported, **Export Report** is disabled. Once the export ends, you can use it again. To get both files, export the JSON, then choose **PDF** and press **Export Report** again. There's no need to choose the directory again.

If the file can't be saved, an **Error exporting report!** notification explains why, and the report stays open so you can try again. See [Troubleshooting](troubleshooting.md#error-exporting-report).

## Choosing a directory

Clicking the box below **Export Directory** opens a list of the folders in your home directory. Hidden folders, whose names start with a dot, aren't listed.

<figure markdown="span">
  ![Choosing the export directory](../assets/img/user/export-directory-picker.svg)
</figure>

Click a folder, or select it with the arrow keys and ++enter++, to open it. The folder you're on is the one you choose: press **Done** to use it, and its path appears under **Export Directory**. Press ++esc++ to close the list without changing anything.

## What's in the PDF

The PDF has the same structure as the report in the app:

1. **Author**: last institution, identifiers, citation metrics, and the works and citations of recent years, as a table and a chart.
2. **Works**: charts of the citation types, work types and open access statuses, and the table of works. Then a page for each work, with its abstract, authors, open access status, citations, the works that cite it and where it was published.
3. **Sources**: the sources where the works were published.
4. **Bibliography**: how to cite OpenAlex, the source of the data.

Here's what its pages look like:

=== "Author"

    ![First page of the Author section](../assets/img/user/pdf-author.svg){ .pdf-page loading=lazy }

=== "Works"

    ![First page of the Works section](../assets/img/user/pdf-works.svg){ .pdf-page loading=lazy }

=== "A work"

    ![The page of a work](../assets/img/user/pdf-work.svg){ .pdf-page loading=lazy }

=== "Sources"

    ![First page of the Sources section](../assets/img/user/pdf-sources.svg){ .pdf-page loading=lazy }

The PDF is linked like the app: the list of works takes you to each work, each work takes you to the sources it was published in, and DOIs and author names open in your browser.

!!! info "The first PDF needs an internet connection"
    PDFs are typeset with [Typst](https://typst.app/){target=_blank}, which downloads a few packages the first time it builds one. After that, PDFs are built offline. If you're offline the first time, the export fails with an **Error exporting report!** notification. Connect and press **Export Report** again.
