"""Authenticated encryption; no plaintext is released on authentication failure."""


class AuthenticationError(ValueError):
    """The input could not be authenticated; intentionally no diagnostic oracle."""

    def __init__(self):
        super().__init__("Authentication failed")
