"""The shapes the data room accepts and returns. A value that does not fit its shape never gets through."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field

DOCUMENT_PATTERN = r"^(quillon|halvenwick|shared)/[a-z0-9-]+/[a-z0-9-]+$"
DocumentName = Annotated[
    str,
    Field(
        pattern=DOCUMENT_PATTERN,
        description="company/section/document, as list_documents shows it",
    ),
]
Company = Annotated[Literal["quillon", "halvenwick"], Field(description="which company to look up")]


class Figure(BaseModel):
    """One line of a company's figures, with the change worked out."""

    item: str = Field(description="what is measured, for example Revenue")
    q3: float = Field(description="value in Q3")
    q2: float = Field(description="value in Q2")
    change_from_q2_percent: float = Field(description="change from Q2 to Q3 in percent; negative means it fell")


class KeyFigures(BaseModel):
    """A company's Q3 headline figures."""

    company: Company
    currency: Literal["EUR", "USD"]
    unit: Literal["million"] = "million"
    source: DocumentName
    figures: list[Figure] = Field(min_length=1)


class DocumentStats(BaseModel):
    """The shape of one document: its length and its headings."""

    document: DocumentName
    words: int
    lines: int
    sections: list[str] = Field(description="the headings, in order")


class Hit(BaseModel):
    """One line that mentions what was searched for."""

    document: DocumentName
    line: int = Field(description="line number in that document")
    text: str = Field(description="the line itself")


class SearchPage(BaseModel):
    """One page of search hits."""

    hits: list[Hit]
    total: int = Field(description="how many hits there are in all")
    next_cursor: str | None = Field(
        default=None, description="there is more: call again with the same query and this cursor"
    )
