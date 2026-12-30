"""First layer of protection: mask sensitive data BEFORE any text leaves the application."""
import re

NAME = r"[A-Z][a-z]+(?: [A-Z][a-z]+)+"
RULES = [  # order matters: specific patterns first
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("SECRET", re.compile(r"\b(?:password|passcode|pin|otp|cvv)\b(?:\s+(?:is|was))?\s*[:=]?\s*(?=\S*\d)\S+", re.I)),
    ("CARD", re.compile(r"\b\d{4}[ -]\d{4}[ -]\d{4}[ -]\d{4}\b|\b[3-6]\d{15}\b")),
    ("NIC", re.compile(r"\b(?:\d{9}[VvXx]|(?:19|20)\d{10})\b")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+94[ -]?|0)\d{2}[ -]?\d{3}[ -]?\d{4}(?!\d)")),
    ("ACCOUNT", re.compile(r"\b\d{8,16}\b")),
    ("NAME", re.compile(rf"(?<=\b[Cc]ustomer ){NAME}|(?<=\b[Cc]aller ){NAME}|(?<=\b[Uu]ser ){NAME}|(?<=\b[Ff]or ){NAME}"
                        rf"|(?<=\bMr )[A-Z][a-z]+(?: [A-Z][a-z]+)*|(?<=\bMrs )[A-Z][a-z]+(?: [A-Z][a-z]+)*"
                        rf"|(?<=\bMs )[A-Z][a-z]+(?: [A-Z][a-z]+)*")),
]


def mask(text: str) -> tuple[str, list[str]]:
    """Return the masked text and the kinds of data found (never the values)."""
    found = []
    for kind, pattern in RULES:
        text, n = pattern.subn(f"[{kind}]", text)
        if n:
            found.append(kind)
    return text, found
