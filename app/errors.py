
class DocumentError(Exception):
    """Raised when a document cannot be read or processed."""


class SummarizationError(Exception):
    """Raised when the summarization provider cannot complete a request."""
