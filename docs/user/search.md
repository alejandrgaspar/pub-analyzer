# Finding authors and institutions

The **Search** page opens when you launch the app. Start here to find the author or institution you want a report of.

## Searching

First choose **Author** or **Institution** next to the search bar, then type a name. Results appear as you type. Switching between **Author** and **Institution** clears the search bar, so you can start over.

<figure markdown="span">
  ![Searching for an author](../assets/img/user/search-authors.svg)
</figure>

## Reading the results

Each result shows:

- **Name**: click it to open the [profile](reports.md#the-profile-page).
- **Cited by count**: how many times their works have been cited, according to OpenAlex.
- **Works count**: how many works OpenAlex attributes to them.
- **A link** to check that you have the right one:
    - For authors, their **ORCID** profile, or their **OpenAlexID** when OpenAlex doesn't know their ORCID.
    - For institutions, their **External ID**, usually their [ROR](https://ror.org){target=_blank} record.
- **A hint** below, in gray: an institution the author is associated with, or where the institution is located.

<figure markdown="span">
  ![Searching for an institution](../assets/img/user/search-institutions.svg)
</figure>

## Choosing the right person

Many researchers share a name. To tell them apart:

- Read the **hint**, which usually names their institution.
- Compare the **Works count**: a profile with a handful of works may be a different person, or a fragment of the same one.
- Open the **ORCID** link to compare the profile with what you know about them.

!!! info "One person, several profiles"
    OpenAlex sometimes splits one person's works across several author profiles. Pub Analyzer builds a report from one profile at a time. To combine several profiles into a single report, use the Python library's [`extra_profiles`](../dev/reports.md#several-profiles-of-one-person).

If a search fails, a **Search failed!** notification explains why. See [Troubleshooting](troubleshooting.md).
