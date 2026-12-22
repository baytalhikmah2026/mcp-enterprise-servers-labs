"""Turn the headline table of a Q3 summary into checked figures."""
import re

from larkspur.schemas import Figure, KeyFigures

CURRENCY = re.compile(r"^## Headline figures \((\w+) million\)$", re.MULTILINE)
ROW = re.compile(r"^\| (?!Item)([A-Z][^|]*?) \| ([^|]+?) \| ([^|]+?) \|$", re.MULTILINE)


def read_figures(company: str, source: str, text: str) -> KeyFigures:
    """Raise ValueError if the table holds anything but numbers (pydantic's ValidationError is one)."""
    currency = CURRENCY.search(text)
    figures = []
    for item, q3, q2 in ROW.findall(text):
        new, old = float(q3), float(q2)
        change = round((new - old) / old * 100, 1)
        figures.append(Figure(item=item, q3=new, q2=old, change_from_q2_percent=change))
    return KeyFigures(
        company=company, currency=currency.group(1) if currency else "", source=source, figures=figures
    )
