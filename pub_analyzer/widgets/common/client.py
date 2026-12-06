"""Access to the OpenAlex client the app shares between its widgets."""

from textual.dom import DOMNode

from pub_analyzer.api import AsyncPubAnalyzer

CLIENT_ATTRIBUTE = "pub_analyzer"
"""Attribute of the app holding the client."""


def get_client(node: DOMNode) -> AsyncPubAnalyzer:
    """Get the client every widget of the app reaches OpenAlex through.

    Sharing one client means sharing one connection pool and one request budget, so searches
    and reports together never send OpenAlex more than the client allows.

    Args:
        node: Widget asking, mounted in the app.

    Returns:
        The app's client.

    Raises:
        RuntimeError: The app holds no client, as when the widget is hosted by another app.
    """
    client = getattr(node.app, CLIENT_ATTRIBUTE, None)
    if not isinstance(client, AsyncPubAnalyzer):
        raise RuntimeError(f"Widgets reaching OpenAlex must run in an app holding an AsyncPubAnalyzer in `{CLIENT_ATTRIBUTE}`.")

    return client
