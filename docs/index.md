# Pub Analyzer

<figure>
    <img src="/assets/img/logo.png" alt="PubAnalyzer" width="275">
</figure>

<p align="center">
    <a href="https://github.com/alejandrgaspar/pub-analyzer/actions/workflows/python-test.yml" target="_blank">
        <img src="https://github.com/alejandrgaspar/pub-analyzer/actions/workflows/python-test.yml/badge.svg?branch=main" alt="Test status">
    </a>
    <a href="https://pypi.org/project/pub-analyzer/" target="_blank">
        <img src="https://img.shields.io/pypi/v/pub-analyzer?color=%230f80c1" alt="PyPI - Version">
    </a>
    <a href="https://pypi.org/project/pub-analyzer/" target="_blank">
        <img src="https://img.shields.io/pypi/pyversions/pub-analyzer?color=%230f80c1" alt="PyPI - Python Version">
    </a>
    <a href="https://github.com/alejandrgaspar/pub-analyzer/blob/main/LICENSE" target="_blank">
        <img src="https://img.shields.io/github/license/alejandrgaspar/pub-analyzer?color=%2331c553" alt="License MIT">
    </a>
</p>

<p align="center">
    Pub-Analyzer &mdash;<a href="https://github.com/alejandrgaspar/pub-analyzer" target="_blank"><em>Publication Analyzer</em></a>&mdash; is a Text User Interface &mdash;<em>TUI</em>&mdash; written in Python, which automates the generation of scientific production reports using <a href="https://openalex.org/" target="_blank"><em>OpenAlex</em></a>.
</p>

---

## What is Pub Analyzer for?

Pub Analyzer collects and organizes a researcher's publications, citations, collaborations and related metrics into clear, detailed reports. It automates data collection and processing to help researchers understand and document the impact of their work.

All our information comes from OpenAlex, an open and complete catalog of the world's scholarly papers, researchers, journals, and institutions &mdash; along with all the ways they're connected to one another[^1]. This is the key piece to **make all this possible**.

View reports in the app, [export author reports as PDF](./dev/files.md#pdf) to support applications and evaluations, or [export reports as JSON](./dev/files.md#using-the-data-elsewhere) for further analysis with your own tools.

## Why use Pub Analyzer?

Researchers often need publication reports when applying for promotions or research funding. Pub Analyzer automates the time-consuming work of collecting publications and counting citations, so you can spend more time on your research.

!!! tip "Automation"
    We know that your time is important, which is why one of our main goals is to reduce as much as possible the time you spend making reports for bureaucratic reasons. We've got you covered. :winking_face:

## Benefits for Researchers

- **Citation analysis** &mdash; Track citations to your publications to understand their influence within academia.
- **Citation types** &mdash; Classify citations as type A or type B for reports that require this distinction. [Learn more](./dev/reports.md#citation-types).
- **Open access** &mdash; Review publication licenses and open access status to understand how your research is shared and accessed.
- **Summaries and trends** &mdash; Explore publications and citations by year to identify growth patterns and areas of impact.
- **Collaborations** &mdash; See who you have worked with and explore your collaboration network.

## Benefits for Institutions

- **Institution reports** &mdash; Get an overview of research activity through detailed reports on affiliated researchers' publications.
- **Collaboration analysis** &mdash; Identify collaboration patterns across researchers and institutions to help plan future partnerships.
- **Impact assessment** &mdash; Assess the reach of your institution's research to support evaluations and funding applications.
- **Visibility** &mdash; Document and share your institution's research output and contributions to its field.
- **Decision support** &mdash; Use publication and citation data to inform research priorities and institutional collaborations.

## Ready to start?

Follow [Getting started](./getting_started.md) to install Pub Analyzer and launch the app.


[^1]: [https://openalex.org/about](https://openalex.org/about){target=_blank}.
