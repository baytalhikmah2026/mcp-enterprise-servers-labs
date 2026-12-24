"""Fill the hospital's server with an invented study. It forgets everything when it stops, so run this after every start.

Run from the project folder:  uv run python scripts/load_trial.py
"""
import hashlib

import httpx2

from larkspur.settings import Settings

STUDY = "qb17-301"
ARMS = ("QB-17", "placebo")
LOINC, UCUM = "http://loinc.org", "http://unitsofmeasure.org"
VISITS = ("2026-06-02", "2026-07-01", "2026-08-03")


def code(number: str, name: str) -> dict:
    return {"coding": [{"system": LOINC, "code": number, "display": name}]}


def amount(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit, "system": UCUM, "code": unit}


def person(number: int) -> list[dict]:
    """Everything about one person in the study: who they are, in which group they are, and what was measured."""
    subject = f"{STUDY}-{number:03}"
    patient = {"reference": f"Patient/{subject}"}
    group = ARMS[hashlib.sha256(subject.encode()).digest()[0] % 2]  # looks like a coin, and always falls the same way
    things = [
        {"resourceType": "Patient", "id": subject, "gender": ("female", "male")[number % 3 == 0],
         "birthDate": str(1950 + number * 11 % 45), "name": [{"text": f"Practice Person {number}"}]},
        {"resourceType": "ResearchSubject", "id": subject, "study": {"reference": f"ResearchStudy/{STUDY}"},
         "status": "withdrawn" if number in (4, 9) else "on-study", "individual": patient,
         "assignedArm": group, "actualArm": group},  # nobody in the study may know this: neither patients nor doctors
    ]
    for visit, day in enumerate(VISITS):
        about = {"resourceType": "Observation", "status": "final", "subject": patient, "effectiveDateTime": day}
        pulse, upper = 68 + (number * 5 + visit * 3) % 17, 118 + (number * 7 + visit * 4) % 23
        things += [
            about | {"id": f"{subject}-pulse-{visit}", "code": code("8867-4", "Heart rate"),
                     "valueQuantity": amount(pulse, "/min")},
            about | {"id": f"{subject}-pressure-{visit}", "code": code("85354-9", "Blood pressure panel"), "component": [
                {"code": code("8480-6", "Systolic blood pressure"), "valueQuantity": amount(upper, "mm[Hg]")},
                {"code": code("8462-4", "Diastolic blood pressure"), "valueQuantity": amount(upper - 43, "mm[Hg]")}]},
        ]
    return things


study = {"resourceType": "ResearchStudy", "id": STUDY, "status": "active", "title": "QB-17 against placebo (invented)"}
things = [study, *(thing for number in range(1, 25) for thing in person(number))]
# PUT with our own ID: the first time it's new, the second time it's the same again. So running this twice does no harm.
bundle = {"resourceType": "Bundle", "type": "transaction", "entry": [
    {"resource": one, "request": {"method": "PUT", "url": f"{one['resourceType']}/{one['id']}"}} for one in things
]}
answer = httpx2.post(Settings().fhir_url, json=bundle, headers={"Content-Type": "application/fhir+json"}, timeout=60)
answer.raise_for_status()
print(f"{len(answer.json()['entry'])} pieces are in: 1 study, 24 people, their groups and their measurements")
