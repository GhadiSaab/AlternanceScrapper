import pytest
import respx
import httpx
from scraper.connectors.la_bonne_alternance import LaBonneAlternanceConnector

FAKE_RESPONSE = {
    "results": [
        {
            "id": "lba-123",
            "title": "Développeur Python en alternance",
            "company": {"name": "Acme Corp"},
            "place": {"city": "Paris"},
            "url": "https://labonnealternance.fr/jobs/123",
            "createdAt": "2026-02-20T10:00:00Z",
            "description": "Rejoignez notre équipe de développeurs Python pour une alternance enrichissante et formatrice.",
            "contractType": "Apprentissage",
            "duration": "24 mois",
            "salary": "1300€/mois",
        }
    ]
}

@respx.mock
def test_fetch_returns_offers():
    respx.get(
        "https://labonnealternance.apprentissage.beta.gouv.fr/api/v1/jobs/min"
    ).mock(return_value=httpx.Response(200, json=FAKE_RESPONSE))

    connector = LaBonneAlternanceConnector()
    offers = connector.fetch("python", "Paris")
    assert len(offers) == 1
    assert offers[0].source == "la_bonne_alternance"
    assert offers[0].title == "Développeur Python en alternance"
    assert offers[0].company == "Acme Corp"

@respx.mock
def test_fetch_returns_empty_on_api_error():
    respx.get(
        "https://labonnealternance.apprentissage.beta.gouv.fr/api/v1/jobs/min"
    ).mock(return_value=httpx.Response(500))

    connector = LaBonneAlternanceConnector()
    offers = connector.fetch("python", "Paris")
    assert offers == []
