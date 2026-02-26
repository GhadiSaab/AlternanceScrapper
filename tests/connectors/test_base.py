import pytest
from scraper.connectors.base import BaseConnector

def test_base_connector_is_abstract():
    with pytest.raises(TypeError):
        BaseConnector()  # Can't instantiate abstract class

def test_concrete_connector_must_implement_fetch():
    class BadConnector(BaseConnector):
        pass  # doesn't implement fetch()

    with pytest.raises(TypeError):
        BadConnector()

def test_concrete_connector_can_be_instantiated():
    from scraper.models import Offer

    class GoodConnector(BaseConnector):
        def fetch(self, field: str, location: str) -> list[Offer]:
            return []

    c = GoodConnector()
    assert c.fetch("python", "Paris") == []
