import logging
from datetime import date, datetime
import httpx
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

BASE_URL = "https://labonnealternance.apprentissage.beta.gouv.fr/api/V1"

# City name → INSEE commune code
CITY_INSEE = {
    "paris": "75056",
    "lyon": "69123",
    "marseille": "13055",
    "toulouse": "31555",
    "nantes": "44109",
    "bordeaux": "33063",
    "lille": "59350",
    "strasbourg": "67482",
    "rennes": "35238",
    "montpellier": "34172",
    "nice": "06088",
    "grenoble": "38185",
}

DEFAULT_INSEE = "75056"  # Paris fallback

# Broad set of ROME codes covering most alternance fields
BROAD_ROMES = "M1805,M1806,M1802,M1803,M1804,E1101,E1103,M1403,M1404,M1707"


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


class LaBonneAlternanceConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        insee = CITY_INSEE.get(location.lower().strip(), DEFAULT_INSEE)
        try:
            resp = httpx.get(
                f"{BASE_URL}/jobsEtFormations",
                params={"caller": "alternance-scraper", "insee": insee, "romes": BROAD_ROMES, "radius": 30},
                timeout=10,
            )
            resp.raise_for_status()
        except Exception as e:
            log.warning("LaBonneAlternance API error: %s", e)
            return []

        offers = []
        data = resp.json()
        jobs = data.get("jobs", {})
        # Collect from all sub-categories that contain actual job offers
        raw_jobs = []
        for key in ("peJobs", "matchas", "partnerJobs"):
            raw_jobs.extend(jobs.get(key, {}).get("results", []))

        for item in raw_jobs:
            title = item.get("title", "")
            job = item.get("job", {}) or {}
            description = job.get("description") or ""
            # Field keyword filter (broad — title or description)
            text = f"{title} {description}".lower()
            field_words = field.lower().split()
            if not any(w in text for w in field_words):
                continue
            item_id = item.get("id") or item.get("ideaType", "unknown")
            url = item.get("url") or job.get("url") or ""
            offers.append(Offer(
                id=f"la_bonne_alternance:{item_id}",
                title=title,
                company=item.get("company", {}).get("name"),
                location=item.get("place", {}).get("city", location),
                field=field,
                contract_type=(job.get("contractType") or "alternance").lower(),
                description=description,
                url=url,
                posted_date=_parse_date(job.get("creationDate")),
                deadline=_parse_date(job.get("jobExpirationDate")),
                source="la_bonne_alternance",
                salary=job.get("salary"),
                duration=job.get("contractDuration"),
            ))
        return offers
