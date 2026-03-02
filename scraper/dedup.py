import re
from scraper.models import Offer

API_SOURCES = {"france_travail", "la_bonne_alternance"}


def _normalize(text: str | None) -> str:
    if not text:
        return ""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


def _fingerprint(offer: Offer) -> str:
    return "|".join([
        _normalize(offer.title),
        _normalize(offer.company),
        _normalize(offer.location),
    ])


def deduplicate(offers: list[Offer]) -> list[Offer]:
    sorted_offers = sorted(offers, key=lambda o: (0 if o.source in API_SOURCES else 1))
    seen: dict[str, Offer] = {}
    for offer in sorted_offers:
        fp = _fingerprint(offer)
        if fp not in seen:
            seen[fp] = offer
    return list(seen.values())
