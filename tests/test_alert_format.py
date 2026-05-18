from datetime import datetime, timezone

from db.models import Job
from services.alerts import format_alert_message
from services.job_enrichment import enrich_job_record, supplement_match_result
from services.match import MatchResult


def test_format_alert_djinni_hidden_company():
    job = Job(
        site="djinni",
        url_hash="abc",
        url="https://djinni.co/jobs/1",
        title="Senior Python Developer",
        company=None,
        remote=None,
        parsed_at=datetime.now(timezone.utc),
    )
    msg = format_alert_message(job, MatchResult(72, ["python"], ["django"], []))
    assert "приховано на Djinni" in msg
    assert "— / —" not in msg
    assert "🌐 Djinni" in msg
    assert "зарплата не вказана" in msg


def test_supplement_missing_from_stack():
    from db.models import CV

    cv = CV(
        user_id=1,
        name="Test",
        primary_stack=["python", "django", "fastapi"],
        secondary_stack=[],
    )
    job = Job(
        site="djinni",
        url_hash="x",
        url="https://x",
        title="Python Dev",
        parsed_at=datetime.now(timezone.utc),
    )
    base = MatchResult(70, ["python"], [], [])
    enriched = supplement_match_result(cv, job, base)
    assert "django" in enriched.missing or "fastapi" in enriched.missing


def test_enrich_salary_from_description():
    job = Job(
        site="djinni",
        url_hash="y",
        url="https://y",
        title="Dev",
        description="Зарплата $3000-4500 USD, remote",
        parsed_at=datetime.now(timezone.utc),
    )
    enrich_job_record(job)
    assert job.salary_min == 3000
    assert job.remote is True
