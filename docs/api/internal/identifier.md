# Identifier

!!! Info "Internal"
    Client methods accept OpenAlex keys, full URLs and models directly, so you rarely need these helpers. They are internal functions and may change in any release.

An OpenAlex ID combines the base URL `https://openalex.org/` with an entity key, such as `A000000000`, to form a full ID like `https://openalex.org/A000000000`.

Pub Analyzer uses the shorter key internally to keep logs readable and simplify debugging.

These helpers extract keys from the IDs stored in entity models.

!!! info
    See the [OpenAlex documentation](https://docs.openalex.org/how-to-use-the-api/get-single-entities#the-openalex-id){target=_blank} for more about IDs.

!!! tip "How to recognize the type of entity?"
    The first letter of a key identifies the entity type. Examples include **W** for works, **A** for authors, **S** for sources, **I** for institutions, **C** for concepts, **P** for publishers and **F** for funders.

::: pub_analyzer.internal.identifier
    options:
        show_source: false
