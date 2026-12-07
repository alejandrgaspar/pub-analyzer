# Reading a report

A report opens in four tabs:

| Tab                        | What it shows                                                        |
| -------------------------- | -------------------------------------------------------------------- |
| **Author** / **Institution** | Who the report is about.                                           |
| **Works**                  | Citation, work type and open access summaries, and every work.       |
| **Sources**                | The journals and other sources where the works were published.      |
| **Export**                 | Save either kind of report as JSON, or an author report as PDF. See [Exporting reports](export.md). |

## Author and Institution

The first tab repeats the cards from the [profile page](reports.md#the-profile-page). In an author report, two tables follow:

- **Citation Metrics**: how many works were published, and how many citations they received, in each of the last ten years, starting with the most recent. A citation counts in the year the citing work was published. Unlike on the profile page, these numbers follow your report filters.
- **Institutions**: every institution the author has been affiliated with, with its country, type and the years of the affiliation.

<figure markdown="span">
  ![The Author tab of a report](../assets/img/user/report-author-tab.svg)
</figure>

An institution report shows the works and citations of each year below its cards.

## Works

<figure markdown="span">
  ![The Works tab of a report](../assets/img/user/report-works-tab.svg)
</figure>

Three cards summarize the works in the report:

- **Citation metrics**: the citations counted, split into [type A and type B](#citation-types).
- **Work Type**: how many works of each type there are, such as articles, book chapters or datasets.
- **Open Access**: how many works have each [open access status](#open-access-status).

### Works table

The table lists every work in the report, 50 per page. If there's more than one page, move between them with **First**, **Previous**, **Next** and **Last** below the table.

| Column               | What it shows                                                            |
| -------------------- | ------------------------------------------------------------------------ |
| Number               | Click it to open the [work's details](works.md).                         |
| **Title**            | The title of the work.                                                   |
| **Type**             | Article, book chapter, dataset, and so on.                               |
| **DOI**              | Click it to open the work's DOI in your browser.                         |
| **Publication Date** | When the work was published.                                             |
| **Cited by count**   | The citations counted in the report, which reflect your **Cited date range**. |

To show only the works with citations in the report, click inside the report and press ++ctrl+y++. Press it again to bring the rest back. It only hides rows in the table: the summaries, and anything you export, still include every work.

### Citation types

Pub Analyzer classifies each citation by comparing the authors of the citing and the cited work:

- **Type A**: they have no authors in common.
- **Type B**: they share at least one author. This is a broad definition of self-citation.

For example, if a former co-author cites a paper you wrote together, that's a type B citation, even though you didn't write the new paper. Citations are counted per work: a paper that cites two works in the report adds two citations.

### Open access status

OpenAlex gives each work one of these statuses:

| Status      | Meaning                                                                                       |
| ----------- | --------------------------------------------------------------------------------------------- |
| **Diamond** | Free to read in an open access journal that doesn't charge authors.                            |
| **Gold**    | Free to read in an open access journal.                                                        |
| **Green**   | Free to read in a repository, such as a preprint server or an institutional repository.        |
| **Hybrid**  | Free to read under an open license in a subscription journal.                                  |
| **Bronze**  | Free to read on the publisher's site, without an open license.                                 |
| **Closed**  | No free copy is known.                                                                         |

## Sources

The **Sources** tab lists the journals, repositories, conferences and other sources that host the works in the report, sorted by **Impact factor**, highest first. That's OpenAlex's 2-year mean citedness of the whole source, not just of the works in your report.

<figure markdown="span">
  ![The Sources tab of a report](../assets/img/user/report-sources-tab.svg)
</figure>

| Column                       | What it shows                                                        |
| ---------------------------- | -------------------------------------------------------------------- |
| **Name**                     | Click it to open the source in OpenAlex.                             |
| **Publisher or institution** | The organization behind the source. Click it to open it in OpenAlex. |
| **Type**                     | Journal, repository, conference, book series, and so on.             |
| **ISSN-L**                   | The linking ISSN, which identifies a journal across its print and online editions. |
| **Impact factor**            | The source's 2-year mean citedness, computed by OpenAlex.            |
| **h-index**                  | A value of *h* means the source has published at least *h* works with at least *h* citations each.                                                |
| **Is OA**                    | Whether the source is open access.                                   |
