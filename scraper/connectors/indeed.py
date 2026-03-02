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


class IndeedConnector(BaseConnector):
    def fetch(self, field: str, location: str) -> list[Offer]:
        if sync_playwright is None:
            log.warning("Playwright not installed. Run: playwright install chromium")
            return []
        try:
            return self._scrape(field, location)
        except Exception as e:
            log.warning("Indeed scraper error: %s", e)
            return []

    def _scrape(self, field: str, location: str) -> list[Offer]:
        offers = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({"Accept-Language": "fr-FR,fr;q=0.9"})
            page.goto(
                f"https://fr.indeed.com/emplois?q={field}+alternance&l={location}&fromage=14",
                timeout=30000,
            )
            time.sleep(3)

            cards = page.query_selector_all("div.job_seen_beacon")
            for card in cards:
                title_el = card.query_selector("h2.jobTitle span")
                company_el = card.query_selector("[data-testid='company-name']")
                location_el = card.query_selector("[data-testid='text-location']")
                link_el = card.query_selector("h2.jobTitle a")

                title = title_el.inner_text().strip() if title_el else ""
                if not title:
                    continue

                job_id = link_el.get_attribute("id", "").replace("job_", "") if link_el else ""
                url = f"https://fr.indeed.com/viewjob?jk={job_id}" if job_id else ""

                offers.append(Offer(
                    id=f"indeed:{job_id or title[:20]}",
                    title=title,
                    company=company_el.inner_text().strip() if company_el else None,
                    location=location_el.inner_text().strip() if location_el else location,
                    field=field,
                    contract_type="alternance",
                    description="",
                    url=url,
                    posted_date=None,
                    deadline=None,
                    source="indeed",
                    salary=None,
                    duration=None,
                ))
            browser.close()
        return offers
