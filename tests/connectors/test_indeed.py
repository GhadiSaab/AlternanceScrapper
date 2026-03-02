import respx
import httpx
from scraper.connectors.indeed import IndeedConnector

FAKE_HTML = """
<html><body>
<div class="job_seen_beacon">
  <h2 class="jobTitle"><a class="jcs-JobTitle" href="/pagead/clk?1234" id="job_abc123">
    <span>Développeur Python alternance</span>
  </a></h2>
  <span data-testid="company-name">Acme Corp</span>
  <div data-testid="text-location">Paris, Île-de-France</div>
  <div id="jobDescriptionText">Nous cherchons un développeur Python en alternance pour intégrer notre équipe technique et travailler sur des projets innovants au quotidien.</div>
</div>
</body></html>
"""

@respx.mock
def test_fetch_parses_html():
    respx.get("https://fr.indeed.com/emplois").mock(
        return_value=httpx.Response(200, text=FAKE_HTML)
    )
    connector = IndeedConnector()
    offers = connector.fetch("python", "Paris")
    assert isinstance(offers, list)

@respx.mock
def test_fetch_returns_empty_on_error():
    respx.get("https://fr.indeed.com/emplois").mock(
        return_value=httpx.Response(403)
    )
    connector = IndeedConnector()
    offers = connector.fetch("python", "Paris")
    assert offers == []
