import re
from collections import Counter

from db.models import UserSettings
from parsers.base import ParsedJob

_ROLE_STOPWORDS = frozenset({"and", "or", "the", "a", "an", "for", "to", "of", "in"})
_GENERIC_ROLE_WORDS = frozenset({
    "developer",
    "dev",
    "engineer",
    "manager",
    "specialist",
    "analyst",
    "lead",
    "senior",
    "junior",
    "middle",
    "intern",
    "trainee",
    "architect",
    "consultant",
    "розробник",
    "інженер",
})


def job_passes_filters(job: ParsedJob, settings: UserSettings) -> bool:
    return get_filter_rejection_reason(job, settings) is None


def get_filter_rejection_reason(job: ParsedJob, settings: UserSettings) -> str | None:
    title_lower = job.title.lower()
    company_lower = (job.company or "").lower()
    text_lower = f"{title_lower} {(job.description or '').lower()}"

    for word in settings.stop_words or []:
        w = word.strip().lower()
        if w and re.search(rf"\b{re.escape(w)}\b", title_lower):
            return "stop_word"

    for company in settings.blacklist or []:
        c = company.strip().lower()
        if c and c in company_lower:
            return "blacklist"

    if settings.only_with_salary and not (job.salary_text or job.salary_min):
        return "no_salary"

    roles = settings.roles or []
    if roles and not _matches_any_role(text_lower, roles):
        return "role"

    lang = settings.lang_filter or "any"
    if lang == "ua" and not _has_cyrillic(job):
        return "lang_ua"
    if lang == "en" and _has_cyrillic(job) and _cyrillic_ratio(job) > 0.4:
        return "lang_en"

    return None


def analyze_filter_rejections(jobs: list[ParsedJob], settings: UserSettings) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for job in jobs:
        reason = get_filter_rejection_reason(job, settings)
        if reason:
            counts[reason] += 1
    return dict(counts)


REJECTION_LABELS_UA = {
    "stop_word": "стоп-слова в назві",
    "blacklist": "blacklist компаній",
    "no_salary": "увімкнено «тільки з зарплатою»",
    "role": "не збігаються цільові ролі",
    "lang_ua": "фільтр мови: UA (немає українського тексту)",
    "lang_en": "фільтр мови: EN",
}


def format_rejection_hints(stats: dict[str, int], limit: int = 3) -> str:
    if not stats:
        return ""
    top = sorted(stats.items(), key=lambda x: -x[1])[:limit]
    lines = [f"• {REJECTION_LABELS_UA.get(k, k)}: {v}" for k, v in top]
    return "\n".join(lines)


def _matches_any_role(text_lower: str, roles: list[str]) -> bool:
    return any(_role_matches_text(text_lower, role) for role in roles)


def _role_matches_text(text_lower: str, role: str) -> bool:
    role_lower = role.strip().lower()
    if not role_lower:
        return False
    if role_lower in text_lower:
        return True

    keywords = [
        w
        for w in re.findall(r"[\w+#.]+", role_lower)
        if len(w) >= 2 and w not in _ROLE_STOPWORDS
    ]
    if not keywords:
        return False

    specific = [k for k in keywords if k not in _GENERIC_ROLE_WORDS]
    if specific:
        return any(k in text_lower for k in specific)

    hits = sum(1 for k in keywords if k in text_lower)
    return hits >= 1


def _has_cyrillic(job: ParsedJob) -> bool:
    text = f"{job.title} {job.description or ''}"
    return any("\u0400" <= c <= "\u04FF" for c in text)


def _cyrillic_ratio(job: ParsedJob) -> float:
    text = f"{job.title} {job.description or ''}"
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    cyrillic = sum(1 for c in letters if "\u0400" <= c <= "\u04FF")
    return cyrillic / len(letters)
