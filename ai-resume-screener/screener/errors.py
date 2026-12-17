class ScreenerError(Exception):
    """An error whose message is safe and useful to show to the user."""

    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status  # HTTP status used by the API
