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
