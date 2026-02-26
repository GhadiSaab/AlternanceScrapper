# Alternance Scraper — Design Document

**Date:** 2026-02-26
**Status:** Approved

---

## Overview

A Python CLI tool that scrapes alternance (apprenticeship/work-study) job offers from multiple French job boards, filters out expired/spam/duplicate offers, and outputs a clean JSON array.

**Usage:**
```bash
python main.py --field "data science" --location "Paris"
python main.py --field "développeur web" --location "Lyon" --max-age 30 --output results.json
```

---

## Architecture

```
alternance-scraper/
├── scraper/
│   ├── __init__.py
│   ├── connectors/
│   │   ├── base.py                    # Abstract BaseConnector
│   │   ├── france_travail.py          # Official REST API (francetravail.io)
│   │   ├── la_bonne_alternance.py     # Official REST API (no key needed)
│   │   ├── indeed.py                  # httpx + BeautifulSoup scraper
│   │   ├── hellowork.py               # httpx + BeautifulSoup scraper
│   │   └── linkedin.py                # Playwright (JS-rendered public search)
│   ├── filters.py                     # Spam/validity filtering pipeline
│   ├── dedup.py                       # Deduplication logic
│   └── models.py                      # Offer dataclass (unified schema)
├── docs/
│   └── plans/
│       └── 2026-02-26-alternance-scraper-design.md
├── main.py                            # CLI entrypoint
└── requirements.txt
```

**Data flow:**
```
Each connector fetches & normalizes offers
        ↓
All results merged into a single list
        ↓
Deduplication filter
        ↓
Validity/spam filter pipeline
        ↓
Sort by posted_date descending
        ↓
Output as JSON
```

---

## Unified Offer Schema

Every connector normalizes its output to this dataclass:

```python
@dataclass
class Offer:
    id: str              # "source:unique_id" e.g. "france_travail:ABC123"
    title: str
    company: str | None
    location: str
    field: str           # the search field used
    contract_type: str   # "alternance" | "apprentissage" | "contrat pro"
    description: str
    url: str
    posted_date: date | None
    deadline: date | None
    source: str          # "france_travail" | "la_bonne_alternance" | "indeed" | etc.
    salary: str | None
    duration: str | None # e.g. "2 ans"
```

---

## Connector Strategy

| Source | Method | Notes |
|---|---|---|
| France Travail | REST API | Free API key required (francetravail.io), structured JSON, very reliable |
| La Bonne Alternance | REST API | Public API, no key needed, dedicated to alternance |
| Indeed France | httpx + BeautifulSoup | Scrapes search result pages, no JS needed |
| Hellowork | httpx + BeautifulSoup | Similar to Indeed |
| LinkedIn | Playwright | JS-heavy; scrapes public search results only (no login). Logs warning and continues if blocked. |

---

## Filtering Pipeline

Applied sequentially after merging all results:

1. **Expiry filter** — drops offers where `deadline < today`, or where `posted_date` is older than `--max-age` days (default: 60) and no deadline is given.

2. **Contract type filter** — drops offers that don't contain alternance/apprentissage/contrat pro in title, contract_type field, or description. Catches regular CDI/CDD that slip through keyword matching.

3. **Quality filter** — drops offers with:
   - No company name AND no description
   - Description under 100 characters
   - Title that looks like a placeholder (e.g. "Offre d'emploi 1234")

4. **Dedup filter** — fingerprints each offer as `(normalized_company, normalized_title, location)`. Keeps only the first occurrence, preferring API-sourced offers over scraped ones.

---

## Error Handling

- Each connector runs independently; if one fails it logs a warning and the others continue.
- LinkedIn is expected to occasionally fail — this is non-fatal.
- France Travail API key missing → connector skips with a clear error message pointing to francetravail.io.
- Network timeouts → logged, connector skipped.

---

## Dependencies

- `httpx` — async HTTP client
- `beautifulsoup4` — HTML parsing
- `playwright` — browser automation (LinkedIn)
- `python-dotenv` — API key management (.env file)
- `click` — CLI argument parsing
