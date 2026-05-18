from __future__ import annotations

import re
from dataclasses import dataclass

from services.jd_parser import JobDescription


@dataclass
class ATSResult:
    score: float
    found_keywords: list[str]
    missing_keywords: list[str]
    total_keywords: int


def compute_ats_score(cv_text: str, jd: JobDescription) -> ATSResult:
    cv_lower = cv_text.lower()
    keywords: set[str] = set()

    for bucket in (jd.keywords or [], jd.required_skills or [], jd.nice_to_have or []):
        for kw in bucket:
            for token in _tokenize(kw):
                if len(token) >= 2:
                    keywords.add(token)

    for token in _tokenize(jd.description):
        if len(token) >= 4 and token.isascii():
            keywords.add(token)

    # cap to most relevant
    keywords = set(list(keywords)[:40])

    if not keywords:
        return ATSResult(score=50.0, found_keywords=[], missing_keywords=[], total_keywords=0)

    found = [k for k in keywords if k in cv_lower]
    missing = [k for k in keywords if k not in cv_lower]
    score = round(100.0 * len(found) / len(keywords), 1)

    return ATSResult(
        score=score,
        found_keywords=found[:15],
        missing_keywords=missing[:10],
        total_keywords=len(keywords),
    )


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[\w+#.]+", text.lower())
