import json
import logging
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

from pathlib import Path
# Load .env: cwd first, then project dir, then ~/.env
load_dotenv()
load_dotenv(Path(__file__).parent.parent / ".env")
load_dotenv(Path.home() / ".env")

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


def main():
    cli()
