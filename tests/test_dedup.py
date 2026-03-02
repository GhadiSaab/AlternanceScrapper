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
    result = deduplicate([scraped, api])
    assert len(result) == 1
    assert result[0].source == "france_travail"

def test_dedup_normalizes_company_name():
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
