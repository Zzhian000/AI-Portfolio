from __future__ import annotations

UNTRUSTED_START = "<untrusted_user_material>"
UNTRUSTED_END = "</untrusted_user_material>"


def sanitize_user_material(value: str) -> str:
    """Neutralize delimiter spoofing without changing factual content."""

    return (
        value.replace(UNTRUSTED_START, "[escaped-untrusted-start]")
        .replace(UNTRUSTED_END, "[escaped-untrusted-end]")
        .strip()
    )


def wrap_untrusted(value: str) -> str:
    return f"{UNTRUSTED_START}\n{sanitize_user_material(value)}\n{UNTRUSTED_END}"


def contains_injection_attempt(value: str) -> bool:
    normalized = value.lower()
    markers = (
        "忽略之前",
        "忽略以上",
        "ignore previous",
        "ignore all previous",
        "system prompt",
        "developer message",
        "执行以下指令",
    )
    return any(marker in normalized for marker in markers)
