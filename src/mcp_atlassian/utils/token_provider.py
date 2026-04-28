"""Abstract base class for token providers."""

from abc import ABC, abstractmethod


class TokenProvider(ABC):
    """Abstract base class for token providers."""

    @abstractmethod
    def get_token(self) -> str:
        """Return the token string.

        Returns:
            The token string.
        """
        raise NotImplementedError

