# Pub Analyzer

<p align="center">
    <img src="https://raw.githubusercontent.com/alejandrgaspar/pub-analyzer/main/docs/assets/img/logo.png" alt="PubAnalyzer splash image" width="275">
</p>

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

All our information comes from OpenAlex, an open and complete catalog of the world's scholarly papers, researchers, journals, and institutions &mdash; along with all the ways they're connected to one another. This is the key piece to **make all this possible**.

Pub Analyzer generates reports that you can view directly within the app, **export as PDF** files to submit as evidence, or **export as JSON** for analysis with the tools you use every day.

## Why use Pub Analyzer?

Researchers often need publication reports when applying for promotions or research funding. Pub Analyzer automates the time-consuming work of collecting publications and counting citations, so you can spend more time on your research.

## Requirements

Pub Analyzer requires **Python 3.11 or later** and can run on Linux, macOS, and Windows.

## Installation

Install Pub Analyzer from PyPI:

```
pip install pub-analyzer
```

## Usage

Open the app with the following command:

```
pub-analyzer
```

### From Python

You can also use Pub Analyzer as a Python library to generate reports from scripts, scheduled jobs or notebooks:

```python
from pub_analyzer import PubAnalyzer, render_pdf, save_report

with PubAnalyzer() as pa:
    report = pa.author_report("A5015201707")

save_report(report, "report.json")
render_pdf(report, "report.pdf")
```

To generate reports, get an OpenAlex API key at [openalex.org/settings/api](https://openalex.org/settings/api) and set the `PUB_ANALYZER_API_KEY` environment variable. See the [Dev Guide](https://pub-analyzer.com/dev/) for setup details and more examples.

## Documentation

See the [documentation](https://pub-analyzer.com/) for installation instructions, usage guides and the API reference.

## Contributing

Pull requests are welcome!
