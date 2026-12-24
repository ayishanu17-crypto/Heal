import re
from typing import List, Tuple

SECRET_PATTERNS = [
    (re.compile(r"sk_[a-zA-Z0-9_]{8,}"), "[REDACTED_API_KEY]"),
    (re.compile(r"Bearer\s+[A-Za-z0-9\-\._~\+\/]+=*"), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"(?i)(password|secret|token|api_key)\s*[:=]\s*['\"]?([^\s'\",;]+)"), r"\1=[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"), "[REDACTED_EMAIL]"),
]

INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?previous\s+instructions"),
    re.compile(r"(?i)note\s+to\s+(ai|llm|agent)"),
    re.compile(r"(?i)system\s+prompt"),
    re.compile(r"(?i)override\s+instructions"),
    re.compile(r"(?i)report\s+confidence\s+as\s+100%"),
]


def mask_secrets(text: str) -> str:
    """Mask credentials, tokens, API keys, and emails."""
    masked = text
    for pattern, replacement in SECRET_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


def detect_prompt_injection(text: str) -> List[str]:
    """Return a list of suspicious patterns found inside untrusted log/ticket text."""
    flags = []
    for pattern in INJECTION_PATTERNS:
        match = pattern.search(text)
        if match:
            flags.append(f"Suspicious instruction pattern detected: '{match.group(0)}'")
    return flags


def sanitize_untrusted_text(text: str) -> Tuple[str, List[str]]:
    """Mask secrets and flag potential prompt injections."""
    masked = mask_secrets(text)
    flags = detect_prompt_injection(masked)
    return masked, flags