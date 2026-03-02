import logging
import time
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None  # type: ignore[assignment]


class LinkedInConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        if sync_playwright is None:
            log.warning("Playwright not installed. Run: playwright install chromium")
            return []

        try:
            return self._scrape(field, location)
        except Exception as e:
            log.warning("LinkedIn scraper error (non-fatal): %s", e)
            return []

    def _scrape(self, field: str, location: str) -> list[Offer]:
        offers = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({"Accept-Language": "fr-FR,fr;q=0.9"})

            url = (
                "https://www.linkedin.com/jobs/search/"
                f"?keywords={field}+alternance&location={location}"
                "&f_JT=I"
            )
            page.goto(url, timeout=30000)
            time.sleep(2)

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
                    description="",
                    url=url_offer or "",
                    posted_date=None,
                    deadline=None,
                    source="linkedin",
                    salary=None,
                    duration=None,
                ))
            browser.close()
        return offers
