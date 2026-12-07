# Work details

In the [works table](reading.md#works-table), click a work's number to open its details. Press ++esc++ to close them.

<figure markdown="span">
  ![The details of a work](../assets/img/user/work-details.svg)
</figure>

The title of the work is at the top, followed by three cards:

- **Authorships**: every author, in order, with their position: *first*, *middle* or *last*. In an author report, the report's author is highlighted. Click a name to open their ORCID or OpenAlex profile.
- **Open Access**: the work's [open access status](reading.md#open-access-status) and, if there is one, the link to its free copy.
- **Citation**: the citations counted in the report, split into [type A and type B](reading.md#citation-types).

Below the cards, tabs show the rest of the details. A tab that has nothing to show says so.

## Abstract

The work's abstract. The tab only appears when OpenAlex has one.

If you spot a mistake, press **Edit** to fix it. Then press **Save** to keep the change in the open report, or **Cancel** to drop it.

<figure markdown="span">
  ![Editing an abstract](../assets/img/user/work-abstract-editor.svg)
</figure>

!!! warning "Export to keep your changes"
    Your changes live in the open report only. [Export it as JSON](export.md) to keep them. They don't change the abstract in OpenAlex.

## Cited By Works

Every work that cites this one, within your **Cited date range** if you set one.

| Column               | What it shows                                                     |
| -------------------- | ----------------------------------------------------------------- |
| **Title**            | Click an underlined title to open the citing work's PDF.          |
| **Type**             | Article, book chapter, dataset, and so on.                        |
| **DOI**              | Click it to open the citing work's DOI.                           |
| **Cite Type**        | [Type A or type B](reading.md#citation-types).                    |
| **Publication Date** | When the citing work was published.                               |
| **Cited by count**   | How many times the citing work itself has been cited, according to OpenAlex. |

## Awards

The grants and funding awards that supported the work, with the funder, the award ID and its DOI.

## Locations

Every place where the work can be found, such as the journal that published it and the repositories that host copies. For each one, the table shows its publisher, type, ISSN-L, whether it's open access, its license and the version it hosts: *submitted*, *accepted* or *published*.

## Topics

The research topics OpenAlex assigns to the work, with a score of how strongly the work fits each one. Each topic belongs to a subfield, a field and a domain. Click any of them to open it in OpenAlex.

## Download

When OpenAlex has a PDF at the work's best open access location, this tab lets you download it.

<figure markdown="span">
  ![Downloading a work](../assets/img/user/work-download.svg)
</figure>

1. Under **File name**, edit the file name if you like, and choose which location to download from in the selector next to it.
2. Click the box below **Export Directory** and choose the directory to save the file in. See [Choosing a directory](export.md#choosing-a-directory).
3. Press **Download**.

Like **Export Report**, **Download** is disabled until the download ends. If a location fails, choose another one and press **Download** again.

Some sites refuse downloads from apps. When that happens, the notification includes a link to open the PDF in your browser instead. If the file can't be saved, an **Error saving the PDF!** notification explains why. See [Troubleshooting](troubleshooting.md#error-saving-the-pdf).
