"""Integration test of author reports, against recorded OpenAlex responses."""

import pytest
from pydantic import BaseModel

from pub_analyzer import AsyncPubAnalyzer
from pub_analyzer.models.report import CitationSummary, OpenAccessSummary, WorkTypeCounter


class ExpectedReportData(BaseModel):
    """Data expected in reports model."""

    citation_summary: CitationSummary
    open_access_summary: OpenAccessSummary
    works_type_summary: list[WorkTypeCounter]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ["author_openalex_id", "expected_report"],
    [
        [
            "A5015201707",
            ExpectedReportData(
                citation_summary=CitationSummary(type_a_count=7, type_b_count=1),
                open_access_summary=OpenAccessSummary(diamond=3, gold=1, green=4, hybrid=0, bronze=0, closed=12),
                works_type_summary=[
                    WorkTypeCounter(type_name="article", count=15),
                    WorkTypeCounter(type_name="preprint", count=2),
                    WorkTypeCounter(type_name="book-chapter", count=2),
                    WorkTypeCounter(type_name="book", count=1),
                ],
            ),
        ],
        [
            "A5088021854",
            ExpectedReportData(
                citation_summary=CitationSummary(type_a_count=16, type_b_count=3),
                open_access_summary=OpenAccessSummary(diamond=6, gold=1, green=4, hybrid=2, bronze=0, closed=4),
                works_type_summary=[
                    WorkTypeCounter(type_name="article", count=15),
                    WorkTypeCounter(type_name="book", count=1),
                    WorkTypeCounter(type_name="book-chapter", count=1),
                ],
            ),
        ],
        [
            "A5058237853",
            ExpectedReportData(
                citation_summary=CitationSummary(type_a_count=10, type_b_count=0),
                open_access_summary=OpenAccessSummary(gold=1, green=0, hybrid=0, bronze=1, closed=0),
                works_type_summary=[WorkTypeCounter(type_name="article", count=1), WorkTypeCounter(type_name="book-chapter", count=1)],
            ),
        ],
    ],
)
@pytest.mark.vcr
async def test_make_author_report(author_openalex_id: str, expected_report: ExpectedReportData) -> None:
    """Make an author report from the author's OpenAlex ID alone."""
    async with AsyncPubAnalyzer() as pa:
        report = await pa.author_report(author_openalex_id)

    assert report.author.id == f"https://openalex.org/{author_openalex_id}"

    # Assert report summary is correct
    assert report.citation_summary.model_dump() == expected_report.citation_summary.model_dump()
    assert report.open_access_summary.model_dump() == expected_report.open_access_summary.model_dump()
    assert [work_type.model_dump() for work_type in report.works_type_summary] == [
        work_type.model_dump() for work_type in expected_report.works_type_summary
    ]

    # Assert the summaries stay consistent with the works they describe. Unlike the counts
    # above, these hold no matter how the OpenAlex data drifts between recordings.
    assert sum(len(work.cited_by) for work in report.works) == (report.citation_summary.type_a_count + report.citation_summary.type_b_count)
    assert len(report.works) == sum(report.open_access_summary.model_dump().values())
    assert len(report.works) == sum(work_type.count for work_type in report.works_type_summary)
    assert [counts.year for counts in report.author.counts_by_year] == sorted(counts.year for counts in report.author.counts_by_year)
