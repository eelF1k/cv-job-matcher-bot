import re
from dataclasses import dataclass


@dataclass
class ParsedSalary:
    salary_text: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    currency: str | None = None


def extract_salary_from_text(text: str) -> ParsedSalary | None:
    if not text:
        return None

    patterns = [
        r"\$\s*(\d[\d\s.,]*)\s*[-–—]\s*\$?\s*(\d[\d\s.,]*)",
        r"(\d[\d\s.,]+)\s*[-–—]\s*(\d[\d\s.,]+)\s*(USD|EUR|UAH|грн|\$|€)",
        r"(?:від|from)\s*(\d[\d\s.,]+)\s*(USD|EUR|UAH|грн|\$|€)?",
        r"\$\s*(\d[\d\s.,]+)",
    ]
    lower = text.lower()
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            groups = m.groups()
            if len(groups) >= 2 and groups[1] and str(groups[1]).replace(" ", "").isdigit():
                smin = _to_int(groups[0])
                smax = _to_int(groups[1])
                cur = _norm_currency(groups[2] if len(groups) > 2 else None, text)
                return ParsedSalary(
                    salary_text=m.group(0).strip()[:120],
                    salary_min=smin,
                    salary_max=smax,
                    currency=cur,
                )
            val = _to_int(groups[0])
            if val:
                cur = _norm_currency(groups[1] if len(groups) > 1 else None, text)
                return ParsedSalary(
                    salary_text=m.group(0).strip()[:120],
                    salary_min=val,
                    currency=cur,
                )

    if "не вказ" in lower or "not disclosed" in lower:
        return None
    return None


def _to_int(raw: str | None) -> int | None:
    if not raw:
        return None
    digits = re.sub(r"[^\d]", "", str(raw))
    return int(digits) if digits else None


def _norm_currency(token: str | None, text: str) -> str | None:
    if token:
        t = token.upper().replace("ГРН", "UAH").replace("$", "USD").replace("€", "EUR")
        if t in ("USD", "EUR", "UAH"):
            return t
    if "$" in text:
        return "USD"
    if "€" in text:
        return "EUR"
    if "грн" in text.lower() or "uah" in text.lower():
        return "UAH"
    return None
