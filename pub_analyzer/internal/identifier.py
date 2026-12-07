"""Functions to extract OpenAlex IDs from Models."""

import re
from urllib.parse import urlsplit

from pub_analyzer.models.author import Author, AuthorOpenAlexKey, AuthorResult, DehydratedAuthor
from pub_analyzer.models.institution import DehydratedInstitution, Institution, InstitutionOpenAlexKey, InstitutionResult
from pub_analyzer.models.source import DehydratedSource, Source
from pub_analyzer.models.work import Work


def _get_key(openalex_id: str) -> str:
    """Extract the key, like `A000000000`, from an OpenAlex ID, like `https://openalex.org/A000000000`.

    Returns:
        Last segment of the path of the ID, or an empty string if it has no path.
    """
    return urlsplit(openalex_id).path.rpartition("/")[2]


def get_author_id(author: Author | AuthorResult | DehydratedAuthor) -> AuthorOpenAlexKey:
    """Extract OpenAlex ID from author Model.

    Args:
        author: Author model instance.

    Returns:
        Author OpenAlex ID.

    Example:
        ```python
        from pub_analyzer.internal.identifier import get_author_id
        from pub_analyzer.models.author import DehydratedAuthor

        author = DehydratedAuthor(id="https://openalex.org/A000000000")
        print(get_author_id(author))
        # 'A000000000'
        ```
    """
    return _get_key(author.id)


def get_institution_id(institution: Institution | InstitutionResult | DehydratedInstitution) -> InstitutionOpenAlexKey:
    """Extract OpenAlex ID from institution Model.

    Args:
        institution: Institution model instance.

    Returns:
        Institution OpenAlex ID.

    Example:
        ```python
        from pub_analyzer.internal.identifier import get_institution_id
        from pub_analyzer.models.institution import DehydratedInstitution

        institution = DehydratedInstitution(id="https://openalex.org/I000000000", **kwargs)
        print(get_institution_id(institution))
        # 'I000000000'
        ```
    """
    return _get_key(institution.id)


def get_work_id(work: Work) -> str:
    """Extract OpenAlex ID from Work Model.

    Args:
        work: Work model instance.

    Returns:
        Work OpenAlex ID.

    Example:
        ```python
        from pub_analyzer.internal.identifier import get_work_id
        from pub_analyzer.models.work import Work

        work = Work(id="https://openalex.org/W000000000", **kwargs)
        print(get_work_id(work))
        # 'W000000000'
        ```
    """
    return _get_key(work.id)


def get_source_id(source: DehydratedSource | Source) -> str:
    """Extract OpenAlex ID from Source Model.

    Args:
        source: Source model instance.

    Returns:
        Source OpenAlex ID.

    Example:
        ```python
        from pub_analyzer.internal.identifier import get_source_id
        from pub_analyzer.models.source import Source

        source = Source(id="https://openalex.org/S000000000", **kwargs)
        print(get_source_id(source))
        # 'S000000000'
        ```
    """
    return _get_key(source.id)


def _parse_key(openalex_id: str, prefix: str, entity: str) -> str:
    """Read the OpenAlex key of an entity from an ID written by a person.

    Args:
        openalex_id: Key, like `A5012515686`, or URL ending in it, like `https://openalex.org/A5012515686`.
        prefix: Letter every key of the entity starts with.
        entity: Name of the entity, for the error message.

    Returns:
        The key, upper case.

    Raises:
        ValueError: The ID is not one of the entity.
    """
    key = _get_key(openalex_id.strip()).upper()
    if not re.fullmatch(rf"{prefix}\d+", key):
        raise ValueError(
            f"{openalex_id!r} is not an OpenAlex {entity} ID, like '{prefix}123456789' or 'https://openalex.org/{prefix}123456789'."
        )

    return key


def parse_author_key(openalex_id: str) -> AuthorOpenAlexKey:
    """Read the OpenAlex key of an author from an ID written by a person.

    Args:
        openalex_id: Key, like `A5012515686`, or URL ending in it, like `https://openalex.org/A5012515686`.

    Returns:
        Author OpenAlex key, upper case.

    Raises:
        ValueError: The ID is not an author ID.

    Example:
        ```python
        parse_author_key("https://openalex.org/a5012515686")
        # 'A5012515686'
        ```
    """
    return _parse_key(openalex_id, prefix="A", entity="author")


def parse_institution_key(openalex_id: str) -> InstitutionOpenAlexKey:
    """Read the OpenAlex key of an institution from an ID written by a person.

    Args:
        openalex_id: Key, like `I916541031`, or URL ending in it, like `https://openalex.org/I916541031`.

    Returns:
        Institution OpenAlex key, upper case.

    Raises:
        ValueError: The ID is not an institution ID.
    """
    return _parse_key(openalex_id, prefix="I", entity="institution")
