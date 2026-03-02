import logging
import re
import time
from scraper.connectors.base import BaseConnector
from scraper.models import Offer

log = logging.getLogger(__name__)

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None  # type: ignore[assignment]


class HelloworkConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        if sync_playwright is None:
            log.warning("Playwright not installed. Run: playwright install chromium")
            return []
        try:
            return self._scrape(field, location)
        except Exception as e:
            log.warning("Hellowork scraper error: %s", e)
            return []

    def _scrape(self, field: str, location: str) -> list[Offer]:
        offers = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({"Accept-Language": "fr-FR,fr;q=0.9"})
            page.goto(
                f"https://www.hellowork.com/fr-fr/emploi/recherche.html"
                f"?k={field}+alternance&l={location}&c=Alternance",
                timeout=30000,
            )
            time.sleep(4)

            cards = page.query_selector_all(".tw-group.tw-h-full")
            for card in cards:
                title_input = card.query_selector('input[name="title"]')
                company_input = card.query_selector('input[name="company"]')
                offer_id_input = card.query_selector('input[name="offerId"]')
                link = card.query_selector('a[href*="/emplois/"]')

                if not title_input:
                    continue

                title = title_input.get_attribute("value") or ""
                if not title:
                    continue

                company = company_input.get_attribute("value") if company_input else None
                offer_id = offer_id_input.get_attribute("value") if offer_id_input else ""
                href = link.get_attribute("href") if link else ""
                url = f"https://www.hellowork.com{href}" if href.startswith("/") else href

                # Extract location from aria-label: "Voir offre de TITLE à LOCATION, chez ..."
                aria = link.get_attribute("aria-label") if link else ""
                location_match = re.search(r" à ([^,]+),", aria)
                loc = location_match.group(1).strip() if location_match else location

                offers.append(Offer(
                    id=f"hellowork:{offer_id or title[:20]}",
                    title=title,
                    company=company,
                    location=loc,
                    field=field,
                    contract_type="alternance",
                    description="",
                    url=url,
                    posted_date=None,
                    deadline=None,
                    source="hellowork",
                    salary=None,
                    duration=None,
                ))
            browser.close()
        return offers
