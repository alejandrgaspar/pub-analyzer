"""Test functions from pub_analyzer/internal/identifier.py."""

import pytest

from pub_analyzer.internal.identifier import (
    get_author_id,
    get_institution_id,
    get_source_id,
    get_work_id,
    parse_author_key,
    parse_institution_key,
)
from pub_analyzer.models.author import Author, AuthorResult, DehydratedAuthor
from pub_analyzer.models.institution import DehydratedInstitution, Institution, InstitutionResult
from pub_analyzer.models.source import DehydratedSource, Source
from tests.data.author import AUTHOR_OBJECT, AUTHOR_OPEN_ALEX_ID, AUTHOR_RESULT_OBJECT, DEHYDRATED_AUTHOR_OBJECT
from tests.data.institution import DEHYDRATED_INSTITUTION_OBJECT, INSTITUTION_OBJECT, INSTITUTION_OPEN_ALEX_ID, INSTITUTION_RESULT_OBJECT
from tests.data.source import DEHYDRATED_SOURCE_OBJECT, SOURCE_OBJECT, SOURCE_OPEN_ALEX_ID
from tests.data.work import WORK_OBJECT, WORK_OPEN_ALEX_ID


@pytest.mark.parametrize("model_input", [AUTHOR_OBJECT, AUTHOR_RESULT_OBJECT, DEHYDRATED_AUTHOR_OBJECT])
def test_get_author_id(model_input: Author | AuthorResult | DehydratedAuthor) -> None:
    """Test get_author_id function."""
    assert get_author_id(model_input) == AUTHOR_OPEN_ALEX_ID


@pytest.mark.parametrize("model_input", [INSTITUTION_OBJECT, INSTITUTION_RESULT_OBJECT, DEHYDRATED_INSTITUTION_OBJECT])
def test_get_institution_id(model_input: Institution | InstitutionResult | DehydratedInstitution) -> None:
    """Test get_institution_id function."""
    assert get_institution_id(model_input) == INSTITUTION_OPEN_ALEX_ID


def test_get_work_id() -> None:
    """Test get_work_id function."""
    assert get_work_id(WORK_OBJECT) == WORK_OPEN_ALEX_ID


@pytest.mark.parametrize("model_input", [SOURCE_OBJECT, DEHYDRATED_SOURCE_OBJECT])
def test_get_source_id(model_input: Source | DehydratedSource) -> None:
    """Test get_institution_id function."""
    assert get_source_id(model_input) == SOURCE_OPEN_ALEX_ID


@pytest.mark.parametrize(
    ["openalex_id", "key"],
    [
        pytest.param("https://openalex.org/A5015201707", "A5015201707", id="key"),
        pytest.param("https://openalex.org/", "", id="empty-path"),
        pytest.param("https://openalex.org", "", id="no-path"),
    ],
)
def test_key_is_the_last_segment_of_the_path(openalex_id: str, key: str) -> None:
    """The key is the last segment of the path of the ID, and an ID without a path has none."""
    assert get_author_id(DehydratedAuthor(id=openalex_id)) == key


@pytest.mark.parametrize(
    "openalex_id",
    [
        pytest.param("A5015201707", id="key"),
        pytest.param("a5015201707", id="lower-case"),
        pytest.param("  A5015201707\n", id="surrounding-spaces"),
        pytest.param("https://openalex.org/A5015201707", id="url"),
        pytest.param("https://api.openalex.org/authors/A5015201707", id="api-url"),
    ],
)
def test_parse_author_key(openalex_id: str) -> None:
    """Keys and URLs, as people copy them, all name the same author."""
    assert parse_author_key(openalex_id) == "A5015201707"


@pytest.mark.parametrize(
    "openalex_id",
    [
        pytest.param("I916541031", id="institution-key"),
        pytest.param("", id="empty"),
        pytest.param("https://openalex.org/", id="no-key"),
        pytest.param("A12x", id="not-a-number"),
        pytest.param("Mario Molina", id="a-name"),
    ],
)
def test_parse_author_key_refuses_what_is_not_an_author_id(openalex_id: str) -> None:
    """Anything but an author ID is refused, with an example of one."""
    with pytest.raises(ValueError, match="like 'A123456789'"):
        parse_author_key(openalex_id)


def test_parse_institution_key() -> None:
    """Institution IDs are read like author IDs, with their own prefix."""
    assert parse_institution_key("https://openalex.org/i916541031") == "I916541031"

    with pytest.raises(ValueError, match="institution"):
        parse_institution_key("A5015201707")
