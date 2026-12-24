"""Questions to a FHIR server, the kind that hospitals use. We ask for a few fields, and we keep even fewer."""
import statistics
from collections import Counter, defaultdict
from collections.abc import AsyncIterator
from decimal import Decimal

import httpx2
from fhir.resources.R4B.observation import Observation
from pydantic import BaseModel, Field

from larkspur.settings import Settings

PAGES = 20  # more than that, and the question was too big
SIGNS = {"heart rate": "8867-4", "blood pressure": "85354-9"}  # the numbers from LOINC, the same all over the world


class Reading(BaseModel):
    """What was measured at one visit. The visit has a number instead of a date."""

    visit: int
    name: str
    value: str = Field(description="exact, as it was written down")
    unit: str


def readings(visit: int, seen: Observation) -> list[Reading]:
    """One number, or several: a blood pressure has two, and they lie one drawer further down."""
    if seen.valueQuantity:
        return [Reading(visit=visit, name=seen.code.coding[0].display, value=str(seen.valueQuantity.value),
                        unit=seen.valueQuantity.unit)]
    return [
        Reading(visit=visit, name=part.code.coding[0].display, value=str(part.valueQuantity.value), unit=part.valueQuantity.unit)
        for part in seen.component or [] if part.valueQuantity
    ]


class FhirStore:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self.http = httpx2.AsyncClient(transport=transport, timeout=10, headers={"Accept": "application/fhir+json"})
        self.address = settings.fhir_url

    async def search(self, kind: str, fields: str, **where: str) -> AsyncIterator[dict]:
        """All results of a search, page by page. The server decides how many fit on a page."""
        question = httpx2.QueryParams(where | {"_elements": fields, "_count": "50"})
        path = f"/{kind}"
        for _ in range(PAGES):
            answer = await self.http.get(self.address + path, params=question)
            answer.raise_for_status()
            page = answer.json()
            for entry in page.get("entry", []):
                yield entry["resource"]
            following = [link["url"] for link in page.get("link", []) if link["relation"] == "next"]
            if not following:
                return
            path, question = "", httpx2.URL(following[0]).params  # always back to our own address, whatever the link says
        raise ValueError(f"more than {PAGES} pages")

    async def study(self, study: str) -> tuple[str, Counter[str]] | None:
        """The title, and how many people have which status. Their group is not even asked for."""
        answer = await self.http.get(f"{self.address}/ResearchStudy/{study}")
        if answer.status_code in (404, 410):
            return None
        answer.raise_for_status()
        people = self.search("ResearchSubject", "status", study=f"ResearchStudy/{study}")
        return answer.json()["title"], Counter([person["status"] async for person in people])

    async def measured(self, sign: str, **where: str) -> AsyncIterator[Observation]:
        """One kind of measurement, the oldest first, checked against the standard."""
        fields = "status,code,subject,effectiveDateTime,valueQuantity,component"
        async for one in self.search("Observation", fields, code=f"http://loinc.org|{SIGNS[sign]}", _sort="date", **where):
            yield Observation.model_validate(one)

    async def of_person(self, person: str, sign: str) -> list[Reading]:
        found = [seen async for seen in self.measured(sign, subject=f"Patient/{person}")]
        return [one for visit, seen in enumerate(found, 1) for one in readings(visit, seen)]

    async def of_study(self, study: str, sign: str) -> list[tuple[Reading, int]]:
        """The middle value of everybody for each visit, and how many people it stands for."""
        members = self.search("ResearchSubject", "individual", study=f"ResearchStudy/{study}")
        people = {member["individual"]["reference"] async for member in members}
        visits, values = Counter(), defaultdict(list)
        async for seen in self.measured(sign):
            if (person := seen.subject.reference) in people:
                visits[person] += 1  # the first one we see of somebody is their first visit
                for one in readings(visits[person], seen):
                    values[one.visit, one.name, one.unit].append(Decimal(one.value))
        return [
            (Reading(visit=visit, name=name, value=str(statistics.median(numbers)), unit=unit), len(numbers))
            for (visit, name, unit), numbers in sorted(values.items())
        ]

    async def close(self) -> None:
        await self.http.aclose()
