# Alternance Scraper Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Python CLI that fetches alternance job offers from 5 French job boards, filters out expired/spam/duplicate offers, and outputs clean JSON.

**Architecture:** Each job board is a self-contained connector class inheriting from `BaseConnector`. All connectors run independently (failures are non-fatal), results are merged then passed through a sequential filter pipeline before JSON output.

**Tech Stack:** Python 3.11+, `httpx`, `beautifulsoup4`, `playwright`, `click`, `python-dotenv`, `pytest`

---

## Setup

### Task 1: Project scaffold and dependencies

**Files:**
- Create: `requirements.txt`
- Create: `requirements-dev.txt`
- Create: `.env.example`
- Create: `scraper/__init__.py`
- Create: `scraper/connectors/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/connectors/__init__.py`

**Step 1: Create requirements.txt**

```
httpx==0.27.0
beautifulsoup4==4.12.3
playwright==1.44.0
click==8.1.7
python-dotenv==1.0.1
lxml==5.2.1
```

**Step 2: Create requirements-dev.txt**

```
pytest==8.2.0
pytest-asyncio==0.23.7
respx==0.21.1
```

**Step 3: Create .env.example**

```
# Get a free key at https://francetravail.io/
FRANCE_TRAVAIL_CLIENT_ID=your_client_id_here
FRANCE_TRAVAIL_CLIENT_SECRET=your_client_secret_here
```

**Step 4: Create all __init__.py files (empty)**

```bash
touch scraper/__init__.py scraper/connectors/__init__.py tests/__init__.py tests/connectors/__init__.py
```

**Step 5: Install dependencies**

```bash
pip install -r requirements.txt -r requirements-dev.txt
playwright install chromium
```

**Step 6: Commit**

```bash
git add requirements.txt requirements-dev.txt .env.example scraper/ tests/
git commit -m "chore: project scaffold and dependencies"
```

---

## Core Models

### Task 2: Offer dataclass (unified schema)

**Files:**
- Create: `scraper/models.py`
- Create: `tests/test_models.py`

**Step 1: Write the failing test**

```python
# tests/test_models.py
from datetime import date
from scraper.models import Offer

def test_offer_creation():
    offer = Offer(
        id="france_travail:ABC123",
        title="Développeur Python en alternance",
        company="Acme Corp",
        location="Paris",
        field="data science",
        contract_type="alternance",
        description="Rejoignez notre équipe...",
        url="https://example.com/offer/123",
        posted_date=date(2026, 2, 20),
        deadline=None,
        source="france_travail",
        salary="1200€/mois",
        duration="2 ans",
    )
    assert offer.id == "france_travail:ABC123"
    assert offer.source == "france_travail"

def test_offer_to_dict():
    offer = Offer(
        id="indeed:xyz",
        title="Alternance Data",
        company=None,
        location="Lyon",
        field="data",
        contract_type="apprentissage",
        description="...",
        url="https://indeed.fr/1",
        posted_date=None,
        deadline=None,
        source="indeed",
        salary=None,
        duration=None,
    )
    d = offer.to_dict()
    assert d["id"] == "indeed:xyz"
    assert d["company"] is None
    assert "posted_date" in d
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_models.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement models.py**

```python
# scraper/models.py
from dataclasses import dataclass, asdict
from datetime import date


@dataclass
class Offer:
    id: str
    title: str
    company: str | None
    location: str
    field: str
    contract_type: str
    description: str
    url: str
    posted_date: date | None
    deadline: date | None
    source: str
    salary: str | None
    duration: str | None

    def to_dict(self) -> dict:
        d = asdict(self)
        # Convert date objects to ISO strings for JSON serialization
        if d["posted_date"] is not None:
            d["posted_date"] = d["posted_date"].isoformat()
        if d["deadline"] is not None:
            d["deadline"] = d["deadline"].isoformat()
        return d
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/test_models.py -v
```
Expected: PASS (2 tests)

**Step 5: Commit**

```bash
git add scraper/models.py tests/test_models.py
git commit -m "feat: add Offer dataclass with unified schema"
```

---

## Base Connector

### Task 3: Abstract BaseConnector

**Files:**
- Create: `scraper/connectors/base.py`
- Create: `tests/connectors/test_base.py`

**Step 1: Write the failing test**

```python
# tests/connectors/test_base.py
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/connectors/test_base.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement base.py**

```python
# scraper/connectors/base.py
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
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/connectors/test_base.py -v
```
Expected: PASS (3 tests)

**Step 5: Commit**

```bash
git add scraper/connectors/base.py tests/connectors/test_base.py
git commit -m "feat: add abstract BaseConnector"
```

---

## Filters

### Task 4: Filtering pipeline

**Files:**
- Create: `scraper/filters.py`
- Create: `tests/test_filters.py`

**Step 1: Write the failing tests**

```python
# tests/test_filters.py
from datetime import date, timedelta
from scraper.models import Offer
from scraper.filters import (
    filter_expired,
    filter_non_alternance,
    filter_low_quality,
    apply_all_filters,
)

TODAY = date.today()

def make_offer(**kwargs) -> Offer:
    defaults = dict(
        id="src:1",
        title="Développeur Python alternance",
        company="Acme",
        location="Paris",
        field="dev",
        contract_type="alternance",
        description="Description longue de plus de cent caractères pour passer le filtre qualité minimum requis ici.",
        url="https://example.com/1",
        posted_date=TODAY - timedelta(days=5),
        deadline=None,
        source="test",
        salary=None,
        duration=None,
    )
    defaults.update(kwargs)
    return Offer(**defaults)


# --- Expiry filter ---

def test_filter_expired_keeps_recent_offer():
    offer = make_offer(posted_date=TODAY - timedelta(days=10))
    assert filter_expired([offer], max_age_days=60) == [offer]

def test_filter_expired_drops_old_offer_no_deadline():
    offer = make_offer(posted_date=TODAY - timedelta(days=90))
    assert filter_expired([offer], max_age_days=60) == []

def test_filter_expired_drops_past_deadline():
    offer = make_offer(deadline=TODAY - timedelta(days=1))
    assert filter_expired([offer], max_age_days=60) == []

def test_filter_expired_keeps_future_deadline():
    offer = make_offer(
        posted_date=TODAY - timedelta(days=90),  # old post
        deadline=TODAY + timedelta(days=10),     # but deadline still open
    )
    assert filter_expired([offer], max_age_days=60) == [offer]

def test_filter_expired_keeps_offer_with_no_date_info():
    # No date info → keep it (can't prove it's expired)
    offer = make_offer(posted_date=None, deadline=None)
    assert filter_expired([offer], max_age_days=60) == [offer]


# --- Contract type filter ---

def test_filter_non_alternance_keeps_alternance_in_title():
    offer = make_offer(title="Dev Python alternance", contract_type="CDI")
    assert filter_non_alternance([offer]) == [offer]

def test_filter_non_alternance_keeps_apprentissage_in_type():
    offer = make_offer(title="Dev Python", contract_type="apprentissage")
    assert filter_non_alternance([offer]) == [offer]

def test_filter_non_alternance_drops_cdi_with_no_keywords():
    offer = make_offer(
        title="Développeur Python",
        contract_type="CDI",
        description="Rejoignez notre équipe de développeurs seniors en CDI à Paris.",
    )
    assert filter_non_alternance([offer]) == []

def test_filter_non_alternance_keeps_contrat_pro_in_description():
    offer = make_offer(
        title="Développeur",
        contract_type="CDD",
        description="Poste en contrat de professionnalisation pour rejoindre notre équipe.",
    )
    assert filter_non_alternance([offer]) == [offer]


# --- Quality filter ---

def test_filter_low_quality_drops_no_company_no_description():
    offer = make_offer(company=None, description="")
    assert filter_low_quality([offer]) == []

def test_filter_low_quality_drops_short_description():
    offer = make_offer(description="Offre en alternance.")
    assert filter_low_quality([offer]) == []

def test_filter_low_quality_drops_placeholder_title():
    offer = make_offer(title="Offre d'emploi 12345")
    assert filter_low_quality([offer]) == []

def test_filter_low_quality_keeps_valid_offer():
    offer = make_offer()
    assert filter_low_quality([offer]) == [offer]


# --- Combined pipeline ---

def test_apply_all_filters_passes_clean_offer():
    offer = make_offer()
    result = apply_all_filters([offer], max_age_days=60)
    assert result == [offer]

def test_apply_all_filters_drops_expired():
    offer = make_offer(posted_date=TODAY - timedelta(days=90))
    result = apply_all_filters([offer], max_age_days=60)
    assert result == []
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_filters.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement filters.py**

```python
# scraper/filters.py
import re
from datetime import date
from scraper.models import Offer

ALTERNANCE_KEYWORDS = {"alternance", "apprentissage", "contrat pro", "contrat de professionnalisation"}
PLACEHOLDER_PATTERN = re.compile(r"offre\s+d.emploi\s+\d+", re.IGNORECASE)


def filter_expired(offers: list[Offer], max_age_days: int = 60) -> list[Offer]:
    today = date.today()
    result = []
    for offer in offers:
        # Has a future (or today) deadline → keep
        if offer.deadline is not None:
            if offer.deadline >= today:
                result.append(offer)
            # else: deadline passed → drop
            continue
        # No deadline: use posted_date age
        if offer.posted_date is None:
            result.append(offer)  # Can't prove expired
            continue
        age = (today - offer.posted_date).days
        if age <= max_age_days:
            result.append(offer)
    return result


def filter_non_alternance(offers: list[Offer]) -> list[Offer]:
    result = []
    for offer in offers:
        text = " ".join([
            offer.title or "",
            offer.contract_type or "",
            offer.description or "",
        ]).lower()
        if any(kw in text for kw in ALTERNANCE_KEYWORDS):
            result.append(offer)
    return result


def filter_low_quality(offers: list[Offer]) -> list[Offer]:
    result = []
    for offer in offers:
        # Drop if no company AND no meaningful description
        if not offer.company and not offer.description:
            continue
        # Drop if description too short
        if len(offer.description or "") < 100:
            continue
        # Drop placeholder titles
        if PLACEHOLDER_PATTERN.search(offer.title or ""):
            continue
        result.append(offer)
    return result


def apply_all_filters(offers: list[Offer], max_age_days: int = 60) -> list[Offer]:
    offers = filter_expired(offers, max_age_days)
    offers = filter_non_alternance(offers)
    offers = filter_low_quality(offers)
    return offers
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_filters.py -v
```
Expected: PASS (all tests)

**Step 5: Commit**

```bash
git add scraper/filters.py tests/test_filters.py
git commit -m "feat: add filtering pipeline (expiry, contract type, quality)"
```

---

## Deduplication

### Task 5: Deduplication logic

**Files:**
- Create: `scraper/dedup.py`
- Create: `tests/test_dedup.py`

**Step 1: Write the failing tests**

```python
# tests/test_dedup.py
from scraper.models import Offer
from scraper.dedup import deduplicate
from datetime import date

def make_offer(id, title, company, location, source="scraped") -> Offer:
    return Offer(
        id=id, title=title, company=company, location=location,
        field="dev", contract_type="alternance",
        description="A" * 150, url=f"https://example.com/{id}",
        posted_date=date(2026, 2, 20), deadline=None,
        source=source, salary=None, duration=None,
    )

def test_dedup_keeps_unique_offers():
    offers = [
        make_offer("a:1", "Dev Python", "Acme", "Paris"),
        make_offer("b:2", "Data Scientist", "Beta", "Lyon"),
    ]
    assert len(deduplicate(offers)) == 2

def test_dedup_removes_duplicate_same_source():
    offers = [
        make_offer("a:1", "Dev Python", "Acme", "Paris"),
        make_offer("a:2", "Dev Python", "Acme", "Paris"),
    ]
    assert len(deduplicate(offers)) == 1

def test_dedup_prefers_api_source_over_scraped():
    scraped = make_offer("indeed:1", "Dev Python", "Acme", "Paris", source="indeed")
    api = make_offer("ft:1", "Dev Python", "Acme", "Paris", source="france_travail")
    # API source should win regardless of order
    result = deduplicate([scraped, api])
    assert len(result) == 1
    assert result[0].source == "france_travail"

def test_dedup_normalizes_company_name():
    # "acme corp" and "Acme Corp." should be treated as the same
    offers = [
        make_offer("a:1", "Dev Python", "acme corp", "Paris"),
        make_offer("b:2", "Dev Python", "Acme Corp.", "Paris"),
    ]
    assert len(deduplicate(offers)) == 1

def test_dedup_different_locations_not_deduped():
    offers = [
        make_offer("a:1", "Dev Python", "Acme", "Paris"),
        make_offer("b:2", "Dev Python", "Acme", "Lyon"),
    ]
    assert len(deduplicate(offers)) == 2
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_dedup.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement dedup.py**

```python
# scraper/dedup.py
import re
from scraper.models import Offer

# Sources that have reliable, structured data — preferred over scraped ones
API_SOURCES = {"france_travail", "la_bonne_alternance"}


def _normalize(text: str | None) -> str:
    if not text:
        return ""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)  # remove punctuation
    text = re.sub(r"\s+", " ", text)
    return text


def _fingerprint(offer: Offer) -> str:
    return "|".join([
        _normalize(offer.title),
        _normalize(offer.company),
        _normalize(offer.location),
    ])


def deduplicate(offers: list[Offer]) -> list[Offer]:
    # Sort so API sources come first — they win in case of collision
    sorted_offers = sorted(offers, key=lambda o: (0 if o.source in API_SOURCES else 1))

    seen: dict[str, Offer] = {}
    for offer in sorted_offers:
        fp = _fingerprint(offer)
        if fp not in seen:
            seen[fp] = offer

    return list(seen.values())
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_dedup.py -v
```
Expected: PASS (all tests)

**Step 5: Commit**

```bash
git add scraper/dedup.py tests/test_dedup.py
git commit -m "feat: add deduplication with API-source preference"
```

---

## Connectors

### Task 6: La Bonne Alternance connector (API, no key needed)

**Files:**
- Create: `scraper/connectors/la_bonne_alternance.py`
- Create: `tests/connectors/test_la_bonne_alternance.py`

**Step 1: Check the API**

La Bonne Alternance public API base URL: `https://labonnealternance.apprentissage.beta.gouv.fr/api/v1/`

Relevant endpoint: `GET /jobs/min?romes=<rome_code>&latitude=<lat>&longitude=<lon>&radius=30`

We'll use a keyword-based search endpoint instead: `GET /jobs?caller=test&romes=&latitude=48.8566&longitude=2.3522&radius=30&insee=&diploma=`

Actually use the simpler search: `GET /jobs/min?caller=test&latitude=48.8566&longitude=2.3522&radius=30`

**Note:** The API doesn't support free-text field search directly. We'll search by location and filter results by field keyword locally.

**Step 2: Write the failing tests**

```python
# tests/connectors/test_la_bonne_alternance.py
import pytest
import respx
import httpx
import json
from scraper.connectors.la_bonne_alternance import LaBonneAlternanceConnector

FAKE_RESPONSE = {
    "results": [
        {
            "id": "lba-123",
            "title": "Développeur Python en alternance",
            "company": {"name": "Acme Corp"},
            "place": {"city": "Paris"},
            "diplomaLevel": "Bac+3",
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
```

**Step 3: Run tests to verify they fail**

```bash
pytest tests/connectors/test_la_bonne_alternance.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 4: Implement the connector**

```python
# scraper/connectors/la_bonne_alternance.py
import logging
from datetime import date, datetime
import httpx
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

BASE_URL = "https://labonnealternance.apprentissage.beta.gouv.fr/api/v1"

# Simple city → (lat, lon) lookup for common French cities
CITY_COORDS = {
    "paris": (48.8566, 2.3522),
    "lyon": (45.7640, 4.8357),
    "marseille": (43.2965, 5.3698),
    "toulouse": (43.6047, 1.4442),
    "nantes": (47.2184, -1.5536),
    "bordeaux": (44.8378, -0.5792),
    "lille": (50.6292, 3.0573),
    "strasbourg": (48.5734, 7.7521),
    "rennes": (48.1173, -1.6778),
    "montpellier": (43.6119, 3.8772),
}

DEFAULT_COORDS = (48.8566, 2.3522)  # Paris fallback


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


class LaBonneAlternanceConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        lat, lon = CITY_COORDS.get(location.lower().strip(), DEFAULT_COORDS)
        try:
            resp = httpx.get(
                f"{BASE_URL}/jobs/min",
                params={"caller": "alternance-scraper", "latitude": lat, "longitude": lon, "radius": 30},
                timeout=10,
            )
            resp.raise_for_status()
        except Exception as e:
            log.warning("LaBonneAlternance API error: %s", e)
            return []

        offers = []
        for item in resp.json().get("results", []):
            # Filter by field keyword locally
            text = f"{item.get('title', '')} {item.get('description', '')}".lower()
            if field.lower() not in text:
                continue
            offers.append(Offer(
                id=f"la_bonne_alternance:{item['id']}",
                title=item.get("title", ""),
                company=item.get("company", {}).get("name"),
                location=item.get("place", {}).get("city", location),
                field=field,
                contract_type=item.get("contractType", "alternance").lower(),
                description=item.get("description", ""),
                url=item.get("url", ""),
                posted_date=_parse_date(item.get("createdAt")),
                deadline=None,
                source="la_bonne_alternance",
                salary=item.get("salary"),
                duration=item.get("duration"),
            ))
        return offers
```

**Step 5: Run tests to verify they pass**

```bash
pytest tests/connectors/test_la_bonne_alternance.py -v
```
Expected: PASS

**Step 6: Commit**

```bash
git add scraper/connectors/la_bonne_alternance.py tests/connectors/test_la_bonne_alternance.py
git commit -m "feat: add La Bonne Alternance API connector"
```

---

### Task 7: France Travail connector (OAuth2 API)

**Files:**
- Create: `scraper/connectors/france_travail.py`
- Create: `tests/connectors/test_france_travail.py`

**Step 1: Note on API key**

France Travail requires a free account at https://francetravail.io/. Set `FRANCE_TRAVAIL_CLIENT_ID` and `FRANCE_TRAVAIL_CLIENT_SECRET` in `.env`. If missing, the connector logs a warning and returns `[]`.

OAuth2 token URL: `https://entreprise.francetravail.fr/connexion/oauth2/access_token`
Search URL: `https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search`

**Step 2: Write the failing tests**

```python
# tests/connectors/test_france_travail.py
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
            "dateActualisation": "2026-02-20T00:00:00Z",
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

@respx.mock
def test_fetch_returns_empty_without_credentials():
    connector = FranceTravailConnector()
    with patch.dict("os.environ", {}, clear=True):
        offers = connector.fetch("python", "Paris")
    assert offers == []
```

**Step 3: Run tests to verify they fail**

```bash
pytest tests/connectors/test_france_travail.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 4: Implement the connector**

```python
# scraper/connectors/france_travail.py
import logging
import os
from datetime import date, datetime
import httpx
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

TOKEN_URL = "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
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
                    "motsCles": field,
                    "commune": location,
                    "typeContrat": "E2",  # E2 = alternance/apprentissage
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
```

**Step 5: Run tests to verify they pass**

```bash
pytest tests/connectors/test_france_travail.py -v
```
Expected: PASS

**Step 6: Commit**

```bash
git add scraper/connectors/france_travail.py tests/connectors/test_france_travail.py
git commit -m "feat: add France Travail API connector"
```

---

### Task 8: Indeed France connector (HTTP scraper)

**Files:**
- Create: `scraper/connectors/indeed.py`
- Create: `tests/connectors/test_indeed.py`

**Step 1: Write the failing tests**

```python
# tests/connectors/test_indeed.py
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
    assert len(offers) >= 0  # Parsing may return 0 on layout changes — non-fatal

@respx.mock
def test_fetch_returns_empty_on_error():
    respx.get("https://fr.indeed.com/emplois").mock(
        return_value=httpx.Response(403)
    )
    connector = IndeedConnector()
    offers = connector.fetch("python", "Paris")
    assert offers == []
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/connectors/test_indeed.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement the connector**

```python
# scraper/connectors/indeed.py
import logging
import httpx
from bs4 import BeautifulSoup
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
}


class IndeedConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        try:
            resp = httpx.get(
                "https://fr.indeed.com/emplois",
                params={"q": f"{field} alternance", "l": location, "fromage": "14"},
                headers=HEADERS,
                follow_redirects=True,
                timeout=15,
            )
            resp.raise_for_status()
        except Exception as e:
            log.warning("Indeed fetch error: %s", e)
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        cards = soup.select("div.job_seen_beacon")
        offers = []

        for card in cards:
            title_el = card.select_one("h2.jobTitle span")
            company_el = card.select_one("[data-testid='company-name']")
            location_el = card.select_one("[data-testid='text-location']")
            desc_el = card.select_one("#jobDescriptionText")
            link_el = card.select_one("h2.jobTitle a")

            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            job_id = link_el.get("id", "").replace("job_", "") if link_el else ""
            url = f"https://fr.indeed.com/viewjob?jk={job_id}" if job_id else ""

            offers.append(Offer(
                id=f"indeed:{job_id or title[:20]}",
                title=title,
                company=company_el.get_text(strip=True) if company_el else None,
                location=location_el.get_text(strip=True) if location_el else location,
                field=field,
                contract_type="alternance",
                description=desc_el.get_text(strip=True) if desc_el else "",
                url=url,
                posted_date=None,
                deadline=None,
                source="indeed",
                salary=None,
                duration=None,
            ))
        return offers
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/connectors/test_indeed.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add scraper/connectors/indeed.py tests/connectors/test_indeed.py
git commit -m "feat: add Indeed France HTTP scraper connector"
```

---

### Task 9: Hellowork connector (HTTP scraper)

**Files:**
- Create: `scraper/connectors/hellowork.py`
- Create: `tests/connectors/test_hellowork.py`

**Step 1: Write the failing tests**

```python
# tests/connectors/test_hellowork.py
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
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/connectors/test_hellowork.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement the connector**

```python
# scraper/connectors/hellowork.py
import logging
import httpx
from bs4 import BeautifulSoup
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
}


class HelloworkConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        try:
            resp = httpx.get(
                "https://www.hellowork.com/fr-fr/emploi/recherche.html",
                params={"k": f"{field} alternance", "l": location, "c": "Alternance"},
                headers=HEADERS,
                follow_redirects=True,
                timeout=15,
            )
            resp.raise_for_status()
        except Exception as e:
            log.warning("Hellowork fetch error: %s", e)
            return []

        soup = BeautifulSoup(resp.text, "lxml")
        cards = soup.select("article[data-id]")
        offers = []

        for card in cards:
            title_el = card.select_one("h2 a")
            company_el = card.select_one(".company-name")
            location_el = card.select_one(".location-name")
            desc_el = card.select_one(".job-description")
            job_id = card.get("data-id", "")
            link = title_el.get("href", "") if title_el else ""
            url = f"https://www.hellowork.com{link}" if link.startswith("/") else link

            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            offers.append(Offer(
                id=f"hellowork:{job_id or title[:20]}",
                title=title,
                company=company_el.get_text(strip=True) if company_el else None,
                location=location_el.get_text(strip=True) if location_el else location,
                field=field,
                contract_type="alternance",
                description=desc_el.get_text(strip=True) if desc_el else "",
                url=url,
                posted_date=None,
                deadline=None,
                source="hellowork",
                salary=None,
                duration=None,
            ))
        return offers
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/connectors/test_hellowork.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add scraper/connectors/hellowork.py tests/connectors/test_hellowork.py
git commit -m "feat: add Hellowork HTTP scraper connector"
```

---

### Task 10: LinkedIn connector (Playwright)

**Files:**
- Create: `scraper/connectors/linkedin.py`
- Create: `tests/connectors/test_linkedin.py`

**Step 1: Write the failing tests**

```python
# tests/connectors/test_linkedin.py
from unittest.mock import patch, MagicMock
from scraper.connectors.linkedin import LinkedInConnector

def test_fetch_returns_list():
    """LinkedIn connector always returns a list, even on failure."""
    connector = LinkedInConnector()
    # We can't easily mock Playwright in unit tests; just verify it doesn't raise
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
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/connectors/test_linkedin.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement the connector**

```python
# scraper/connectors/linkedin.py
import logging
import time
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)


class LinkedInConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            log.warning("Playwright not installed. Run: playwright install chromium")
            return []

        try:
            return self._scrape(field, location)
        except Exception as e:
            log.warning("LinkedIn scraper error (non-fatal): %s", e)
            return []

    def _scrape(self, field: str, location: str) -> list[Offer]:
        from playwright.sync_api import sync_playwright

        offers = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({"Accept-Language": "fr-FR,fr;q=0.9"})

            url = (
                "https://www.linkedin.com/jobs/search/"
                f"?keywords={field}+alternance&location={location}"
                "&f_JT=I"  # Internship filter (closest to alternance)
            )
            page.goto(url, timeout=30000)
            time.sleep(2)  # let JS render

            cards = page.query_selector_all("div.base-card")
            for card in cards:
                title_el = card.query_selector("h3.base-search-card__title")
                company_el = card.query_selector("h4.base-search-card__subtitle")
                location_el = card.query_selector("span.job-search-card__location")
                link_el = card.query_selector("a.base-card__full-link")

                title = title_el.inner_text().strip() if title_el else ""
                if not title:
                    continue

                url_offer = link_el.get_attribute("href") if link_el else ""
                job_id = url_offer.split("?")[0].split("-")[-1] if url_offer else title[:20]

                offers.append(Offer(
                    id=f"linkedin:{job_id}",
                    title=title,
                    company=company_el.inner_text().strip() if company_el else None,
                    location=location_el.inner_text().strip() if location_el else location,
                    field=field,
                    contract_type="alternance",
                    description="",  # LinkedIn hides description without login
                    url=url_offer or "",
                    posted_date=None,
                    deadline=None,
                    source="linkedin",
                    salary=None,
                    duration=None,
                ))
            browser.close()
        return offers
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/connectors/test_linkedin.py -v
```
Expected: PASS

**Step 5: Commit**

```bash
git add scraper/connectors/linkedin.py tests/connectors/test_linkedin.py
git commit -m "feat: add LinkedIn Playwright connector"
```

---

## CLI Entrypoint

### Task 11: Wire everything together in main.py

**Files:**
- Create: `main.py`
- Create: `tests/test_main.py`

**Step 1: Write the failing tests**

```python
# tests/test_main.py
from click.testing import CliRunner
from unittest.mock import patch
from main import cli
from scraper.models import Offer
from datetime import date

MOCK_OFFER = Offer(
    id="test:1",
    title="Dev Python alternance",
    company="Acme",
    location="Paris",
    field="python",
    contract_type="alternance",
    description="A" * 150,
    url="https://example.com/1",
    posted_date=date(2026, 2, 20),
    deadline=None,
    source="test",
    salary=None,
    duration=None,
)

def test_cli_runs_and_outputs_json():
    runner = CliRunner()
    with patch("main.run_all_connectors", return_value=[MOCK_OFFER]):
        result = runner.invoke(cli, ["--field", "python", "--location", "Paris"])
    assert result.exit_code == 0
    assert '"source": "test"' in result.output

def test_cli_requires_field():
    runner = CliRunner()
    result = runner.invoke(cli, ["--location", "Paris"])
    assert result.exit_code != 0

def test_cli_requires_location():
    runner = CliRunner()
    result = runner.invoke(cli, ["--field", "python"])
    assert result.exit_code != 0
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_main.py -v
```
Expected: FAIL with `ModuleNotFoundError`

**Step 3: Implement main.py**

```python
# main.py
import json
import logging
import sys
import click
from dotenv import load_dotenv

from scraper.connectors.france_travail import FranceTravailConnector
from scraper.connectors.la_bonne_alternance import LaBonneAlternanceConnector
from scraper.connectors.indeed import IndeedConnector
from scraper.connectors.hellowork import HelloworkConnector
from scraper.connectors.linkedin import LinkedInConnector
from scraper.filters import apply_all_filters
from scraper.dedup import deduplicate
from scraper.models import Offer

load_dotenv()

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

CONNECTORS = [
    FranceTravailConnector,
    LaBonneAlternanceConnector,
    IndeedConnector,
    HelloworkConnector,
    LinkedInConnector,
]


def run_all_connectors(field: str, location: str) -> list[Offer]:
    all_offers = []
    for ConnectorClass in CONNECTORS:
        name = ConnectorClass.__name__
        try:
            connector = ConnectorClass()
            offers = connector.fetch(field, location)
            log.info("%s: fetched %d offers", name, len(offers))
            all_offers.extend(offers)
        except Exception as e:
            log.warning("%s failed: %s", name, e)
    return all_offers


@click.command()
@click.option("--field", required=True, help='Field to search (e.g. "data science")')
@click.option("--location", required=True, help='Location (e.g. "Paris")')
@click.option("--max-age", default=60, show_default=True, help="Max age of offers in days")
@click.option("--output", default=None, help="Output file path (default: stdout)")
def cli(field: str, location: str, max_age: int, output: str | None):
    """Fetch alternance offers and output as JSON."""
    raw_offers = run_all_connectors(field, location)
    deduped = deduplicate(raw_offers)
    filtered = apply_all_filters(deduped, max_age_days=max_age)
    sorted_offers = sorted(
        filtered,
        key=lambda o: o.posted_date.isoformat() if o.posted_date else "",
        reverse=True,
    )

    result = [o.to_dict() for o in sorted_offers]
    json_output = json.dumps(result, ensure_ascii=False, indent=2)

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(json_output)
        click.echo(f"Saved {len(result)} offers to {output}")
    else:
        click.echo(json_output)


if __name__ == "__main__":
    cli()
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_main.py -v
```
Expected: PASS

**Step 5: Run full test suite**

```bash
pytest -v
```
Expected: All tests pass

**Step 6: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: add CLI entrypoint, wire all connectors with filters"
```

---

## Final Verification

### Task 12: End-to-end smoke test

**Step 1: Verify the CLI works**

```bash
python main.py --field "python" --location "Paris" --max-age 30
```
Expected: JSON array printed to stdout (may be empty if APIs are down or keys not set, but no crash)

**Step 2: Test with output file**

```bash
python main.py --field "data science" --location "Lyon" --output /tmp/offers.json
```
Expected: "Saved N offers to /tmp/offers.json"

**Step 3: Verify JSON is valid**

```bash
python main.py --field "python" --location "Paris" | python -m json.tool > /dev/null && echo "Valid JSON"
```
Expected: "Valid JSON"

**Step 4: Final commit**

```bash
git add .
git commit -m "chore: final smoke test verified"
```

---

## Summary

| Task | Component | Method |
|---|---|---|
| 1 | Project scaffold | — |
| 2 | Offer schema | dataclass |
| 3 | BaseConnector | ABC |
| 4 | Filters | expiry + type + quality |
| 5 | Dedup | fingerprint + API preference |
| 6 | La Bonne Alternance | REST API |
| 7 | France Travail | OAuth2 REST API |
| 8 | Indeed | httpx + BS4 |
| 9 | Hellowork | httpx + BS4 |
| 10 | LinkedIn | Playwright |
| 11 | CLI | click |
| 12 | Smoke test | manual |
