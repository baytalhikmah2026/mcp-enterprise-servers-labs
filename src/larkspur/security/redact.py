"""Covers personal data in answers, on their way out. The data itself stays as it is.

Patterns look for e-mail addresses, phone and account numbers in every answer: they are cheap, and they don't guess.
Names have no pattern. A small language model looks for them, and only in places that are labelled "personal".
"""
import json
import logging
import re
from functools import cache
from typing import Any

from mcp.types import CallToolResult, InputRequiredResult, ReadResourceResult, TextContent

PATTERNS = {
    "EMAIL": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "PHONE": re.compile(r"\+\d{1,3}(?:[ /()-]{0,2}\d){7,13}\b"),
    "ACCOUNT": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?\b"),
}
OUR_NUMBERS = r"P-[0-9a-f]{4}|HV-\d{4}"  # the model takes some of them for people; they have to stay
FIELDS = {"name": "PERSON", "email": "EMAIL", "phone": "PHONE"}  # in a row about a person, the field says what it is


def cover(kind: str, value: str, how: str) -> str:
    """One piece of personal data: gone ("hide"), or just enough of it to recognise ("mask")."""
    if how == "hide":
        return f"<{kind}>"
    if kind == "PERSON":
        return " ".join(f"{word[0]}." for word in value.split())
    if kind == "EMAIL":
        return f"{value[0]}***@{value.split('@')[1]}"
    return f"{value[:3]}***{value[-2:]}"


def by_pattern(text: str, how: str) -> str:
    for kind, pattern in PATTERNS.items():
        text = pattern.sub(lambda found, kind=kind: cover(kind, found[0], how), text)
    return text


@cache
def reader():
    """Presidio with its small English model. Loading takes a few seconds, so it happens once, when it's needed."""
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider

    logging.getLogger("presidio-analyzer").setLevel(logging.ERROR)  # it likes to talk about languages we don't use
    model = {"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}
    return AnalyzerEngine(nlp_engine=NlpEngineProvider(nlp_configuration=model).create_engine())


def by_reading(text: str, how: str) -> str:
    """Names in running text: those that the letter's first lines give away, and those that the model finds."""
    from presidio_analyzer import RecognizerResult
    from presidio_anonymizer import AnonymizerEngine
    from presidio_anonymizer.entities import OperatorConfig

    found = reader().analyze(
        text, language="en", entities=["PERSON"], allow_list=[OUR_NUMBERS], allow_list_match="regex"
    )
    for name in re.findall(r"^From: ([^,\n]+)", text, re.MULTILINE):
        for word in (name, *name.split()):  # the whole name, and each part of it
            places = re.finditer(rf"\b{re.escape(word)}\b", text, re.IGNORECASE)
            found += [RecognizerResult("PERSON", place.start(), place.end(), 1.0) for place in places]
    operators = {"PERSON": OperatorConfig("custom", {"lambda": lambda name: cover("PERSON", name, how)})}
    return AnonymizerEngine().anonymize(text, found, operators).text


def in_text(text: str, how: str, personal: bool) -> str:
    text = by_pattern(text, how)  # first the patterns: a name inside an e-mail address belongs to the address
    return by_reading(text, how) if personal else text


def in_data(value: Any, how: str, personal: bool) -> Any:
    """The same for lists and rows. Numbers are left alone."""
    if isinstance(value, dict):
        person = "person_id" in value
        return {
            key: cover(FIELDS[key], str(inner), how) if person and key in FIELDS and inner else in_data(inner, how, personal)
            for key, inner in value.items()
        }
    if isinstance(value, list):
        return [in_data(inner, how, personal) for inner in value]
    return in_text(value, how, personal) if isinstance(value, str) else value


def in_block(text: str, how: str, personal: bool) -> str:
    """A tool's answer often is JSON, written as text. Then the fields count, not only the words."""
    try:
        data = json.loads(text)
    except ValueError:
        return in_text(text, how, personal)
    if not isinstance(data, dict | list):
        return text
    return json.dumps(in_data(data, how, personal), ensure_ascii=False, separators=(",", ":"))


def redact(answer: Any, how: str, personal: bool) -> Any:
    """Cover the personal data in an answer, in every place where it can be: text, data, documents, prompts."""
    if how == "show":
        return answer
    if isinstance(answer, InputRequiredResult):  # not an answer yet, but a question to the person
        for question in (answer.input_requests or {}).values():
            if message := getattr(question.params, "message", None):
                question.params.message = in_block(message, how, personal)
        return answer
    if isinstance(answer, CallToolResult):
        blocks = [block for block in answer.content if isinstance(block, TextContent)]
        answer.structured_content = in_data(answer.structured_content, how, personal)
    elif isinstance(answer, ReadResourceResult):
        blocks = [content for content in answer.contents if hasattr(content, "text")]
    else:
        blocks = [message.content for message in answer.messages if isinstance(message.content, TextContent)]
    for block in blocks:
        block.text = in_block(block.text, how, personal)
    return answer
