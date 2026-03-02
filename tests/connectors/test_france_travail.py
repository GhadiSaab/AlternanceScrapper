import pytest
import respx
import httpx
from unittest.mock import patch
from scraper.connectors.france_travail import FranceTravailConnector

FAKE_TOKEN_RESP = {"access_token": "fake-token", "token_type": "Bearer", "expires_in": 1490}

FAKE_OFFERS_RESP = {
    "resultats": [
        {
            "id": "FT123",
            "intitule": "Développeur Python - Alternance",
            "entreprise": {"nom": "Tech Corp"},
            "lieuTravail": {"libelle": "75001 Paris"},
            "typeContratLibelle": "Contrat d'apprentissage",
            "description": "Nous recherchons un développeur Python en alternance pour rejoindre notre équipe technique innovante.",
            "origineOffre": {"urlOrigine": "https://francetravail.fr/offre/FT123"},
            "dateCreation": "2026-02-20T00:00:00Z",
            "salaire": {"libelle": "1300 - 1500€ mensuel"},
        }
    ]
}

@respx.mock
def test_fetch_returns_offers():
    respx.post("https://entreprise.francetravail.fr/connexion/oauth2/access_token").mock(
        return_value=httpx.Response(200, json=FAKE_TOKEN_RESP)
    )
    respx.get("https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search").mock(
        return_value=httpx.Response(200, json=FAKE_OFFERS_RESP)
    )
    with patch.dict("os.environ", {"FRANCE_TRAVAIL_CLIENT_ID": "id", "FRANCE_TRAVAIL_CLIENT_SECRET": "secret"}):
        connector = FranceTravailConnector()
        offers = connector.fetch("python", "Paris")
    assert len(offers) == 1
    assert offers[0].source == "france_travail"
    assert offers[0].company == "Tech Corp"

def test_fetch_returns_empty_without_credentials():
    with patch.dict("os.environ", {}, clear=True):
        connector = FranceTravailConnector()
        offers = connector.fetch("python", "Paris")
    assert offers == []
