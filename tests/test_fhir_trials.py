"""Study data: several pages, two drawers, small groups, and nothing about who got the drug."""
import httpx2
import pytest
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.servers.fhir_trials import build_server
from larkspur.stores.fhir import FhirStore

ELSEWHERE = "http://evil.example/fhir?_getpages=2"  # a link that leads away from the hospital


def member(number: int, status: str = "on-study") -> dict:
    return {"resourceType": "ResearchSubject", "id": f"qb17-301-{number:03}", "status": status, "assignedArm": "placebo",
            "individual": {"reference": f"Patient/qb17-301-{number:03}"}}


def pressure(number: int, upper: int) -> dict:
    def part(name: str, value: int) -> dict:
        return {"code": {"coding": [{"display": name}]}, "valueQuantity": {"value": value, "unit": "mm[Hg]"}}

    return {"resourceType": "Observation", "status": "final", "subject": {"reference": f"Patient/qb17-301-{number:03}"},
            "effectiveDateTime": "2026-06-02", "code": {"coding": [{"display": "Blood pressure panel"}]},
            "component": [part("Systolic", upper), part("Diastolic", upper - 43)]}


def page(*things: dict, following: str = "") -> httpx2.Response:
    links = [{"relation": "next", "url": following}] if following else []
    return httpx2.Response(200, json={"resourceType": "Bundle", "link": links, "entry": [{"resource": one} for one in things]})


@pytest.fixture
async def trials(settings):
    asked = []

    def hospital(request: httpx2.Request) -> httpx2.Response:
        asked.append(request.url)
        if "ResearchStudy/" in request.url.path:
            return httpx2.Response(200, json={"title": "QB-17 against placebo"} if request.url.path.endswith("301") else {})
        if request.url.path.endswith("ResearchSubject"):
            return page(*(member(n) for n in range(1, 6)), following=ELSEWHERE)
        if "_getpages" in str(request.url):
            return page(member(6), member(7, "withdrawn"))
        return page(*(pressure(n, 118 + n) for n in range(1, 6)))

    async with Client(build_server(settings, store=FhirStore(settings, httpx2.MockTransport(hospital)))) as client:
        client.asked = asked
        yield client


@pytest.mark.anyio
async def test_all_pages_count_and_small_groups_have_no_number(trials):
    groups = (await trials.call_tool("study_overview", {"study": "qb17-301"})).structured_content["groups"]
    assert groups == [{"status": "on-study", "people": "6"}, {"status": "withdrawn", "people": "fewer than 5"}]
    assert {address.host for address in trials.asked} == {"localhost"}  # we never follow a link out of the house


@pytest.mark.anyio
async def test_a_blood_pressure_has_two_numbers(trials):
    found = (await trials.call_tool("study_vital_signs", {"study": "qb17-301", "sign": "blood pressure"})).structured_content
    assert [(one["name"], one["value"], one["people"]) for one in found["result"]] == [("Diastolic", "78", 5), ("Systolic", "121", 5)]


@pytest.mark.anyio
async def test_nobody_learns_who_got_the_drug(trials):
    answers = [await trials.call_tool("study_overview", {"study": "qb17-301"}), await trials.list_tools()]
    assert not [one for one in answers if "placebo" in str(one).replace("QB-17 against placebo", "")]
    assert all("Arm" not in str(address) for address in trials.asked)


@pytest.mark.anyio
@pytest.mark.parametrize(("side", "roles", "word"), [
    ("advisor", "advisor-lead", "your role doesn't include"), ("halvenwick", "halvenwick-staff", "")])
async def test_single_people_are_only_for_the_study_team(settings, side, roles, word):
    settings.side, settings.roles = side, roles
    async with Client(build_server(settings)) as client:
        person = await client.call_tool("person_vital_signs", {"person": "qb17-301-007", "sign": "heart rate"})
        study = await client.call_tool("study_overview", {"study": "qb17-301"}) if side == "halvenwick" else person
    assert person.is_error and study.is_error and word in result_text(person)
