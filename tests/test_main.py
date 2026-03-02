from click.testing import CliRunner
from unittest.mock import patch
from main import cli
from scraper.models import Offer
from datetime import date

MOCK_OFFER = Offer(
    id="test:1",
    title="Dev Python alternance",
    company="Acme",
    location="Paris",
    field="python",
    contract_type="alternance",
    description="A" * 150,
    url="https://example.com/1",
    posted_date=date(2026, 2, 20),
    deadline=None,
    source="test",
    salary=None,
    duration=None,
)

def test_cli_runs_and_outputs_json():
    runner = CliRunner()
    with patch("main.run_all_connectors", return_value=[MOCK_OFFER]):
        result = runner.invoke(cli, ["--field", "python", "--location", "Paris"])
    assert result.exit_code == 0
    assert '"source": "test"' in result.output

def test_cli_requires_field():
    runner = CliRunner()
    result = runner.invoke(cli, ["--location", "Paris"])
    assert result.exit_code != 0

def test_cli_requires_location():
    runner = CliRunner()
    result = runner.invoke(cli, ["--field", "python"])
    assert result.exit_code != 0
