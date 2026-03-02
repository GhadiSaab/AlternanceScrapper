import logging
import os
from datetime import date, datetime
import httpx
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token?realm=/partenaire"
SEARCH_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


class FranceTravailConnector(BaseConnector):
    def _get_token(self) -> str | None:
        client_id = os.getenv("FRANCE_TRAVAIL_CLIENT_ID")
        client_secret = os.getenv("FRANCE_TRAVAIL_CLIENT_SECRET")
        if not client_id or not client_secret:
            log.warning(
                "France Travail credentials not set. "
                "Get a free key at https://francetravail.io/ and set "
                "FRANCE_TRAVAIL_CLIENT_ID and FRANCE_TRAVAIL_CLIENT_SECRET in .env"
            )
            return None
        try:
            resp = httpx.post(
                TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "scope": "api_offresdemploiv2 o2dsoffre",
                },
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json()["access_token"]
        except Exception as e:
            log.warning("France Travail token error: %s", e)
            return None

    def fetch(self, field: str, location: str) -> list[Offer]:
        token = self._get_token()
        if not token:
            return []
        try:
            resp = httpx.get(
                SEARCH_URL,
                headers={"Authorization": f"Bearer {token}"},
                params={
                    "motsCles": f"{field} alternance",
                    "range": "0-49",
                },
                timeout=10,
            )
            resp.raise_for_status()
        except Exception as e:
            log.warning("France Travail search error: %s", e)
            return []

        offers = []
        for item in resp.json().get("resultats", []):
            offers.append(Offer(
                id=f"france_travail:{item['id']}",
                title=item.get("intitule", ""),
                company=item.get("entreprise", {}).get("nom"),
                location=item.get("lieuTravail", {}).get("libelle", location),
                field=field,
                contract_type=item.get("typeContratLibelle", "alternance").lower(),
                description=item.get("description", ""),
                url=item.get("origineOffre", {}).get("urlOrigine", ""),
                posted_date=_parse_date(item.get("dateCreation")),
                deadline=None,
                source="france_travail",
                salary=item.get("salaire", {}).get("libelle"),
                duration=None,
            ))
        return offers
