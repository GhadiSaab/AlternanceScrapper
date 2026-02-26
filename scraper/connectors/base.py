from abc import ABC, abstractmethod
from scraper.models import Offer


class BaseConnector(ABC):
    """Base class for all job board connectors."""

    @abstractmethod
    def fetch(self, field: str, location: str) -> list[Offer]:
        """Fetch alternance offers matching field and location.

        Must return an empty list on failure (never raise).
        Log warnings internally for any errors encountered.
        """
        ...
