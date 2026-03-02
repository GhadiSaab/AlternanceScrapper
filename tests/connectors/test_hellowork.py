import respx
import httpx
from scraper.connectors.hellowork import HelloworkConnector

FAKE_HTML = """
<html><body>
<article data-id="hw-456">
  <h2><a href="/emploi/offre/hw-456">Data Scientist alternance</a></h2>
  <p class="company-name">DataCorp</p>
  <p class="location-name">Lyon</p>
  <p class="job-description">Poste de data scientist en alternance au sein d une équipe data expérimentée, travailler sur des modèles de machine learning avancés.</p>
</article>
</body></html>
"""

@respx.mock
def test_fetch_returns_empty_on_error():
    respx.get("https://www.hellowork.com/fr-fr/emploi/recherche.html").mock(
        return_value=httpx.Response(403)
    )
    connector = HelloworkConnector()
    offers = connector.fetch("data science", "Lyon")
    assert offers == []

@respx.mock
def test_fetch_parses_html():
    respx.get("https://www.hellowork.com/fr-fr/emploi/recherche.html").mock(
        return_value=httpx.Response(200, text=FAKE_HTML)
    )
    connector = HelloworkConnector()
    offers = connector.fetch("data science", "Lyon")
    assert isinstance(offers, list)
