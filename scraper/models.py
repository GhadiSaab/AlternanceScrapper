from dataclasses import dataclass, asdict
from datetime import date


@dataclass
class Offer:
    id: str
    title: str
    company: str | None
    location: str
    field: str
    contract_type: str
    description: str
    url: str
    posted_date: date | None
    deadline: date | None
    source: str
    salary: str | None
    duration: str | None

    def to_dict(self) -> dict:
        d = asdict(self)
        # Convert date objects to ISO strings for JSON serialization
        if d["posted_date"] is not None:
            d["posted_date"] = d["posted_date"].isoformat()
        if d["deadline"] is not None:
            d["deadline"] = d["deadline"].isoformat()
        return d
