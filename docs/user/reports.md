# Making a report

Click a search result to open its profile. Before you build a report, check its identifiers and institution to make sure it's the one you're looking for.

## The profile page

<figure markdown="span">
  ![An author's profile](../assets/img/user/author-profile.svg)
</figure>

An author's profile shows three cards:

- **Last Institution**: the institution the author was most recently affiliated with, with its country and type. Click its name to open its ROR record.
- **Identifiers**: links to the author's pages on other services, such as OpenAlex, ORCID and Scopus.
- **Citation metrics**:
    - **2-year mean**: the average number of citations received in a year by the works published in the two years before. It's the same idea as a journal's impact factor.
    - **h-index**: the largest number *h* such that *h* of the author's works have at least *h* citations each.
    - **i10 index**: the number of works with at least 10 citations.

Below the cards, **Work Info** shows the total citations and works, and the **Counts by Year** table shows the works published and citations received in each of the last ten years.

### Institution profiles

An institution's profile follows the same layout, with two differences:

- **Works by roles** replaces **Last Institution**. OpenAlex records an organization in each role it plays, such as institution, funder or publisher, and this card shows how many works it has in each. Click a role to open it in OpenAlex.
- **Identifiers** also links to the institution's homepage.

<figure markdown="span">
  ![An institution's profile](../assets/img/user/institution-profile.svg)
</figure>

!!! note "Profile numbers and report numbers"
    The profile shows OpenAlex's totals for all years. A report repeats the profile cards with those same metrics, but its yearly counts and the summaries in the **Works** tab follow your [report filters](#report-filters), so their numbers can differ.

## Report filters

With both filters off, a report includes every work OpenAlex attributes to the profile, and every work that cites them. Expand **Report filters** to limit either one, or both, to a period of time:

- **Publication date range** keeps only the works published in that period.
- **Cited date range** counts only the citations made in that period, going by when the *citing* work was published. Every work stays in the report, even one with no citations in that period.

<figure markdown="span">
  ![Report filters](../assets/img/user/report-filters.svg)
</figure>

Check a filter to turn it on, then type both dates as `yyyy-mm-dd`. Both dates are included in the range. A date in the wrong format gets an orange border, and **Make Report** stays disabled until both dates of every filter you turned on are valid and the range doesn't end before it starts.

!!! example "How often were my 2024 works cited in 2025?"
    Turn on **Publication date range** from `2024-01-01` to `2024-12-31`, and **Cited date range** from `2025-01-01` to `2025-12-31`. Want the 2025 citations of all your works, whatever year they were published? Leave **Publication date range** off.

## Building the report

Press **Make Report**. If the profile has no works, there's nothing to report, so the button is disabled. Pub Analyzer retrieves the works, then the works that cite each of them, and finally the sources that host them. The progress bar shows which stage it's in and how far along it is. In the screenshot, it's retrieving the citations of each work.

<figure markdown="span">
  ![A report being built](../assets/img/user/report-progress.svg)
</figure>

When the report is ready, a **Report created!** notification shows how long it took, and the report opens. See [Reading a report](reading.md).

A report makes at least one request to OpenAlex for every work with citations, so big reports can take several minutes. Stay on the page until the report opens: pressing **Search** or **Load report** cancels it.

!!! warning "Institutions are big"
    An institution can have hundreds of thousands of works. Its report can take a long time and use up your daily OpenAlex credits. Start with a short **Publication date range**, such as a single year.

If the report can't be built, an **Error making report!** notification explains why. See [Troubleshooting](troubleshooting.md).
