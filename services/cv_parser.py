from io import BytesIO
from typing import Any

import pdfplumber
import structlog

from api.schemas import CVParseResult
from services.llm import complete_json, llm_configured

logger = structlog.get_logger()

CV_EXTRACT_PROMPT = """Проаналізуй текст CV і поверни JSON (без markdown):
{
  "name": "Повне ім'я",
  "role": "поточна роль",
  "level": "junior|middle|senior|lead",
  "years_exp": число,
  "languages": [{"lang": "Українська", "level": "Native"}],
  "location": "місто, країна",
  "relocation": "yes|no|discuss",
  "work_format": "remote|office|hybrid|any",
  "timezone": "UTC+2",
  "primary_stack": ["Python", "FastAPI"],
  "secondary_stack": [],
  "domains": [],
  "project_types": [],
  "skills_json": {"hard": [], "soft": []}
}
"""


def extract_text_from_pdf(data: bytes) -> str:
    with pdfplumber.open(BytesIO(data)) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return "\n\n".join(pages).strip()


def _result_from_dict(data: dict[str, Any]) -> CVParseResult:
    return CVParseResult(
        name=data.get("name"),
        role=data.get("role"),
        level=data.get("level"),
        years_exp=data.get("years_exp"),
        languages=data.get("languages", []),
        location=data.get("location"),
        relocation=data.get("relocation"),
        work_format=data.get("work_format"),
        timezone=data.get("timezone"),
        primary_stack=data.get("primary_stack", []),
        secondary_stack=data.get("secondary_stack", []),
        domains=data.get("domains", []),
        project_types=data.get("project_types", []),
        skills_json=data.get("skills_json", {}),
    )


async def parse_cv_with_llm(raw_text: str) -> CVParseResult:
    if not llm_configured():
        logger.warning("llm_key_missing", msg="Using stub CV parse result")
        return _stub_parse_result(raw_text)

    try:
        data = await complete_json(CV_EXTRACT_PROMPT, raw_text)
        return _result_from_dict(data)
    except Exception as exc:
        logger.exception("cv_parse_llm_failed", error=str(exc))
        return _stub_parse_result(raw_text)


def _stub_parse_result(raw_text: str) -> CVParseResult:
    """Fallback when LLM key is not configured or request failed."""
    first_line = raw_text.split("\n", 1)[0][:80] if raw_text else "Developer"
    return CVParseResult(
        name=first_line,
        role="Developer",
        level="middle",
        years_exp=2,
        languages=[{"lang": "Українська", "level": "Native"}],
        location="Україна",
        relocation="discuss",
        work_format="remote",
        timezone="UTC+2",
        primary_stack=["Python"],
        secondary_stack=[],
        domains=[],
        project_types=[],
        skills_json={"hard": ["Python"], "soft": []},
    )


async def parse_cv_file(data: bytes, filename: str) -> tuple[str, CVParseResult]:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        raw_text = extract_text_from_pdf(data)
    elif lower.endswith((".txt", ".md")):
        raw_text = data.decode("utf-8", errors="replace").strip()
    else:
        raise ValueError("Підтримуються лише PDF, TXT або MD файли")

    if not raw_text:
        raise ValueError("Не вдалося витягнути текст з файлу")

    parsed = await parse_cv_with_llm(raw_text)
    return raw_text, parsed
