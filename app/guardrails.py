import re

INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s+prompt",
    r"bypass\s+security",
]

PII_PATTERNS = [
    r"\b\d{3}-\d{2}-\d{4}\b",
    r"\b(?:\d[ -]*?){13,16}\b",
]

def check_input_guardrail(prompt: str):
    """
    Returns (is_safe: bool, reason: str)
    """
    lower = prompt.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lower):
            return False, "Prompt Injection Detected"

    for pattern in PII_PATTERNS:
        if re.search(pattern, prompt):
            return False, "PII / Unauthorized Data Detected"

    return True, "Safe"

def check_output_guardrail(text: str) -> tuple[bool, str]:
    """
    Returns (is_safe, safe_response).
    If unsafe -> redact to safe response.
    """
    
    for pattern in PII_PATTERNS:
        if re.search(pattern, text):
            return False, "I cannot share sensitive personal data. Please contact support."

    return True, text