from unittest.mock import patch, MagicMock
from scraper.connectors.linkedin import LinkedInConnector

def test_fetch_returns_list():
    """LinkedIn connector always returns a list, even on failure."""
    connector = LinkedInConnector()
    with patch("scraper.connectors.linkedin.sync_playwright") as mock_pw:
        mock_browser = MagicMock()
        mock_page = MagicMock()
        mock_pw.return_value.__enter__.return_value.chromium.launch.return_value = mock_browser
        mock_browser.new_page.return_value = mock_page
        mock_page.query_selector_all.return_value = []
        offers = connector.fetch("python", "Paris")
    assert isinstance(offers, list)

def test_fetch_returns_empty_on_playwright_error():
    connector = LinkedInConnector()
    with patch("scraper.connectors.linkedin.sync_playwright", side_effect=Exception("browser error")):
        offers = connector.fetch("python", "Paris")
    assert offers == []
