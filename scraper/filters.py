import re
from datetime import date
from scraper.models import Offer

ALTERNANCE_KEYWORDS = {"alternance", "apprentissage", "contrat pro", "contrat de professionnalisation"}
PLACEHOLDER_PATTERN = re.compile(r"offre\s+d.emploi\s+\d+", re.IGNORECASE)


def filter_expired(offers: list[Offer], max_age_days: int = 60) -> list[Offer]:
    today = date.today()
    result = []
    for offer in offers:
        if offer.deadline is not None:
            if offer.deadline >= today:
                result.append(offer)
            continue
        if offer.posted_date is None:
            result.append(offer)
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
        if not offer.company and not offer.description:
            continue
        if len(offer.description or "") < 100:
            continue
        if PLACEHOLDER_PATTERN.search(offer.title or ""):
            continue
        result.append(offer)
    return result


def apply_all_filters(offers: list[Offer], max_age_days: int = 60) -> list[Offer]:
    offers = filter_expired(offers, max_age_days)
    offers = filter_non_alternance(offers)
    offers = filter_low_quality(offers)
    return offers
