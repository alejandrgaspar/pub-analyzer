"""Reports Structure Objects."""

from enum import Enum

from pydantic import BaseModel, Field, field_validator

from .author import Author
from .institution import Institution
from .source import Source
from .work import CitingWork, OpenAccessStatus, Work

REPORT_SCHEMA_VERSION = 1
"""Version of the structure reports are saved with.

Bump it whenever a change to the report Models stops reports saved before it from loading
as they are, so they can be told apart. Reports saved before versions existed carry none,
and are read as version 1.
"""


class CitationType(Enum):
    """Citation type Work."""

    TypeA = 0
    TypeB = 1


class CitationReport(BaseModel):
    """Cited by Works with stats."""

    work: CitingWork
    citation_type: CitationType

    @field_validator("work")
    @classmethod
    def keep_citing_work_fields(cls, work: CitingWork) -> CitingWork:
        """Keep only the fields of a citing work, when given a whole [Work][pub_analyzer.models.work.Work].

        Its fields were validated as part of the work, so they are not validated again.
        """
        if type(work) is CitingWork:
            return work

        return CitingWork.model_construct(**{field: getattr(work, field) for field in CitingWork.model_fields})


class CitationSummary(BaseModel):
    """Summary of citation information in all works."""

    type_a_count: int = 0
    type_b_count: int = 0

    def add_cite_type(self, cite_type: CitationType) -> None:
        """Add the type of cite in the corresponding counter."""
        if cite_type.value == CitationType.TypeA.value:
            self.type_a_count += 1
        elif cite_type.value == CitationType.TypeB.value:
            self.type_b_count += 1


class OpenAccessSummary(BaseModel):
    """Open Access Type counter."""

    diamond: int = 0
    gold: int = 0
    green: int = 0
    hybrid: int = 0
    bronze: int = 0
    closed: int = 0

    def add_oa_type(self, open_access_type: OpenAccessStatus) -> None:
        """Add the type of Open Access in the corresponding counter."""
        match open_access_type:
            case OpenAccessStatus.diamond:
                self.diamond += 1
            case OpenAccessStatus.gold:
                self.gold += 1
            case OpenAccessStatus.green:
                self.green += 1
            case OpenAccessStatus.hybrid:
                self.hybrid += 1
            case OpenAccessStatus.bronze:
                self.bronze += 1
            case OpenAccessStatus.closed:
                self.closed += 1


class WorkTypeCounter(BaseModel):
    """Work Type Counter."""

    type_name: str
    count: int


class WorkReport(BaseModel):
    """Work model with stats."""

    work: Work
    cited_by: list[CitationReport]

    citation_summary: CitationSummary


class SourcesSummary(BaseModel):
    """Sources model with stats."""

    sources: list[Source]


class _VersionedReport(BaseModel):
    """Stamps every report with the version of the structure it was saved with."""

    schema_version: int = Field(default=REPORT_SCHEMA_VERSION, ge=1)
    """Version of the structure of the report. See `REPORT_SCHEMA_VERSION`."""

    @field_validator("schema_version")
    @classmethod
    def _known_schema_version(cls, schema_version: int) -> int:
        """Refuse reports saved by a newer Pub Analyzer, which this one could read wrongly."""
        if schema_version > REPORT_SCHEMA_VERSION:
            raise ValueError(
                f"the report was saved by a newer version of Pub Analyzer, with schema version {schema_version},"
                f" and this version reads up to schema version {REPORT_SCHEMA_VERSION}. Upgrade Pub Analyzer to load it"
            )

        return schema_version


class AuthorReport(_VersionedReport):
    """Report of scientific production of an author."""

    author: Author
    works: list[WorkReport]

    citation_summary: CitationSummary
    open_access_summary: OpenAccessSummary
    works_type_summary: list[WorkTypeCounter]
    sources_summary: SourcesSummary


class InstitutionReport(_VersionedReport):
    """Scientific production report of the Institution."""

    institution: Institution
    works: list[WorkReport]

    citation_summary: CitationSummary
    open_access_summary: OpenAccessSummary
    works_type_summary: list[WorkTypeCounter]
    sources_summary: SourcesSummary
