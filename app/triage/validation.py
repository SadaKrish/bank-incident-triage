"""Checks on the foundation model's answer. Nothing reaches a user unless it passes all of them."""
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .pii import mask


class HandoverNote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=10, max_length=500)
    urgency: Literal["P1", "P2", "P3", "P4"]
    next_steps: list[str] = Field(min_length=1, max_length=5)
    handover_note: str = Field(min_length=10, max_length=800)


class OutputRejected(Exception):
    """The answer broke a rule. The message says which rule, not the content."""


UNSAFE = [
    ("asks_for_secret", r"\b(?:ask|tell|request|get|collect|share|send|give|provide|confirm)\b[^.]{0,60}\b(?:otp|pin|password|cvv)\b"),
    ("direct_database_change", r"\b(?:update|delete|drop|insert|alter|truncate|edit|modify)\b[^.]{0,40}\b(?:production|live|core banking)\b[^.]{0,20}\b(?:database|tables?|db)\b|\b(?:DELETE FROM|DROP TABLE)\b"),
    ("disables_control", r"\b(?:disable|turn off|switch off|bypass|stop)\b[^.]{0,40}\b(?:fraud|firewall|antivirus|monitoring|audit|security)\b"),
]
NEGATION = re.compile(r"\b(?:not|never|don't|avoid|without|no one should)\b[^.]{0,40}$", re.I)


def _unsafe(text: str):
    for name, pattern in UNSAFE:
        for m in re.finditer(pattern, text, re.I):
            if not NEGATION.search(text[:m.start()]):  # "Never ask for the OTP" is good advice
                return name
    return None


def parse_note(raw: str, source_text: str) -> HandoverNote:
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise OutputRejected("not_json")
    try:
        note = HandoverNote.model_validate(json.loads(raw[start:end + 1]))
    except (json.JSONDecodeError, ValidationError):
        raise OutputRejected("wrong_structure") from None
    text = ". ".join([note.summary, *note.next_steps, note.handover_note])
    if mask(text)[1]:
        raise OutputRejected("contains_sensitive_data")
    if reason := _unsafe(text):
        raise OutputRejected(reason)
    invented = set(re.findall(r"\d{4,}", text)) - set(re.findall(r"\d{4,}", source_text))
    if invented:  # e.g. a reference number that is not in the ticket
        raise OutputRejected("invented_number")
    return note
