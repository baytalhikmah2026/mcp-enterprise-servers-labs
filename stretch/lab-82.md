# Lab 82, Stretch Challenge: who has a high heart rate?

In `src/larkspur/stores/fhir.py`, below `of_study`:

```python
    async def above(self, study: str, limit: int) -> list[str]:
        """The numbers of the people whose heart rate was above the limit at one visit or more."""
        members = self.search("ResearchSubject", "individual", study=f"ResearchStudy/{study}")
        people = {member["individual"]["reference"] async for member in members}
        return sorted({
            seen.subject.reference.removeprefix("Patient/")
            async for seen in self.measured("heart rate")
            if seen.subject.reference in people and seen.valueQuantity and seen.valueQuantity.value > limit
        })
```

In `src/larkspur/servers/fhir_trials.py`, below `person_vital_signs`:

```python
    @mcp.tool(annotations=READ_ONLY)
    async def people_above(
        study: Study, limit: Annotated[int, Field(ge=40, le=200, description="beats per minute")]
    ) -> list[str]:
        """Whose heart rate was above a limit? Only their numbers in the study. Only for the study team."""
        async with hospital():
            return await store.above(study, limit)
```

And in `policies/data.json`, one line under `"tools"` and one under `"touches"`:

```json
    "people_above": "study team",
```

```json
    "people_above": "fhir://studies/{study}",
```

```bash
scripts/policy.sh reload
LARKSPUR_SIDE=quillon LARKSPUR_ROLES=quillon-staff uv run python scripts/call_tool.py --server larkspur-fhir-trials people_above study=qb17-301 limit=82
```

**Why do we search the measurements only once, and not person by person?** With 24 people, nobody would notice. With 3,000 people, it would be 3,000 questions to a hospital that has other things to do.
