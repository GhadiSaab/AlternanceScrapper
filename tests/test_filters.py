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
        description="Description longue de plus de cent caractères pour passer le filtre qualité minimum requis ici okok.",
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
        posted_date=TODAY - timedelta(days=90),
        deadline=TODAY + timedelta(days=10),
    )
    assert filter_expired([offer], max_age_days=60) == [offer]

def test_filter_expired_keeps_offer_with_no_date_info():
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
